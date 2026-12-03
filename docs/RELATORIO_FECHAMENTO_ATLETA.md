# Relatório de fechamento — módulo do atleta

**Data:** 2026-12-03  
**Branch:** `feature/athlete-module`  
**HEAD avaliado:** `cf3e59df47b3ad8d61b0b925b1b4620966f7fbfe` (código testado inclui alterações locais não commitadas).  
**Decisão:** recomendação condicional de merge; nenhum merge foi executado.

## Totais calculados da matriz

A matriz contém 97 IDs. Os números abaixo são contagens da coluna `Status fechamento` em `MATRIZ_TESTES_FECHAMENTO_ATLETA.csv`, não foram digitados manualmente.

| Estado de fechamento | Casos |
|---|---:|
| Passou com execução direta nesta rodada | 16 |
| Passou em regressão com asserção/teste mapeado | 79 |
| Não aplicável por requisito de produto ausente | 1 |
| Não reproduzido; causa permanece desconhecida | 1 |
| **Total** | **97** |

O estado anterior à rodada era 79 aprovados, seis parciais, dez não testados, um N/A e um não reproduzido. Os dez não testados e seis parciais foram executados; CHAMP-13 e CHAMP-16 deixaram de divergir entre matriz e resumo. Os 79 casos aprovados têm resultado histórico preservado e regressão direta associada a um teste que foi executado novamente, conforme arquivo e asserção de cada linha.

## 16 pendências fechadas individualmente

| ID | Resultado direto | Evidência principal |
|---|---|---|
| AUTH-09 | PASSOU — execução direta no fechamento | `Frontend/tests/e2e/auth-closure.spec.ts` — AUTH-09 acesso direto autenticado carrega rota protegida do atleta |
| AUTH-10 | PASSOU — execução direta no fechamento | `Frontend/tests/e2e/auth-closure.spec.ts` — AUTH-10 sessão ausente redireciona das rotas protegidas e não revela dados |
| AUTH-12 | PASSOU — execução direta no fechamento | `Frontend/tests/e2e/auth-closure.spec.ts; Backend/scripts/test_environment.py` — AUTH-12 token expirado recebe 401, avisa, redireciona sem loop e permite novo login |
| AUTH-13 | PASSOU — execução direta no fechamento | `Frontend/tests/e2e/auth-closure.spec.ts` — AUTH-13 logout voluntário remove sessão e bloqueia reload/voltar |
| AUTH-15 | PASSOU — execução direta no fechamento | `Frontend/tests/e2e/auth-closure.spec.ts; Frontend/tests/e2e/athlete-flow.spec.ts` — AUTH-15 HTTP 403 passa pelo cliente/componente; operação sem capitania recebe 403 da API |
| AUTH-16 | PASSOU — execução direta no fechamento | `Frontend/tests/e2e/auth-closure.spec.ts` — AUTH-16 HTTP 404 é tratado por httpApi/componente e mantém uso autenticado |
| AUTH-17 | PASSOU — execução direta no fechamento | `Frontend/tests/e2e/auth-closure.spec.ts; Frontend/tests/e2e/athlete-flow.spec.ts` — AUTH-17 HTTP 409 pelo cliente e duplicidade de inscrição pela API |
| AUTH-18 | PASSOU — execução direta no fechamento | `Frontend/tests/e2e/auth-closure.spec.ts; Frontend/tests/e2e/athlete-flow.spec.ts` — AUTH-18 HTTP 422 pelo cliente e limite de vagas real |
| AUTH-19 | PASSOU — execução direta no fechamento | `Frontend/tests/e2e/auth-closure.spec.ts` — AUTH-19 HTTP 500 controlado passa pelo cliente/componente e recupera |
| AUTH-20 | PASSOU — execução direta no fechamento | `Frontend/tests/e2e/auth-closure.spec.ts` — AUTH-20 backend indisponível passa pelo cliente real, preserva navegação e recupera |
| TEAM-14 | PASSOU — execução direta no fechamento | `Frontend/tests/e2e/teams.spec.ts; Frontend/tests/e2e/athlete-flow.spec.ts` — TEAM-14 editar/aceitar membro, recarregar e reabrir detalhe |
| TEAM-15 | PASSOU — execução direta no fechamento | `Frontend/tests/e2e/teams.spec.ts` — TEAM-15 capitão recebe 200; jogador terceiro recebe 403 sem perder sessão |
| REG-04 | PASSOU — execução direta no fechamento | `Frontend/tests/e2e/athlete-flow.spec.ts` — REG-04 jogador vinculado sem capitania não vê botão; POST real recebe 403 |
| REG-13 | PASSOU — execução direta no fechamento | `Frontend/tests/e2e/athlete-flow.spec.ts` — REG-13 cartão pending do organizador mostra equipe, campeonato e roster |
| CHAMP-13 | PASSOU — execução direta no fechamento | `Frontend/tests/e2e/championship-closure.spec.ts` — CHAMP-13 classifica quatro equipes por pontos, saldo e gols pró |
| CHAMP-16 | PASSOU — execução direta no fechamento | `Frontend/tests/e2e/championship-closure.spec.ts` — CHAMP-16 finalizadas saem de próximas; final mostra adversário/data/rodada após reload |


