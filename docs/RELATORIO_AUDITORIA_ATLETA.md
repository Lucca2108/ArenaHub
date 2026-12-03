# Relatório de auditoria funcional — módulo do atleta e capitão

**Data:** 03/12/2026  
**Branch:** `feature/athlete-module`  
**Commit:** `cf3e59df47b3ad8d61b0b925b1b4620966f7fbfe`  
**Escopo:** diagnóstico funcional, integração e segurança. Nenhuma correção de produto foi feita.

## Resumo executivo

Os fluxos básicos de cadastro/login de atleta, criação de equipe, convite, gerenciamento de elenco e inscrição/aprovação passaram em chamadas HTTP locais contra um SQLite descartável. A sessão do capitão permaneceu utilizável após inscrição e aprovação. O logout relatado **não foi reproduzido**.

A evidência anterior do usuário mostra `POST /api/auth/login` com HTTP 401 na rota `/login`. Isso é uma falha de autenticação anterior à inscrição e não prova que o endpoint de inscrição desconectou uma sessão válida. Na implementação examinada, erros HTTP lançam `ApiError`; a limpeza de sessão ocorre no logout explícito. A causa do incidente original permanece **não confirmada**. Conta criada no Mock ou divergência entre credenciais/bases é hipótese, não conclusão.

Build de produção e smoke test da API passaram. Não houve E2E de navegador, PostgreSQL local representativo, fluxo completo de chaveamento/resultados nem regressão funcional administrativa. Assim, a branch **não recebe aprovação para merge** nesta auditoria: faltam verificações de alto valor apesar dos fluxos básicos testados terem passado.

## Repositório e diferenças

- Estado inicial do Git limpo; branch acompanhava `origin/feature/athlete-module`.
- `main...HEAD`: 22 arquivos, 1.303 inserções e 145 remoções; `git diff --check` sem problemas.
- A branch adiciona telas e serviços do atleta/capitão, APIs/modelos para membros, convites, notificações e inscrições, e migração `0003_athlete_module`.
- Cadeia Alembic: `0001_initial → 0002_frontend_contract → 0003_athlete_module`. A 0003 tolera colunas existentes e interrompe, em vez de apagar, uma tabela legada `team_members` não vazia.
- O build Next.js compilou todas as rotas e TypeScript. `Frontend/package.json` não possui scripts de teste/lint nem Playwright/Cypress.

## Ambiente e método

- API FastAPI local em `127.0.0.1:8766`, apontada explicitamente para SQLite temporário, sem dados de produção.
- Frontend configurado em modo API (`NEXT_PUBLIC_DATA_MODE=api`); `npm run build` passou.
- `alembic upgrade head` passou em SQLite temporário vazio (0001→0003); também foi exercitada uma estrutura legada sintética. O Alembic/SQLite emitiu aviso de reflexão não suportada do índice de expressão `uq_users_nickname_lower`, sem impedir a migração.
- `Backend/scripts/smoke_test.py http://127.0.0.1:8766` passou: cadastro sem privilégio administrativo, login, perfil, equipe/capitão, convite, duplicidade 409, aceite, roster, reserva, transferência de capitão, negações 403 e notificações.
- Fluxo adicional local: atleta cadastrado/logado → equipe → organizador cria torneio → capitão inscreve (201, `pending`) → organizador aprova → atleta consulta `approved` e `GET /users/me` responde 200.
- Nenhum navegador foi automatizado. Não há teste de frontend configurado. O build comprova compilação/tipos, não interação visual.

## Resumo quantitativo

Os 97 cenários identificados no CSV correspondem a AUTH 20, TEAM 15, INV 14, REG 27 e CHAMP 21.

| Módulo | Total | Passaram | Falharam | Parciais | Bloqueados | Não implementados | Não testados | Não aplicáveis |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Autenticação | 20 | 3 | 0 | 3 | 0 | 0 | 14 | 0 |
| Equipes | 15 | 7 | 0 | 2 | 0 | 0 | 6 | 0 |
| Convites | 14 | 5 | 0 | 1 | 0 | 0 | 8 | 0 |
| Inscrições | 27 | 3 | 0 | 4 | 0 | 0 | 20 | 0 |
| Campeonatos/chaveamento | 21 | 0 | 0 | 2 | 0 | 0 | 19 | 0 |
| **Total** | **97** | **18** | **0** | **12** | **0** | **0** | **67** | **0** |

Taxa de aprovação entre conclusivos: 18/(18+0) = **100%**. É uma amostra pequena: 30/97 (30,9%) receberam alguma execução, 12 foram parciais e 67 não foram testados. O percentual não mede conclusão do projeto. Veja cenários individualizados em [RESULTADOS_TESTES_ATLETA.csv](RESULTADOS_TESTES_ATLETA.csv).

## Achados por área

### Autenticação e sessão

Cadastro via API atribuiu `jogador`; login válido e leitura de perfil passaram. O smoke tentou cadastro com papel `organizador` e recebeu papel de atleta. Inspeção de `AuthContext`/`httpApi` não encontrou logout automático por 401/403; erros são propagados como `ApiError`, e `clearSession` ocorre no logout explícito.

O screenshot do incidente mostra `POST /api/auth/login` → **401** em `/login`. Não há captura do endpoint de inscrição, body, headers, estado do token antes/depois ou remoção do armazenamento. Portanto não se pode atribuir esse 401 à inscrição nem dizer que a sessão foi encerrada pelo backend.

### Equipes e convites

