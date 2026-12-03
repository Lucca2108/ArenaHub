# Correções e retestes — módulo do atleta

**Data:** 03/12/2026  
**Branch:** `feature/athlete-module`  
**Base da auditoria anterior:** `cf3e59df47b3ad8d61b0b925b1b4620966f7fbfe`  
**Banco usado nesta etapa:** SQLite novo e temporário por execução. Nenhuma migração ou escrita foi feita no PostgreSQL remoto.

## Resumo

Foi criado um ambiente de testes fail-closed: testes exigem `ENVIRONMENT=test`, `TEST_DATABASE_URL` e `ARENAHUB_TEST_ROOT`; rejeitam PostgreSQL remoto e SQLite fora da raiz temporária. Migrações, seeds e smoke rodam dentro de subprocessos com ambiente explícito. O E2E cria o banco, executa migrações, inicia API e frontend em modo API, sem mocks de requisição, e remove a pasta temporária ao terminar.

O teste Playwright em Chromium passou **1 cenário E2E completo**, exercitando dois torneios (pontos corridos e eliminatória), contas independentes de atleta/capitão/organizador, convite e aceite, inscrições aceitas e rejeitadas, aprovações, partidas, placares, classificação, notificações, recarga e páginas públicas. As respostas 401, 403, 404, 409, 422, 500 e falha de conexão não limparam a sessão ainda válida. A validação usou localStorage para confirmar presença da sessão e `/users/me` para confirmar autenticação após erros.

Os 97 cenários foram mantidos no CSV de reteste. Nesta etapa: **49 passaram, 2 parciais e 46 não foram reexecutados**. Não houve falhas funcionais observadas. O CSV diferencia ausência de reteste de falha e preserva o status anterior.

| Módulo | Total | Aprovados antes | Aprovados depois | Falhas atuais | Parciais | Bloqueados | Não testados |
|---|---:|---:|---:|---:|---:|---:|---:|
| Autenticação | 20 | 3 | 13 | 0 | 0 | 0 | 7 |
| Equipes | 15 | 7 | 5 | 0 | 1 | 0 | 9 |
| Convites | 14 | 5 | 7 | 0 | 0 | 0 | 7 |
| Inscrições | 27 | 3 | 14 | 0 | 1 | 0 | 12 |
| Campeonatos/chaveamento | 21 | 0 | 10 | 0 | 0 | 0 | 11 |
| **Total** | **97** | **18** | **49** | **0** | **2** | **0** | **46** |

- Taxa entre retestes conclusivos: **49/49 = 100%**. É uma taxa dos casos retestados, não dos 97 cenários.
- Cobertura com alguma execução nesta etapa: **51/97 = 52,6%**, contando o cenário parcial.
- Aprovação completa do universo: **49/97 = 50,5%**.
- E2E: **1 teste Playwright**, com os dois formatos no mesmo fluxo.
- Itens de auditoria totalmente resolvidos: **2 (AUD-03 e AUD-12)**; parcialmente resolvidos: **7**; não reproduzido: **1**; bloqueado: **1**; não resolvido: **1**.

Detalhes cenário a cenário: [RESULTADOS_RETESTES_ATLETA.csv](RESULTADOS_RETESTES_ATLETA.csv). Os documentos anteriores permanecem intactos.

## AUD-01 — perda de sessão: não reproduzido