AUTH-15/17/18 também têm operações de negócio reais: tentativa sem capitania recebe 403, duplicidade de inscrição recebe 409 e campeonato cheio recebe 422. HTTP 404/500 e backend indisponível são falhas controladas de teste; o cliente e os componentes reais exibem erro e recuperam sem descartar sessão válida. A matriz diferencia essas fontes de evidência.

## Regressão executada

- Backend SQLite descartável: integração **17/17**, smoke passou, ciclo administrativo passou, migração legada SQLite passou, cinco guardas de segurança passaram, `compileall` passou e probe de restart de auth passou.
- PostgreSQL 18 descartável, cluster local limitado a `127.0.0.1`: integração **17/17**; migração de schema legado 0002→0003 passou e confirmou preservação dos registros, backfill do capitão e FKs/índices.
- Playwright Chromium contra API SQLite: suíte final **19/19 testes aprovados**; inclui regressão de 401 atrasado de token antigo, além dos fluxos de atleta, AUTH-03/09/10/12/13/15–20, TEAM-14/15, REG-04/13, CHAMP-13/16, responsividade e revisão visual.
- Modo Mock: executado separadamente, **1 teste** aprovado. A aplicação não oferece alternância interativa de modo durante uma sessão; API e Mock foram validados em processos/configurações separados.
- `npm run build` concluído e `tsc --noEmit` aprovado, sem aceitar lint como aprovado (script não configurado).
- Telas desktop/mobile capturadas em `docs/evidence/screenshots/`: login, cadastro, dashboard, lista e detalhe da equipe com convite, convite recebido, inscrição pendente, lista/detalhe público, chaveamento, classificação, próximas partidas, notificações e perfil. O dashboard só foi capturado depois do carregamento. Não houve auditoria automatizada completa de contraste.

## Correções e alterações exercitadas

- A sessão só é encerrada em resposta 401 de requisição autenticada; erro de login não apaga sessão válida. Token expirado gera aviso e redirecionamento; logout voluntário fica explícito na área do atleta.
- Resposta 401 atrasada só encerra a sessão quando a credencial ainda corresponde à sessão atual; o teste cobre login novo antes da resposta antiga.
- A inscrição bloqueia a linha do campeonato antes de conferir vagas e inserir, serializando pedidos concorrentes pela última vaga no PostgreSQL.
- Capitão vê controle de inscrição; membro comum não o vê e recebe 403 em tentativa assinada.
- Equipe aceita capitão como editor, persiste alterações e mantém bloqueio 403 a terceiros. O teste agora aguarda o cadastro do segundo ator antes de testar autorização.
- Cartão de inscrição pendente do organizador lista campeonato, equipe, status, capitão e roster ativo.
- Classificação mostra feitos, sofridos e saldo; dica mobile sinaliza a rolagem horizontal. Próximas partidas resolvem os nomes do adversário e a rodada após atualização.
- A checagem do runner reconhece `postgresql+psycopg2://` como PostgreSQL local, mantendo validação do host localhost e prefixo `arenahub_test_`.
- Incidente móvel corrigido: cabeçalho de login/cadastro escondia links globais estreitos e excedia 390 px; teste passou sem overflow.

## REG-25 — incidente de logout

Não reproduzido; não declarado corrigido. Cenários exercitados: criação/login em modo API; modo Mock separado; navegação pública/protegida; logout; reload/voltar; token inválido e token expirado; inscrição real aceita e recusada/duplicada/lotação; restart com a mesma `SECRET_KEY`; rotação controlada de chave. O mesmo JWT continuou aceito após restart com a mesma chave e recebeu 401 após rotação; esta hipótese foi testada, não associada ao relato original.

Hipóteses descartadas nesta rodada: falha de login 401 ou erro de negócio 4xx não limpa sessão válida; o token expirado/inválido é rejeitado e a sessão inválida é removida; navegar/recarregar após fluxo aprovado ou rejeitado não reproduziu saída. O modo API e Mock não são alternados na mesma sessão porque a configuração é de build/runtime, sem controle no produto. Não há evidência para declarar a SECRET_KEY como causa do incidente observado.

