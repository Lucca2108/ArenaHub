# Parecer pré-merge — módulo do atleta

**Decisão: NÃO PRONTO PARA MERGE.**

A validação final encontrou e corrigiu defeitos concretos na edição de equipes: a API agora permite que o capitão autenticado atualize sua própria equipe, mantendo a negação a terceiros, e o frontend usa `PUT`, conforme o contrato do backend. A UI foi exercitada para capitão e jogador comum. As métricas no perfil estão identificadas como agregados da equipe.

Build e TypeScript passaram; os testes modulares passaram em SQLite e PostgreSQL 18 descartáveis; migrações legadas, concorrência pela última vaga, fluxos API/Mock, E2E e probe administrativo comparado a `main` também passaram nos cenários documentados. Não houve falha funcional observada nos casos concluídos.

Ainda assim, a matriz de 97 cenários contém 79 aprovados, 6 parciais, 10 não testados, um não aplicável e um não reproduzido. A causa do incidente de sessão/401 segue sem confirmação, e há validações independentes de autenticação e de telas de campeonato em aberto. A regra de elenco mínimo precisa de decisão de produto. Esses itens impedem atestar prontidão de merge com a evidência atual.

## Condições recomendadas antes de reavaliar

1. Reproduzir ou fechar formalmente o diagnóstico do 401/logout com contexto equivalente ao relato e testar expiração, logout voluntário e redirects protegidos.
2. Executar os dez cenários ainda não testados e completar as seis verificações parciais, priorizando CHAMP-13 e CHAMP-16.
3. Registrar a decisão de produto sobre requisito de tamanho mínimo do elenco; atualizar REG-12 caso uma regra seja definida.
4. Completar revisão visual de acessibilidade/contraste e estados de carregamento, erro e vazio, se fizer parte dos critérios de release.
5. Reexecutar a matriz após as pendências e revisar o diff completo antes de qualquer merge.

O relatório técnico e os comandos/evidências estão em [RELATORIO_VALIDACAO_FINAL_ATLETA.md](RELATORIO_VALIDACAO_FINAL_ATLETA.md); a matriz por ID está em [MATRIZ_TESTES_FINAL_ATLETA.csv](MATRIZ_TESTES_FINAL_ATLETA.csv). Não foi feito commit, push ou merge.
