# Parecer de release — módulo do atleta

**Branch:** `feature/athlete-module`  
**HEAD:** `cf3e59df47b3ad8d61b0b925b1b4620966f7fbfe`  
**Estado recomendado:** **apto para revisão final e merge condicional**, sem executar o merge nesta rodada.

## Evidências

- Matriz: 97 cenários; 16 tiveram execução direta para fechar pendências, 79 têm regressão executada mapeada, 1 é N/A por requisito ainda não definido e 1 incidente continua não reproduzido. Totais extraídos da matriz.
- SQLite: integração 17/17, smoke, migração, admin, guardas, compileall e probe de restart passaram.
- PostgreSQL local descartável: integração 17/17 e migração 0002→0003 passaram.
- Playwright Chromium contra API SQLite: 19/19 aprovados, incluindo 401 atrasado de token antigo; modo Mock passou em execução separada (1/1).
- `npm run build` e `tsc --noEmit` passaram; lint não está configurado no projeto.

## Riscos residuais

- REG-25 não foi reproduzido e sua causa continua desconhecida; os fluxos essenciais de autenticação passaram, incluindo expiração, logout e restart/rotação controlados.
- REG-12 depende de uma decisão do produto sobre elenco configurável; não deve bloquear enquanto a regra não for aprovada.
- Revisão visual focada em legibilidade/overflow dos fluxos capturados; não equivale a auditoria integral de contraste e leitor de tela.
- Docker Compose não foi executado; PostgreSQL foi testado de forma real em cluster local descartável.
- Deploy deve definir `DATABASE_URL` explicitamente: sem ela, a configuração atual ainda seleciona SQLite local, mesmo em ambiente staging/production. Definir também `NEXT_PUBLIC_DATA_MODE=api` e manter `SECRET_KEY` estável entre reinícios.
- `Frontend/package-lock.json` permite instalação reproduzível com `npm ci`; `Backend/requirements.txt` usa faixas `>=` e ainda não fixa todas as versões.

## Recomendação

Nenhuma falha bloqueante foi observada na cobertura executada. Recomendo avançar para revisão humana do diff e merge condicional, mantendo REG-25 como risco registrado e sem implementar tamanho mínimo de elenco antes da aprovação da regra. Nenhum commit, push, merge ou deploy foi feito.
