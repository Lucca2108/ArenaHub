import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, declarative_base
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")

ENVIRONMENT = os.getenv("ENVIRONMENT", "development")
DATABASE_URL = os.getenv("DATABASE_URL")
USE_DATABASE_URL_IN_DEVELOPMENT = os.getenv("USE_DATABASE_URL_IN_DEVELOPMENT", "false").strip().lower() in {"1", "true", "yes"}

if ENVIRONMENT == "test":
    from app.test_safety import validate_test_database

    SQLALCHEMY_DATABASE_URL, _TEST_DATABASE_KIND = validate_test_database()
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False} if SQLALCHEMY_DATABASE_URL.startswith("sqlite:") else {},
        pool_pre_ping=True,
    )
elif DATABASE_URL and (
    ENVIRONMENT in {"production", "staging"}
    or (ENVIRONMENT == "development" and USE_DATABASE_URL_IN_DEVELOPMENT)
):
    # Ajusta o prefixo da URL caso o provider forneça postgres:// em vez de postgresql://
    if DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+psycopg2://", 1)
    elif DATABASE_URL.startswith("postgresql://"):
        DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+psycopg2://", 1)
        
    SQLALCHEMY_DATABASE_URL = DATABASE_URL
    # Conexão com NeonDB (PostgreSQL)
    engine = create_engine(SQLALCHEMY_DATABASE_URL, pool_pre_ping=True, pool_recycle=1800)
else:
    # Conexão local com SQLite para desenvolvimento
    SQLALCHEMY_DATABASE_URL = f"sqlite:///{BASE_DIR / 'arenahub_dev.db'}"
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL, 
        connect_args={"check_same_thread": False}
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# Dependency Injection do FastAPI para gerenciamento da sessão do banco
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
