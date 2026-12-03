"""athlete accounts, team membership, invitations and registrations

Revision ID: 0003_athlete_module
Revises: 0002_frontend_contract
"""
from alembic import op
import sqlalchemy as sa

revision = "0003_athlete_module"
down_revision = "0002_frontend_contract"
branch_labels = None
depends_on = None


def _columns(table_name: str) -> set[str]:
    inspector = sa.inspect(op.get_bind())
    if not inspector.has_table(table_name):
        return set()
    return {column["name"] for column in inspector.get_columns(table_name)}


def _add_column_if_missing(table_name: str, column: sa.Column) -> None:
    if column.name not in _columns(table_name):
        op.add_column(table_name, column)


def _create_index_if_missing(name: str, table_name: str, columns, **kwargs) -> None:
    indexes = {index["name"] for index in sa.inspect(op.get_bind()).get_indexes(table_name)}
    if name not in indexes:
        op.create_index(name, table_name, columns, **kwargs)


def upgrade() -> None:
    # Some installations already have nickname and unrelated account activation
    # fields. Keep those columns and their values; add only what this revision needs.
    _add_column_if_missing("users", sa.Column("nickname", sa.String(32), nullable=True))
    _add_column_if_missing("users", sa.Column("avatar_url", sa.String(), nullable=True))
    duplicate_nickname = op.get_bind().execute(sa.text(
        "SELECT lower(nickname) FROM users WHERE nickname IS NOT NULL "
        "GROUP BY lower(nickname) HAVING COUNT(*) > 1 LIMIT 1"
    )).first()
    if duplicate_nickname:
        raise RuntimeError("Há nicknames duplicados ignorando maiúsculas/minúsculas; corrija-os antes de aplicar 0003.")
    _create_index_if_missing("uq_users_nickname_lower", "users", [sa.text("lower(nickname)")], unique=True)

    _add_column_if_missing("teams", sa.Column("descricao", sa.Text(), nullable=True))
    _add_column_if_missing("teams", sa.Column("logo_url", sa.String(), nullable=True))

    _add_column_if_missing("tournament_teams", sa.Column("status", sa.String(16), nullable=False, server_default="approved"))
    _add_column_if_missing("tournament_teams", sa.Column("registered_at", sa.DateTime(), nullable=True))
    _add_column_if_missing("tournament_teams", sa.Column("decided_at", sa.DateTime(), nullable=True))
    _add_column_if_missing("tournament_teams", sa.Column("decided_by", sa.Integer(), nullable=True))
    _add_column_if_missing("tournament_teams", sa.Column("rejection_reason", sa.Text(), nullable=True))
    foreign_keys = sa.inspect(op.get_bind()).get_foreign_keys("tournament_teams")
    if not any(fk.get("constrained_columns") == ["decided_by"] for fk in foreign_keys):
        with op.batch_alter_table("tournament_teams") as batch:
            batch.create_foreign_key("fk_tournament_teams_decided_by_users", "users", ["decided_by"], ["id"])
    _create_index_if_missing("ix_tournament_teams_status", "tournament_teams", ["tournament_id", "status"])
    op.execute("UPDATE tournament_teams SET registered_at = CURRENT_TIMESTAMP, decided_at = CURRENT_TIMESTAMP WHERE registered_at IS NULL")

    # A previous version of this database created a different team_members
    # table. It is safe to replace only when empty; never discard user data.
    if sa.inspect(op.get_bind()).has_table("team_members"):
        count = op.get_bind().execute(sa.text("SELECT COUNT(*) FROM team_members")).scalar_one()
        if count:
            raise RuntimeError(
                "A tabela team_members legada contém registros. Migre os vínculos/convites antes de aplicar 0003; nenhum dado foi removido."
            )
        op.drop_table("team_members")

    op.create_table(
        "team_members",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role", sa.String(16), nullable=False, server_default="player"),
        sa.Column("position", sa.String(16), nullable=False, server_default="starter"),
        sa.Column("status", sa.String(16), nullable=False, server_default="active"),
        sa.Column("joined_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("role IN ('captain', 'player')", name="ck_team_members_role"),
        sa.CheckConstraint("position IN ('starter', 'reserve')", name="ck_team_members_position"),
        sa.CheckConstraint("status IN ('active', 'inactive')", name="ck_team_members_status"),
        sa.UniqueConstraint("team_id", "user_id", name="uq_team_members_team_user"),
    )
    op.create_index("uq_team_members_active_captain", "team_members", ["team_id"], unique=True,
                    sqlite_where=sa.text("role = 'captain' AND status = 'active'"),
                    postgresql_where=sa.text("role = 'captain' AND status = 'active'"))
    # Existing JSON rosters remain untouched. Backfill only the explicitly linked captain account.
    op.execute("""INSERT INTO team_members (team_id, user_id, role, position, status, joined_at)
        SELECT id, capitao_id, 'captain', 'starter', 'active', CURRENT_TIMESTAMP
        FROM teams WHERE capitao_id IS NOT NULL""")

    op.create_table(
        "team_invites",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("team_id", sa.Integer(), sa.ForeignKey("teams.id", ondelete="CASCADE"), nullable=False),
        sa.Column("invited_user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("invited_by", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("status", sa.String(16), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
        sa.Column("responded_at", sa.DateTime(), nullable=True),
        sa.CheckConstraint("status IN ('pending', 'accepted', 'rejected', 'cancelled', 'expired')", name="ck_team_invites_status"),
    )
    op.create_index("uq_team_invites_pending", "team_invites", ["team_id", "invited_user_id"], unique=True,
                    sqlite_where=sa.text("status = 'pending'"),
                    postgresql_where=sa.text("status = 'pending'"))

    op.create_table(
        "notifications",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("title", sa.String(160), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
        sa.Column("type", sa.String(40), nullable=False, server_default="general"),
        sa.Column("reference_type", sa.String(40), nullable=True),
        sa.Column("reference_id", sa.Integer(), nullable=True),
        sa.Column("is_read", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(), nullable=True),
    )
    op.create_index("ix_notifications_user_id", "notifications", ["user_id"])


def downgrade() -> None:
    op.drop_index("ix_notifications_user_id", table_name="notifications")
    op.drop_table("notifications")
    op.drop_index("uq_team_invites_pending", table_name="team_invites")
    op.drop_table("team_invites")
    op.drop_index("uq_team_members_active_captain", table_name="team_members")
    op.drop_table("team_members")
    op.drop_index("ix_tournament_teams_status", table_name="tournament_teams")
    with op.batch_alter_table("tournament_teams") as batch:
        batch.drop_constraint("fk_tournament_teams_decided_by_users", type_="foreignkey")
        for column in ("rejection_reason", "decided_by", "decided_at", "registered_at", "status"):
            batch.drop_column(column)
    for column in ("logo_url", "descricao"):
        op.drop_column("teams", column)
    op.drop_index("uq_users_nickname_lower", table_name="users")
    op.drop_column("users", "avatar_url")
    # nickname may have existed before this revision; retain it to avoid data loss.
