# Backlog de ações — auditoria do módulo atleta

Nenhuma correção foi aplicada. Itens ordenados para reduzir risco antes de considerar merge.

| ID | Problema / evidência | Prioridade | Arquivo ou área | Ação sugerida | Dependências |
|---|---|---|---|---|---|
| AUD-01 | Logout não reproduzido; screenshot mostra `POST /api/auth/login` 401 em `/login`, sem trace da inscrição. Causa inconclusiva. | P1 | `AuthContext.tsx`, `httpApi.ts`, `login/page.tsx`, `atleta/campeonatos/page.tsx`, `Backend/app/main.py` | Reproduzir com conta API no browser; registrar URL/status, presença do token sem expor valor e armazenamento antes/depois. Corrigir somente após confirmar causa. | Backend local e conta de teste |
| AUD-02 | Casos negativos de inscrição não cobertos: não capitão, duplicada, cheia/concorrência, prazo, iniciado/finalizado, time alheio, organizador alheio e elenco insuficiente. | P1 | Rotas backend de registrations; tela de campeonatos; testes | Automatizar regras e invariantes, verificar HTTP e permanência de sessão para 403/404/409/422/500, incluindo concorrência pela última vaga. | Banco temporário e fixtures |
| AUD-03 | Sem E2E/browser nem script test/lint; build não comprova interação, estados ou persistência da UI. | P1 | `Frontend/package.json`, telas/serviços atleta | Criar suíte Playwright isolada para login API, reload, equipe, convite e inscrição aprovada/rejeitada, monitorando requests e sessão. | Infraestrutura de browser e API isolada |
| AUD-04 | Bracket, calendário, placares, classificação e avanço de fase não foram executados. | P1 | Serviços/endpoints de torneios e partidas | Testar eliminatória e pontos corridos, time ímpar, equipes pending/denied, duplicidade, resultado, avanço e histórico. | Fixtures de campeonato |
| AUD-05 | Regressão funcional do organizador comparada a `main` não executada. | P1 | `Frontend/src/app/admin/**` e endpoints | Rodar CRUD, inscrições administrativas, geração e resultados na branch; comparar em worktree e bancos separados. | Ambiente isolado |
| AUD-06 | Migração validada em SQLite, não em PostgreSQL local representativo; incidente anterior reportado de coluna ausente em schema remoto antigo. | P1 | Alembic 0003 e configuração | Validar upgrade em clone descartável PostgreSQL com colunas extras e dados legados; verificar estado final e índices. Não usar produção. | Clone anonimizado/local |
| AUD-07 | A home pública mantém torneios hard-coded; Mock e API persistem usuários em bases distintas. | P2 | `Frontend/src/app/page.tsx`, `mockApi.ts`, modo de dados | Definir comportamento da home por modo e tornar explícito que identidade Mock não autentica na API. Cobrir ambos os modos separadamente. | Decisão de produto |
| AUD-08 | Ciclo de convite parcialmente coberto: recusa, cancelamento, destinatário errado, integrante existente, não capitão, tela e notificações. | P2 | Endpoints e telas de equipe/convite | Completar testes de autorização, ciclo de estado, notificações, atualização e reload entre dois usuários. | Fixtures de dois atletas |
| AUD-09 | Métricas do perfil são agregadas por equipe; upload de avatar/logo e requisitos individuais não confirmados. | P2 | Perfil/API de usuário | Confirmar requisito de produto; especificar fonte de estatísticas individuais e fluxo de upload se esperado. | Requisitos funcionais |
| AUD-10 | Aviso SQLite de reflexão do índice de expressão; migração concluiu, mas os índices esperados não foram comparados. | P2 | Migração/modelos | Asserções de schema para índices e FKs em SQLite e PostgreSQL descartáveis. | PostgreSQL local |
| AUD-11 | Responsividade, estados loading/vazio/erro, links e funcionamento de botões não foram revisados em browser. | P3 | Telas `Frontend/src/app/atleta/**` | Checklist visual/funcional desktop e mobile após E2E mínimo. | AUD-03 |
| AUD-12 | Smoke test declara manter dados na base configurada; preparação anterior inseriu por engano um usuário de teste no DB do .env, depois removido sem referências. | P2 | `Backend/scripts/smoke_test.py` e processo de teste | Exigir DB temporário/opt-in e validação de destino antes da execução. | Alteração futura de teste; banco isolado |

## Ordem sugerida

1. AUD-01, reproduzir e localizar a origem do 401.
2. AUD-02 e AUD-03, completar regras críticas de inscrição e cobertura browser.
3. AUD-04 e AUD-05, campeonato e regressão administrativa.
4. AUD-06 e AUD-10, compatibilidade de schema PostgreSQL.
5. AUD-07 a AUD-09 e AUD-11/AUD-12, coerência dos modos, convite, perfil, UI e isolamento.

Reavaliar merge depois de resolver eventuais falhas P1 e anexar resultados reproduzíveis.