O smoke HTTP verificou criação e capitão automático, listagem, convite, conflito duplicado 409, aceite pelo convidado, consulta de membros, posição reserva, transferência de capitão e bloqueio 403 ao editar como não capitão. O endpoint de criar torneio também negou atleta (403). Recusa/cancelamento, usuário destinatário errado, remoção, atualização visual após reload e persistência no navegador não foram testadas.

### Inscrições e campeonatos

O fluxo mínimo de inscrição persistiu no SQLite e avançou de `pending` para `approved`; a sessão continuou respondendo 200. Não foram executados: duplicidade, lotação/concorrência, prazo fechado, torneio iniciado/finalizado, equipe alheia, elenco insuficiente, recusa, organizador alheio, notificações de aprovação/recusa, chaveamento, calendário, classificação, partidas e resultados.

### Frontend e modo de dados

As rotas compiladas incluem dashboard, equipes, campeonatos, partidas, notificações e perfil do atleta. A página pública `/` contém lista hard-coded de campeonatos e links para IDs de demonstração, mesmo com a configuração geral em modo API. Mock mantém banco próprio em localStorage e usuário de demo; uma conta Mock não é automaticamente conta da API. A experiência entre modos não foi verificada.

O perfil deriva métricas dos resultados da equipe, não estatísticas individuais verificadas. Avatar e logo aparecem como URLs; upload não foi validado. Não foi confirmado um fluxo público de cadastro de organizador; a API impede promoção por cadastro público.

### Dados, permissões e regressão administrativa

Migrações SQLite vazia e sintética legado passaram; integridade completa de chaves estrangeiras, cascatas, transações, concorrência e compatibilidade PostgreSQL não foi verificada. Não houve migration no Neon/produção. Cenários locais limitados retornaram 403/409 corretamente e não revelaram falha grave; isso não constitui auditoria exaustiva de segurança.

Não foi rodado fluxo do painel organizador contra `main`; o build apenas prova compilação das telas e não valida CRUD, inscrição administrativa, geração de jogos ou resultados. Ausência de regressões não pode ser afirmada.

## Diagnóstico específico do logout

1. **Reproduzido?** Não no fluxo isolado da API.
2. **Página/ação da evidência original:** `/login`; aparente tentativa de autenticar. Não há evidência de clique em inscrição nesse registro.
3. **Requisição/código:** `POST /api/auth/login`, 401 (screenshot do usuário). Corpo e resposta completos não fornecidos.
4. **Token enviado, válido ou removido?** Indeterminável para o incidente. No nosso fluxo, após login e inscrição, `/users/me` retornou 200.
5. **Permissões e registro:** capitão foi autorizado; inscrição local retornou 201, foi aprovada e consultada depois. O que ocorreu no banco do incidente é desconhecido.
6. **Quem deslogou?** Nenhuma função automática foi encontrada no tratamento HTTP examinado; a função de limpar sessão é chamada pelo logout explícito. Não foi possível atribuir a tela observada a uma função.
7. **Origem:** não confirmada. Hipótese plausível é credencial criada no Mock ou diferença de banco/configuração; 401 apenas indica que aquela tentativa de login não foi aceita.
8. **Arquivos a revisar caso persista:** `Frontend/src/contexts/AuthContext.tsx`, `Frontend/src/services/httpApi.ts`, `Frontend/src/services/api.ts`, `Frontend/src/app/login/page.tsx`, `Frontend/src/app/atleta/campeonatos/page.tsx`, `Backend/app/main.py`.
9. **Validação posterior:** reproduzir em browser com conta da API; preservar Network log; registrar método/URL/status e presença do token (nunca seu valor); conferir armazenamento antes/depois e correlacionar com logs e banco local descartável; chamar `/users/me` após a tentativa.

## Incidente durante a preparação dos testes

Em uma tentativa anterior de preparação, um processo auxiliar não herdou a configuração SQLite e inseriu um único usuário organizador de teste no PostgreSQL configurado pelo `.env`. O fato foi comunicado ao usuário, o registro aleatório isolado foi localizado e removido após verificação de que não tinha referências. Não houve migração remota nem alteração de outros registros. Essa operação não integra os resultados aprovados. Os testes finais documentados usaram SQLite temporário.

## Parecer

| Pergunta | Resposta baseada na evidência |
|---|---|
| Fluxo integral do atleta/capitão funciona? | Não demonstrado; cadastro, equipe, convite e parte de inscrição passaram pela API, mas UI e muitos cenários não foram testados. |
| Capitão convida jogador? | Convite/aceite por API passou; interface e variações não cobertas. |
| Capitão inscreve equipe? | O caso básico local passou (201 pending → approved); limites, rejeições e browser faltam. |
| Atleta acompanha campeonato/chaveamento? | Consulta de inscrição aprovada passou; bracket, jogos e classificação não testados. |
| Autenticação é estável? | Sessão sobreviveu ao caso API executado; browser e causa do 401 original inconclusivos. |
| Há regressão administrativa? | Não determinado, sem regressão funcional executada. |
| Há falha grave de segurança? | Nenhuma encontrada no escopo limitado; cobertura não é exaustiva. |
| Apta a merge? | **Não aprovada por esta auditoria** até concluir E2E, erros de inscrição, campeonatos e regressão administrativa/PostgreSQL representativo. |

Backlog em [BACKLOG_CORRECOES_ATLETA.md](BACKLOG_CORRECOES_ATLETA.md).

## Estado final

Nenhum arquivo de aplicação, configuração ou branch `main` foi alterado. Sem commit, push ou merge. Os três documentos em `docs/` são os artefatos desta tarefa. Nenhum teste final foi executado em banco remoto.