- **Relato/evidência inicial:** o screenshot fornecido mostra `POST /api/auth/login` com HTTP 401 na rota `/login`. Isso indica login recusado e, por si só, não demonstra logout durante uma inscrição já autenticada.
- **Causa confirmada:** nenhuma. O caso relatado não foi reproduzido em conta nova criada no modo API; não foi encontrada evidência para atribuir a causa a hidratação, redirecionamento ou token.
- **Teste atual:** no browser, login inválido gerou 401 enquanto outra sessão válida permanecia armazenada e consultável; respostas 401 por token inválido, 403/404/409/422/500 e indisponibilidade foram sondadas com `fetch` nativo, verificando que o item de sessão permaneceu no localStorage. A inscrição aceita (201) e o limite cheio (422) foram acionados pela UI real. O 409 de duplicidade e 403 de não capitão foram probes diretos da API. Portanto, a suíte não afirma que todos os códigos foram gerados por botões/componentes; a inspeção de `httpApi.ts` confirma que erros são lançados como `ApiError`, e a limpeza da sessão ocorre no logout explícito do `AuthContext`.
- **Correção de produto:** não foi feita alteração especulativa no AuthContext ou no serviço HTTP. A correção nesta etapa foi de cobertura e reprodutibilidade do ambiente. O incidente original permanece não confirmado; comparar a conta/credenciais do screenshot com a conta API criada é uma pendência de diagnóstico.
- **Arquivos envolvidos:** `Frontend/src/contexts/AuthContext.tsx`, `Frontend/src/services/httpApi.ts`, tela de login/inscrições (sem mudança funcional de autenticação); novo teste `Frontend/tests/e2e/athlete-flow.spec.ts`.
- **Parecer:** **Não reproduzido**. O capitão conseguiu inscrever equipe, manter a sessão após operações aprovadas e rejeitadas e atualizar a página sem logout.

## AUD-02 a AUD-12

| ID | Problema e causa/evidência | Correção/arquivos | Testes e resultado | Situação e pendências |
|---|---|---|---|---|
| AUD-02 | Cenários negativos e de concorrência de inscrição tinham pouca cobertura. E2E confirmou limite cheio (422), não capitão (403), duplicidade (409), capitão (201), aprovação e persistência. | Não se alterou regra de negócio sem falha comprovada. Novo fluxo em `Frontend/tests/e2e/athlete-flow.spec.ts`. | Browser real + API + SQLite temporário; status e sessão verificados. | **Parcialmente resolvido**: 14/27 aprovados agora; prazo, iniciado/finalizado, elenco mínimo, autorização cruzada e corrida pela última vaga continuam sem reteste. |
| AUD-03 | Não havia E2E real preparado. | Playwright Chromium, `Frontend/playwright.config.ts`, scripts npm e wrapper `Backend/scripts/test_environment.py`; traces/screenshots em falha, artefatos sanitizados. | 1 teste E2E passou em 2 formatos, usando ações UI e backend real sem mock de rede. | **Resolvido** para a lacuna de infraestrutura/fluxo principal; cobertura dos 97 casos continua separada. |
| AUD-04 | Geração, classificação e resultado não tinham validação browser completa. | Teste cobre admin aprovar, iniciar, gerar e finalizar partida; página pública de detalhes agora busca IDs reais e expõe chaveamento/classificação: `Frontend/src/app/page.tsx`, `Frontend/src/app/campeonatos/[id]/page.tsx`. | Ponto corrido: tabela exibiu as duas equipes; eliminatória: chave e partida/resultados visíveis; partida do atleta e resultado consultados. | **Parcialmente resolvido**: sem avançar fase, time ímpar, empate, bye ou finalizar campeonato com bracket multi-round. |
| AUD-05 | Regressão completa do organizador e comparação funcional com `main` não foram feitas. | Sem modificação geral do painel. O E2E usa o fluxo administrativo existente. | Criar campeonato, aprovar inscrições, gerar/iniciar partida e registrar resultado passaram nos dois formatos. | **Parcialmente resolvido**: não houve comparação de CRUD e demais rotas contra `main`; cobertura admin está restrita ao fluxo usado pelo atleta. |
| AUD-06 | PostgreSQL local representativo não estava disponível com destino/credencial de teste comprovados. | Nenhuma tentativa de conexão remota. Guardas em `Backend/app/test_safety.py`. | Migrações Alembic 0001–0003 em SQLite temporário passaram. | **Bloqueado** para PostgreSQL: não usar `.env`; falta banco local descartável e acesso de teste explicitamente configurado. |
| AUD-07 | Home pública podia exibir torneios hard-coded/IDs sem relação com o backend. | `Frontend/src/app/page.tsx`, `Frontend/src/app/campeonatos/page.tsx` e detalhe carregam dados/IDs reais da API; Mock usa serviço Mock quando esse modo está ativo. | E2E API validou links e detalhes com IDs retornados pelo backend. | **Parcialmente resolvido**: modo Mock e equivalência entre modos não foram retestados em browser. |
| AUD-08 | Convites sem cobertura de recusa, cancelamento e autorização completa. | Sem mudança de regra; E2E cobre busca, envio, aceite e atualização. | Chromium: busca do atleta, POST convite 201, PATCH aceite 200, telas atualizadas. | **Parcialmente resolvido**: recusa/cancelamento, destinatário incorreto, duplicação e convite por não capitão seguem sem reteste. |
| AUD-09 | Métricas agregadas de equipe no perfil e expectativas individuais não esclarecidas. | Nenhuma mudança sem requisito confirmado. | Não retestado. | **Não resolvido**; requer decisão de produto e fonte de dados individuais. |
| AUD-10 | SQLite exibe aviso ao refletir índice baseado em expressão; PostgreSQL/índices não foram comparados. | Nenhuma mudança de schema especulativa. | Migrações passam; warning de reflexão do índice `uq_users_nickname_lower` continua visível. | **Parcialmente resolvido**: validar índices e FKs em PostgreSQL local e adicionar asserções específicas de schema. |
| AUD-11 | Layout mobile e estados visuais não tinham inspeção de browser. | Sem redesenho; novo teste navega e valida estados funcionais centrais. | E2E Chromium em viewport padrão passou; sem viewport mobile ou revisão visual sistemática. | **Parcialmente resolvido**: checklist visual responsivo permanece pendente. |
| AUD-12 | Um teste anterior escreveu no banco do `.env` ao perder a configuração do subprocesso. | `Backend/app/test_safety.py`, `Backend/app/database.py`, `Backend/scripts/test_environment.py`, `Backend/scripts/smoke_test.py`, seed e testes da guarda. | 5/5 guardas passaram; readiness confirmou SQLite; smoke, migrações e E2E passaram em pastas temporárias novas, com env explícito e limpeza. | **Resolvido** para os caminhos fornecidos de teste. Não executar scripts de teste fora do wrapper/documentação. |