Se ocorrer de novo, guardar horário, URL e papel; no DevTools registrar somente método, caminho, status e se havia Authorization (nunca o valor/token); conferir Application → Local Storage (`arenahub:session`) antes/depois e a primeira resposta 401/403/5xx no Network. Exportar HAR com credenciais removidas ou reproduzir em SQLite local antes de alterar chaves.

## REG-12 — proposta técnica sem implementação

Não existe regra atual para “elenco insuficiente”; mantém-se N/A e não se impõe número universal. Proposta para decisão de produto:

- Campos opcionais do campeonato: `minimum_players`, `maximum_players`, `starters_count`, `maximum_reserves`; validar inteiros não negativos, `minimum <= maximum`, titulares dentro dos limites e reservas limitadas pelo máximo.
- Modelo/schema e formulário de criação/edição administrativa devem aceitar os quatro campos e validar combinações antes de persistir.
- Migração aditiva e nullable/default compatível: campeonatos legados sem configuração conservam o comportamento atual até o organizador definir limites.
- Capitão vê regras do campeonato, contagem de integrantes ativos/titulares/reservas e orientação acionável; API valida a mesma regra ao solicitar inscrição, dentro da transação, para evitar corrida.
- Testes: limites válidos/inválidos, elenco mínimo e máximo, titulares/reservas, legado nulo, inscrição fora dos limites, papel comum 403 e concorrência. Implementação só após aprovação explícita do requisito.

## Limites e parecer

O incidente REG-25 permanece risco residual não reproduzido. Não há cobertura visual exaustiva de contraste/screen reader e o arquivo Compose PostgreSQL não foi executado via Docker; os testes PostgreSQL reais foram feitos no binário local. O catálogo de regras de elenco continua pendente de produto. Nenhuma falha bloqueante foi observada nas asserções diretas/regressões executadas. Build e TypeScript passaram; recomendo merge após revisão humana do diff completo, mantendo REG-25 como risco residual e REG-12 como requisito de produto. Não houve commit, push, merge ou deploy.

## Arquivos não commitados incluídos no escopo de regressão

`git status` no fechamento identifica os arquivos pendentes; os caminhos exercitados pela suíte final estão listados abaixo. Helpers de documentação e o Compose de PostgreSQL são tooling; Compose não foi executado.

- `Backend/app/database.py`
- `Backend/app/main.py`
- `Backend/app/test_safety.py`
- `Backend/docker-compose.test-postgres.yml`
- `Backend/scripts/smoke_test.py`
- `Backend/scripts/test_environment.py`
- `Backend/scripts/build_closure_matrix.py`
- `Backend/scripts/build_final_matrix.py`
- `Backend/scripts/normalize_final_csv.py`
- `Backend/scripts/athlete_api_test.py`
- `Backend/scripts/migration_legacy_test.py`
- `Backend/scripts/migration_postgres_legacy_test.py`
- `Backend/scripts/admin_regression_probe.py`
- `Backend/scripts/test_database_safety.py`
- `Backend/scripts/seed_test_organizer.py`
- `Frontend/src/app/admin/(painel)/campeonatos/[id]/page.tsx`
- `Frontend/src/app/atleta/campeonatos/page.tsx`
- `Frontend/src/app/atleta/equipes/page.tsx`
- `Frontend/src/app/atleta/page.tsx`
- `Frontend/src/app/atleta/partidas/page.tsx`
- `Frontend/src/app/atleta/perfil/page.tsx`
- `Frontend/src/app/campeonatos/[id]/page.tsx`
- `Frontend/src/app/campeonatos/page.tsx`
- `Frontend/src/app/login/page.tsx`
- `Frontend/src/app/page.tsx`
- `Frontend/src/context/AuthContext.tsx`
- `Frontend/.gitignore`
- `Frontend/src/services/httpApi.ts`
- `Frontend/src/styles/pages.css`
- `Frontend/tests/e2e/auth-closure.spec.ts`
- `Frontend/tests/e2e/auth.spec.ts`
- `Frontend/tests/e2e/athlete-flow.spec.ts`
- `Frontend/tests/e2e/championship-closure.spec.ts`
- `Frontend/tests/e2e/mock.spec.ts`
- `Frontend/tests/e2e/responsive.spec.ts`
- `Frontend/tests/e2e/teams.spec.ts`
- `Frontend/tests/e2e/visual-closure.spec.ts`
- `Frontend/playwright.config.ts`
- `Frontend/scripts/run-e2e.mjs`
- `Frontend/package.json`
- `Frontend/package-lock.json`
- `docs/RELATORIO_FECHAMENTO_ATLETA.md`
- `docs/MATRIZ_TESTES_FECHAMENTO_ATLETA.csv`
- `docs/PARECER_RELEASE_ATLETA.md`
- `docs/evidence/screenshots/*`


Para evidência por caso, consultar a matriz que acompanha este relatório.
