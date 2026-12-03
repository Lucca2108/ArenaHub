# Backlog remanescente — módulo do atleta

Branch revisada: `feature/athlete-module`. O E2E principal passou, mas esta branch **ainda não deve ser mesclada** enquanto itens P1 abaixo não tiverem evidência suficiente.

| ID | Prioridade | Pendência | Critério de fechamento |
|---|---|---|---|
| REM-01 / AUD-01 | P1 | Descobrir a causa do 401 visto em `/login`; não se reproduziu logout numa sessão API válida. | Reproduzir com a conta que falha ou com contexto equivalente; distinguir login recusado de token expirado e registrar status sem token. |
| REM-02 / AUD-02 | P1 | Retestar 12 cenários REG: prazo; torneio iniciado/finalizado; elenco insuficiente; recusa; autorização de organizador; notificações de aprovação/recusa; vagas; última vaga concorrente; demais casos do CSV. | Casos de integração contra SQLite descartável, incluindo concorrência real ou teste transacional. |
| REM-03 / AUD-04 | P1 | Validar bye, número ímpar, desempate/empate, avanço de fase, alteração de chave, finalização e histórico em eliminatória com mais de uma rodada. | E2E/browser e asserts de API para um bracket com pelo menos 4 equipes. |
| REM-04 / AUD-05 | P1 | Regressão mais ampla do painel do organizador e comparação com `main` sem alterar `main`. | Cobrir operações administrativas fora do fluxo de aprovação/partida e registrar comparação isolada. |
| REM-05 / AUD-06 | P1 | Validar a migração em PostgreSQL **local descartável** representativo, incluindo dados legados. | URL local explicitamente opt-in com banco `arenahub_test_*`; não apontar para `.env`/Neon; verificar colunas, índices, FKs e dados pós-upgrade. |
| REM-06 / AUD-08 | P2 | Testar recusa/cancelamento, destinatário incorreto, convite duplicado, integrante existente e permissões. | API + UI com dois contextos independentes e recarga entre transições. |
| REM-07 / AUD-07 | P2 | Comparar home/lista/detalhe entre `api` e `mock`. | Playwright por modo, confirmar que IDs e avisos refletem o modo ativo. |
| REM-08 / AUD-09 | P2 | Confirmar se o perfil deve mostrar estatísticas individuais ou agregadas da equipe; validar upload de avatar se requerido. | Requisito de produto aprovado e teste correspondente. |
| REM-09 / AUD-10 | P2 | Comparar constraints/índices em banco PostgreSQL local; o refletor SQLite continua emitindo warning para índice de expressão. | Asserções de schema SQLite/PostgreSQL e registro de warning conhecido. |
| REM-10 / AUD-11 | P3 | Revisão visual e funcional em viewport mobile, loading/erro/vazio e contraste. | Checklist manual em viewport estreito e screenshots revisados. |
| REM-11 | P1 | Reexecutar os 46 casos marcados `NÃO TESTADO` no CSV desta rodada. | Atualizar resultado por ID sem inferir aprovação a partir de inspeção estática ou de um fluxo vizinho. |
| REM-12 | P2 | Build de produção e verificação TypeScript final. | `npm run build` e `npx tsc --noEmit` com exit code 0. |

## Itens encerrados nesta etapa

- **AUD-03:** Playwright Chromium, runner, artefatos em falha e um fluxo E2E API completo operacionais.
- **AUD-12:** migração/smoke/seeds/testes requerem ambiente `test` e banco local temporário validado; testes da guarda passaram 5/5.

## Evidência funcional já obtida

- Cadastro e login de capitães/atletas pelo browser e login do organizador sintético isolado.
- Equipes, convite e aceite.
- Inscrição aprovada (201), time sem vaga (422), jogador sem capitania (403), inscrição duplicada (409).
- Persistência de sessão depois desses erros, login inválido (401), chamadas 403/404/409/422/500 e falha de conexão.
- Recarga, consulta de inscrições, duas equipes aprovadas, geração e resultado para pontos corridos e eliminatória.
- Classificação pública de pontos corridos, partidas/resultados do atleta, notificações e links para IDs públicos reais.

O detalhe por cenário/status está em [RESULTADOS_RETESTES_ATLETA.csv](RESULTADOS_RETESTES_ATLETA.csv); o método e as limitações estão em [RELATORIO_CORRECOES_ATLETA.md](RELATORIO_CORRECOES_ATLETA.md).