## Falhas, ajustes e evidências

O E2E teve falhas de seletor/fixture durante a preparação (ambiguidade de `role=alert`, contagem prematura da home, seletor amplo para partidas já finalizadas e Authorization ausente em chamada `fetch` direta do próprio teste). Foram ajustados os seletores e o cabeçalho do teste, sem contornar validação da aplicação. A execução final passou. Nenhuma dessas falhas foi registrada como falha funcional do produto.

Validações finais realizadas nesta etapa:

- `python -m compileall -q app scripts`: passou.
- `python scripts/test_database_safety.py`: 5/5 passou.
- `python scripts/test_environment.py smoke`: passou; migrações 0001–0003 e operações HTTP do smoke passaram em SQLite temporário.
- `npm run test:e2e`: 1/1 passou, 2 formatos.
- `npm audit`: 0 vulnerabilidades após atualização do lockfile; Next resolveu para 16.5.0 dentro da faixa declarada.
- Lint: não executado porque o frontend não declara script/configuração de lint.
- `npm run build`: passou e gerou as rotas Next.js; a etapa TypeScript do próprio build terminou sem erro.
- `npx tsc --noEmit`: passou.

O warning de reflection SQLite do índice por expressão não impediu as migrações. Não foi executado PostgreSQL local representativo. Não foram usados tokens reais, senhas reais, conexão remota, merge, commit, push ou deploy.

## Recomendação

**A branch ainda não está pronta para merge.** Embora o fluxo principal no browser e o isolamento P0 tenham passado, 46 dos 97 cenários não foram reexecutados, há áreas P1 parciais e a validação representativa em PostgreSQL segue bloqueada. A causa do 401 relatado originalmente também continua sem confirmação.
