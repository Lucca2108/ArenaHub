# Relatório de validação final — módulo do atleta

**Data:** 3 de dezembro de 2026  
**Branch:** `feature/athlete-module`  
**HEAD avaliado:** `cf3e59df47b3ad8d61b0b925b1b4620966f7fbfe`  
**Decisão:** não recomendado para merge nesta rodada.

## Resumo executivo

A rodada final corrigiu a autorização de edição da própria equipe pelo capitão e alinhou o cliente HTTP ao método `PUT` aceito pela API. A edição foi exercitada na UI; um jogador que não é capitão não recebe o controle. O perfil agora identifica explicitamente as métricas como estatísticas agregadas da equipe, sem apresentá-las como desempenho individual.

Foram executados 17 testes modulares de integração em SQLite e PostgreSQL 18 descartáveis, testes de migração, E2E no Chromium, build, verificação TypeScript, smoke e guardas de segurança. Não houve regressão identificada no fluxo administrativo coberto, comparado com `main` em worktree temporária. Nenhum commit, push ou merge foi feito.

A matriz consolida 97 cenários: **79 PASSOU, 6 PARCIAL, 10 NÃO TESTADO, 1 NÃO APLICÁVEL e 1 NÃO REPRODUZIDO**. Não houve falha funcional observada nos cenários concluídos. Isso não equivale à aprovação de todos os 97 casos. O incidente original de perda de sessão segue não reproduzido, há cenários de autenticação e páginas de campeonato por validar, e a regra de elenco mínimo depende de decisão de produto. O parecer é, portanto, **não pronto para merge**.

## Comparação das rodadas

| Rodada | Passou | Parcial | Não testado | Outros | Cobertura/conclusão |
|---|---:|---:|---:|---:|---|
| Auditoria inicial | 18 | — | — | — | Linha de base registrada nos artefatos anteriores. |
| Reteste intermediário | 49 | 2 | 46 | — | 51/97 tiveram alguma execução; não representa cobertura total. |
| Validação final | 79 | 6 | 10 | 1 N/A; 1 não reproduzido | 87 IDs com status de execução conclusivo ou parcial, mais dois estados explicitamente diferenciados. |

Os 97 IDs e os resultados de cada rodada estão em [MATRIZ_TESTES_FINAL_ATLETA.csv](MATRIZ_TESTES_FINAL_ATLETA.csv). O arquivo [RESULTADOS_RETESTES_ATLETA.csv](RESULTADOS_RETESTES_ATLETA.csv) teve os cenários e resultados esperados reconstruídos por ID a partir do CSV original; os 97 cenários estão preenchidos.

## Resultado por módulo

| Módulo | Total | Passou | Parcial | Não testado | N/A | Não reproduzido |
|---|---:|---:|---:|---:|---:|---:|
| Autenticação (AUTH) | 20 | 10 | 6 | 4 | 0 | 0 |
| Campeonatos e partidas (CHAMP) | 21 | 19 | 2 | 0 | 0 | 0 |
| Convites (INV) | 14 | 14 | 0 | 0 | 0 | 0 |
| Inscrições (REG) | 27 | 23 | 0 | 2 | 1 | 1 |
| Equipes (TEAM) | 15 | 13 | 0 | 2 | 0 | 0 |
| **Total** | **97** | **79** | **6** | **10** | **1** | **1** |

## Execuções e evidências

### API, regras e migrações

- `python scripts/test_environment.py integration`: 17/17 testes passaram em SQLite temporário.
- `python scripts/test_environment.py postgres`: 17/17 passaram em PostgreSQL 18 recém-criado e vinculado somente a `127.0.0.1`; migrações Alembic 0001–0003 aplicadas. Na corrida por última vaga, duas requisições simultâneas resultaram em uma inscrição aceita (201) e outra rejeitada (422), sem ultrapassar a capacidade.
- `python scripts/test_environment.py postgres-migration`: atualização de schema legado 0002→0003 passou; dados de usuários, equipes, torneio e inscrição foram preservados, capitão foi associado, colunas adicionais e `account_status` sobreviveram, e FKs, índice de status e unicidade de nickname sem distinção de caixa foram conferidos.
- `python scripts/test_environment.py migration`: migração legada em SQLite passou com preservação de dados e asserções de FK/índice.
- `python scripts/test_environment.py smoke`: passou em SQLite descartável.
- `python -m unittest scripts.test_database_safety -v`: 5/5 guardas passaram.
- `python -m compileall -q app scripts`: passou.

Os testes de integração cobrem autenticação e cadastro, permissões de equipe/capitão, ciclo de convites, propriedade e capacidade de inscrição, formatos de torneio e geração de chaveamento. O banco PostgreSQL foi criado para esta validação em diretório temporário; nenhum `.env`, serviço remoto ou banco existente foi usado. A configuração do Compose foi analisada, mas o daemon Docker não estava disponível; isso não bloqueou a execução real em PostgreSQL local descartável.

### Browser e frontend

- `npm run test:e2e`: 3 testes passaram (fluxo integrado, autenticação e responsividade), sem mock de rede no fluxo API.
- `python scripts/test_environment.py teams`: edição da equipe pelo capitão passou; PUT respondeu 200 e o controle não apareceu para jogador comum.
- `python scripts/test_environment.py mock`: passou para banner demo, link de detalhe e sessão demo isolada.
- `python scripts/test_environment.py responsive`: passou em cinco rotas (`/atleta`, equipes, campeonatos, partidas e perfil) em 1440×900 e 390×844, sem overflow horizontal. Foram preservadas dez capturas em [docs/evidence/screenshots](evidence/screenshots).
- `npm run build`: passou.
- `npx tsc --noEmit`: passou.
- Não há script de lint configurado no `package.json`; lint não foi declarado como aprovado.

As capturas documentam as dimensões e rotas navegadas. A revisão visual não cobre toda a auditoria de contraste, skeleton/loading, todos os estados vazios/erro nem páginas administrativas completas.

### Regressão administrativa

O mesmo probe HTTP foi executado no branch atual e em worktree detached temporária de `main` (`3f95bb3f45884c99f6e8f1116b64ca7e4746164d`), cada qual com banco SQLite temporário independente. Login de organizador sintético, CRUD de equipe e torneio, inscrição administrativa e ciclo de partida (gerar, editar, registrar resultado e finalizar) passaram em ambos. Não foi detectada diferença no conjunto coberto. Isso não afirma equivalência de todas as rotas administrativas.

## Pendências e classificação REM

| Item | Estado final | Evidência/limite |
|---|---|---|
| REM-01 — incidente de sessão | Parcial; incidente não reproduzido | Cadastro/login e erros de negócio foram exercitados com sessão persistida. A causa do HTTP 401 reportado na tela de login não foi confirmada. |
| REM-02 — regras de inscrição | Parcial | Propriedade, duplicidade, prazo/estado, notificações, capacidade e concorrência cobertos. REG-12 é N/A porque não há regra de quantidade mínima de elenco definida; requer decisão de produto. |
| REM-03 — torneios | Parcial | Geração de pontos corridos, brackets de 4/5/8 equipes, bye, resultados e avanço foram cobertos na API/browser. Classificação pública, desempates e telas de próximos jogos/histórico não têm cobertura independente completa. CHAMP-13 e CHAMP-16 seguem não testados. |
| REM-04 — painel administrativo | Passou para o ciclo testado | CRUD e ciclo administrativo comparados com `main`; cobertura limitada às operações descritas acima. |
| REM-05 — migração PostgreSQL legado | Passou | Banco descartável PostgreSQL 18, preservação de dados e constraints/índices verificadas. |
| REM-06 — equipes e convites | Passou nos cenários da matriz | API cobre permissões e transições; E2E cobre convite/aceite em sessões distintas e edição de equipe pelo capitão. |
| REM-07 — API vs Mock | Passou nos fluxos delimitados | Testes separados confirmam sessão/dados demo e dados/IDs API nos fluxos cobertos; não significa paridade de cada rota. |
| REM-08 — perfil/avatar | Parcial por escopo de produto | Agregados rotulados como estatísticas da equipe. Não há teste nem implementação de upload de avatar; métricas individuais exigem fonte/requisito. |
| REM-09 — schema e índices | Passou | FKs e índices/assertivas conferidos em SQLite e PostgreSQL. |
| REM-10 — responsividade e visual | Parcial | Cinco rotas e dois viewports sem overflow, dez capturas. Contraste e estados visuais abrangentes pendem revisão manual. |
| REM-11 — cobertura integral dos 97 | Parcial | 79 aprovados, seis parciais, dez não testados, um N/A e um não reproduzido. |
| REM-12 — build/TypeScript | Passou | Build Next.js e `tsc --noEmit` concluíram com exit code 0. |

## Limitações conhecidas que impedem recomendar merge

1. REM-01 permanece sem causa reproduzida; AUTH-12/13 (expiração/logout) e redirecionamentos protegidos não foram demonstrados individualmente.
2. Dez casos não foram reexecutados, seis são parciais. CHAMP-13 (classificação/desempate) e CHAMP-16 (próximas partidas) seguem sem asserção própria.
3. O produto ainda não define se existe tamanho mínimo de elenco para inscrição. Nenhuma regra foi inventada durante esta validação.
4. As capturas são evidência de viewport e navegação, não substituem uma avaliação visual completa de acessibilidade e estados.

## Segurança, repositório e status

O PostgreSQL temporário foi restrito a loopback e criado em pasta temporária; a limpeza foi executada ao final. Worktree comparativa de `main` removida. O branch principal não foi alterado. `git diff --check` não apontou erros de whitespace. Permanecem alterações locais sem commit, incluindo alterações prévias que foram preservadas.
