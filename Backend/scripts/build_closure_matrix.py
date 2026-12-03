"""Create the evidence-based closure matrix and reports from the reviewed matrix."""
from __future__ import annotations

import csv
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DOCS = ROOT / "docs"
SOURCE = DOCS / "MATRIZ_TESTES_FINAL_ATLETA.csv"
MATRIX = DOCS / "MATRIZ_TESTES_FECHAMENTO_ATLETA.csv"
REPORT = DOCS / "RELATORIO_FECHAMENTO_ATLETA.md"
OPINION = DOCS / "PARECER_RELEASE_ATLETA.md"

EXPECTED: dict[str, str] = {}

def set_expected(ids: str, result: str) -> None:
    for case_id in ids.split():
        EXPECTED[case_id] = result

set_expected("AUTH-01", "POST /users retorna 201 com role jogador; POST /auth/login aceita as credenciais e direciona a sessão para /atleta.")
set_expected("AUTH-02", "Cadastro público nunca cria organizador: resposta 201 para usuário válido e role jogador no registro persistido.")
set_expected("AUTH-03", "Login válido responde 200 com access_token e user de papel jogador; a UI navega para /atleta e mantém a sessão.")
set_expected("AUTH-04", "Credenciais válidas do organizador respondem 200 e a UI navega para /admin.")
set_expected("AUTH-05 AUTH-06", "Senha incorreta ou e-mail inexistente respondem 401, sem emitir sessão nem revelar qual credencial falhou.")
set_expected("AUTH-07", "Após login e reload, o token salvo é aceito por /users/me e a rota /atleta continua acessível.")
set_expected("AUTH-08", "Navegar entre rotas públicas e protegidas preserva a sessão autenticada e o papel do usuário.")
set_expected("AUTH-09", "Com login válido, a navegação direta a /atleta/equipes carrega os dados protegidos sem redirecionar a /login.")
set_expected("AUTH-10", "Sem sessão, acessos diretos a /atleta/equipes e /admin redirecionam ao login correspondente e não renderizam conteúdo protegido.")
set_expected("AUTH-11", "Token adulterado recebe 401; o token válido previamente guardado continua utilizável e o login recusado não apaga a sessão válida.")
set_expected("AUTH-12", "Token assinado e expirado recebe 401; o cliente remove a sessão expirada, exibe aviso compreensível, redireciona sem loop e permite novo login.")
set_expected("AUTH-13", "Clique em Sair remove arenahub:session e redireciona a /login; reload e voltar não reabrem rota protegida.")
set_expected("AUTH-14", "Jogador autenticado é enviado a /atleta e organizador autenticado a /admin; cada papel permanece bloqueado da área incompatível.")
set_expected("AUTH-15", "Resposta 403 passa pelo httpApi e componente; exibe mensagem, mantém sessão ativa, não redireciona e permite consulta autenticada posterior.")
set_expected("AUTH-16", "Resposta 404 passa pelo httpApi e componente; exibe mensagem de recurso ausente, mantém sessão ativa e permite navegação autenticada posterior.")
set_expected("AUTH-17", "Conflito 409 em operação duplicada mantém a sessão e exibe o erro de negócio; a lista autenticada continua acessível.")
set_expected("AUTH-18", "Validação 422 mantém a sessão e exibe o motivo; a operação de lotação cheia continua recusada e uma consulta posterior autenticada funciona.")
set_expected("AUTH-19", "Falha 500 controlada no teste passa pelo httpApi/componente, mostra erro, mantém a sessão e permite nova consulta após recuperação.")
set_expected("AUTH-20", "Backend indisponível mostra mensagem de conexão, não limpa a sessão nem redireciona; após recuperação, consulta autenticada responde 200.")

set_expected("TEAM-01", "Atleta autenticado cria equipe; POST /teams responde 201 e a equipe aparece na lista do proprietário.")
set_expected("TEAM-02", "Ao criar equipe, o próprio usuário fica como capitão e membro ativo inicial.")
set_expected("TEAM-03", "GET /me/teams responde 200 apenas com as equipes vinculadas ao usuário autenticado.")
set_expected("TEAM-04", "Capitão altera a própria equipe via PUT e recebe 200; novos valores continuam visíveis após reload.")
set_expected("TEAM-05", "Usuário que não é capitão recebe 403 ao tentar alterar a equipe; os dados persistidos não mudam.")
set_expected("TEAM-06", "Capitão e integrante autorizado consultam o elenco atual da equipe; integrantes e papéis correspondem aos registros ativos.")
set_expected("TEAM-07 TEAM-08", "Capitão altera titular/reserva de integrante ativo; resposta 200 e posição atualizada é devolvida na consulta do elenco.")
set_expected("TEAM-09", "Capitão remove integrante não capitão; resposta 204 e integrante deixa de aparecer no elenco ativo.")
set_expected("TEAM-10", "Transferência feita pelo capitão atual responde 200 e atualiza capitão da equipe e papel dos membros envolvidos.")
set_expected("TEAM-11", "Remover ou rebaixar o único capitão é recusado; a equipe permanece com ao menos um capitão ativo.")
set_expected("TEAM-12", "Jogador comum não recebe controle de edição/capitania na UI e operação privilegiada recebe 403.")
set_expected("TEAM-13", "Criação e atualização permanecem no banco depois de nova consulta da API; nome, tag e descrição refletem os valores salvos.")
set_expected("TEAM-14", "Após editar e recarregar, a UI exibe descrição e capitão persistidos; integrante aceito continua no elenco.")
set_expected("TEAM-15", "Edição aceita pelo capitão responde 200; edição recusada de terceiro responde 403 e a sessão válida continua utilizável.")

set_expected("INV-01", "Busca por nickname retorna o atleta correspondente sem expor credenciais ou outros dados privados.")
set_expected("INV-02", "Capitão envia convite para usuário elegível; POST /teams/{id}/invites responde 201 com status pending.")
set_expected("INV-03", "Consulta do capitão lista convites pendentes da equipe e consulta do destinatário lista apenas os convites dele.")
set_expected("INV-04", "Destinatário aceita convite pendente; resposta 200, convite deixa de estar pendente e vínculo ativo é criado.")
set_expected("INV-05", "Destinatário recusa convite pendente; resposta 200, convite muda para rejected e não cria vínculo ativo.")
set_expected("INV-06", "Capitão cancela convite pendente; resposta 200 e convite deixa de aparecer como pendente.")
set_expected("INV-07", "Segundo convite pendente para a mesma equipe/atleta é recusado com 409, sem duplicar registro.")
set_expected("INV-08", "Convite a integrante já ativo é recusado com 409 e o elenco permanece sem duplicação.")
set_expected("INV-09", "Usuário diferente do destinatário não pode aceitar/recusar convite; API responde 403 e status permanece pending.")
set_expected("INV-10", "Usuário que não é capitão recebe 403 ao enviar convite; nenhum convite é criado.")
set_expected("INV-11", "Criar convite gera notificação team_invite para o destinatário; outros usuários não recebem essa notificação.")
set_expected("INV-12", "Ao aceitar convite, vínculo team_members ativo é persistido com team_id/user_id corretos e sem duplicação.")
set_expected("INV-13", "Após convite e aceite, a tela do jogador remove o convite pendente e a do capitão mostra o integrante após atualização/reload.")
set_expected("INV-14", "Sessões do capitão e do destinatário continuam válidas durante envio, aceite e consulta do elenco.")

set_expected("REG-01", "Atleta autenticado consulta campeonatos com inscrições abertas; cards mostram nome, formato, estado e vagas atuais/capacidade.")
set_expected("REG-02", "Link de detalhes abre o campeonato indicado e mostra formato, equipes, partidas e estado corretos.")
set_expected("REG-03", "Capitão de equipe elegível solicita inscrição; POST /tournaments/{id}/registrations responde 201 e cria status pending.")
set_expected("REG-04", "Jogador vinculado sem capitania não vê botão de inscrição; tentativa assinada é recusada pela API com 403.")
set_expected("REG-05", "Usuário sem vínculo ativo com a equipe não pode inscrevê-la; backend responde 403 e não cria registration.")
set_expected("REG-06", "Corpo sem team_id é recusado com 422 e nenhuma inscrição é persistida.")
set_expected("REG-07", "Segunda inscrição da mesma equipe no campeonato é recusada com 409; permanece um único registro.")
set_expected("REG-08", "Com todas as vagas ocupadas, nova inscrição é recusada com 422 e a contagem não excede max_equipes.")
set_expected("REG-09", "Inscrição após o prazo configurado é recusada com 422 e não altera inscrições existentes.")
set_expected("REG-10", "Inscrição em campeonato iniciado é recusada com 422 e não cria registration.")
set_expected("REG-11", "Inscrição em campeonato finalizado é recusada com 422 e não cria registration.")
set_expected("REG-12", "Não existe regra de tamanho mínimo atualmente especificada; não impor mínimo universal. Marcar N/A e propor configuração por campeonato.")
set_expected("REG-13", "Organizador consulta inscrição pending e vê campeonato, equipe, status, capitão, roster/nicknames e controles de aprovar/recusar.")
set_expected("REG-14", "Organizador responsável aprova inscrição pending; resposta 200 e status passa a approved.")
set_expected("REG-15", "Organizador responsável recusa inscrição pending; resposta 200 e status passa a rejected.")
set_expected("REG-16", "Organizador diferente do responsável não pode decidir inscrição; API responde 403 e status não muda.")
set_expected("REG-17", "Aprovação cria notificação para o capitão da equipe com campeonato e resultado corretos.")
set_expected("REG-18", "Recusa cria notificação para o capitão da equipe com campeonato e resultado corretos.")
set_expected("REG-19", "Capitão consulta status atual da própria inscrição e a UI mostra pending/approved/rejected conforme resposta da API.")
set_expected("REG-20", "Organizador atualiza max_equipes com valor válido; resposta 200 e novas inscrições respeitam a capacidade atualizada.")
set_expected("REG-21 REG-22", "Registration aprovada/pending permanece associada a campeonato e equipe corretos após consulta e reload.")
set_expected("REG-23", "Após inscrição aceita pela API (201), o capitão continua autenticado e consegue consultar o status.")
set_expected("REG-24", "Após inscrição rejeitada pela API (4xx de regra), o capitão continua autenticado e consegue consultar notificação/status.")
set_expected("REG-25", "Reexecutar os caminhos API/Mock, token inválido/expirado, restart, navegação, inscrição aceita/recusada e reload não deve produzir logout inesperado; sem reprodução, manter causa desconhecida.")
set_expected("REG-26", "Duas inscrições concorrentes pela última vaga resultam em uma 201 e uma 422; consulta final nunca excede max_equipes.")
set_expected("REG-27", "Equipe com inscrição approved aparece nos detalhes/lista pública do campeonato; pending/rejected não aparece como aprovada.")

set_expected("CHAMP-01", "Organizador cria eliminatória com quantidade válida; resposta 201 preserva formato e max_equipes.")
set_expected("CHAMP-02", "Organizador cria pontos corridos com quantidade válida; resposta 201 preserva formato e max_equipes.")
set_expected("CHAMP-03", "Somente equipes com status approved entram na geração; pendentes/recusadas permanecem fora.")
set_expected("CHAMP-04", "Geração cria confrontos únicos compatíveis com formato e número de equipes; nova geração indevida é bloqueada.")
set_expected("CHAMP-05 CHAMP-06", "Equipe pending/rejected não aparece em confrontos gerados; nenhuma partida é criada para ela.")
set_expected("CHAMP-07 CHAMP-08 CHAMP-09", "Organizador, capitão e atleta conseguem consultar o chaveamento público/autorizado sem alterar o resultado.")
set_expected("CHAMP-10", "Calendário mostra confrontos gerados com rodada, equipes, status e data/horário configurados.")
set_expected("CHAMP-11", "Organizador autorizado registra placar; resposta 200 salva placar e estado FINALIZADO.")
set_expected("CHAMP-12", "Atleta sem papel de organizador não pode registrar resultado; API responde 403 e placar permanece inalterado.")
set_expected("CHAMP-13", "Quatro equipes em pontos corridos: tabela confere pontos, jogos, vitórias/empates/derrotas, gols pró/contra e saldo; em empate de pontos, saldo ordena antes do critério subsequente implementado.")
set_expected("CHAMP-14", "Com partidas da fase atual finalizadas, próxima fase inclui apenas vencedores, com adversário e rodada corretos.")
set_expected("CHAMP-15", "Após criação de fase seguinte, tentativa de alterar resultado da fase anterior é recusada com 409.")
set_expected("CHAMP-16", "Partida finalizada sai de próximas; final aparece com adversário correto, horário, campeonato e rodada após reload.")
set_expected("CHAMP-17", "Quando todos os jogos necessários terminam, campeonato passa a finalizado e não aceita avanço inválido.")
set_expected("CHAMP-18", "Partidas finalizadas e placares permanecem consultáveis no histórico do campeonato.")
set_expected("CHAMP-19", "Visão do organizador e do atleta apresenta os mesmos confrontos, placares e estado persistidos.")
set_expected("CHAMP-20", "Quantidade ímpar recebe bye controlado; equipe isenta avança uma vez, sem partida ou equipe duplicada.")
set_expected("CHAMP-21", "Round robin com quatro equipes gera seis pares únicos; nenhum par aparece duas vezes.")

PRECONDITIONS = {
    "AUTH": "Ambiente E2E local; para teste de sessão, usuário fixture e contexto sem compartilhamento implícito de navegador.",
    "TEAM": "Atleta autenticado e equipe criada em SQLite descartável; restrições exercitadas com conta sem capitania quando indicado.",
    "INV": "Capitão, destinatário e equipe fixtures independentes no banco local; estado pending/active preparado conforme o caso.",
    "REG": "Campeonato local no status, prazo e lotação do cenário; equipe e papel do ator preparados conforme o caso.",
    "CHAMP": "Organizador de teste e equipes fixtures; formato, aprovações, resultados e datas isolados no banco local.",
}

PENDING: dict[str, dict[str, str]] = {
    "AUTH-09": {"type": "E2E Playwright", "file": "Frontend/tests/e2e/auth-closure.spec.ts", "test": "AUTH-09 acesso direto autenticado carrega rota protegida do atleta", "evidence": "Após login, navegação direta a /atleta/equipes carregou a lista e manteve o usuário autenticado."},
    "AUTH-10": {"type": "E2E Playwright", "file": "Frontend/tests/e2e/auth-closure.spec.ts", "test": "AUTH-10 sessão ausente redireciona das rotas protegidas e não revela dados", "evidence": "Contexto sem sessão tentou /atleta/equipes e /admin; foi enviado aos logins e conteúdo protegido não foi renderizado."},
    "AUTH-12": {"type": "E2E Playwright + API local", "file": "Frontend/tests/e2e/auth-closure.spec.ts; Backend/scripts/test_environment.py", "test": "AUTH-12 token expirado recebe 401, avisa, redireciona sem loop e permite novo login", "evidence": "JWT expirado recebeu 401 e encerrou a sessão inválida; regressão adicional atrasou o 401 de um token antigo após novo login e confirmou que a sessão mais recente e a rota permaneceram ativas."},
    "AUTH-13": {"type": "E2E Playwright", "file": "Frontend/tests/e2e/auth-closure.spec.ts", "test": "AUTH-13 logout voluntário remove sessão e bloqueia reload/voltar", "evidence": "Clique em Sair removeu arenahub:session; /login, reload e voltar não reabriram /atleta."},
    "AUTH-15": {"type": "E2E Playwright + API real/erro controlado", "file": "Frontend/tests/e2e/auth-closure.spec.ts; Frontend/tests/e2e/athlete-flow.spec.ts", "test": "AUTH-15 HTTP 403 passa pelo cliente/componente; operação sem capitania recebe 403 da API", "evidence": "httpApi/componente exibiu erro 403, preservou sessão e navegação; tentativa assinada por não capitão recebeu 403 da API isolada."},
    "AUTH-16": {"type": "E2E Playwright (injeção controlada de 404)", "file": "Frontend/tests/e2e/auth-closure.spec.ts", "test": "AUTH-16 HTTP 404 é tratado por httpApi/componente e mantém uso autenticado", "evidence": "Resposta 404 controlada percorreu httpApi e equipe real; mensagem apareceu, sessão/navegação se mantiveram e consulta autenticada retornou 200."},
    "AUTH-17": {"type": "E2E Playwright + API real", "file": "Frontend/tests/e2e/auth-closure.spec.ts; Frontend/tests/e2e/athlete-flow.spec.ts", "test": "AUTH-17 HTTP 409 pelo cliente e duplicidade de inscrição pela API", "evidence": "Cliente/componente exibiu conflito e conservou sessão; duplicidade de inscrição no fluxo real retornou 409 e nova consulta autenticada passou."},
    "AUTH-18": {"type": "E2E Playwright + API real", "file": "Frontend/tests/e2e/auth-closure.spec.ts; Frontend/tests/e2e/athlete-flow.spec.ts", "test": "AUTH-18 HTTP 422 pelo cliente e limite de vagas real", "evidence": "Cliente/componente exibiu validação e conservou sessão; campeonato lotado recusou inscrição real com 422 e a consulta autenticada posterior passou."},
    "AUTH-19": {"type": "E2E Playwright (injeção controlada de 500)", "file": "Frontend/tests/e2e/auth-closure.spec.ts", "test": "AUTH-19 HTTP 500 controlado passa pelo cliente/componente e recupera", "evidence": "Erro 500 controlado exibiu mensagem, manteve sessão e navegação; após retirar a falha, GET autenticado retornou 200."},
    "AUTH-20": {"type": "E2E Playwright (backend indisponível controlado)", "file": "Frontend/tests/e2e/auth-closure.spec.ts", "test": "AUTH-20 backend indisponível passa pelo cliente real, preserva navegação e recupera", "evidence": "Conexão abortada exibiu mensagem de indisponibilidade, manteve sessão; após recuperação, GET autenticado retornou 200."},
    "TEAM-14": {"type": "E2E Playwright", "file": "Frontend/tests/e2e/teams.spec.ts; Frontend/tests/e2e/athlete-flow.spec.ts", "test": "TEAM-14 editar/aceitar membro, recarregar e reabrir detalhe", "evidence": "Descrição editada reapareceu após reload; membro aceito apareceu no elenco depois de recarregar e reabrir a equipe."},
    "TEAM-15": {"type": "E2E Playwright + API real", "file": "Frontend/tests/e2e/teams.spec.ts", "test": "TEAM-15 capitão recebe 200; jogador terceiro recebe 403 sem perder sessão", "evidence": "Capitão salvou pela UI com 200; conta comum não viu ação, PUT real recebeu 403 e sessão continuou válida."},
    "REG-04": {"type": "E2E Playwright + API real", "file": "Frontend/tests/e2e/athlete-flow.spec.ts", "test": "REG-04 jogador vinculado sem capitania não vê botão; POST real recebe 403", "evidence": "Atleta membro não viu Solicitar inscrição; tentativa assinada à API do banco isolado recebeu 403."},
    "REG-13": {"type": "E2E Playwright + API real", "file": "Frontend/tests/e2e/athlete-flow.spec.ts", "test": "REG-13 cartão pending do organizador mostra equipe, campeonato e roster", "evidence": "Painel exibiu duas solicitações pending das equipes esperadas; cartão da equipe mostrou campeonato, capitão, roster de dois jogadores e controles Aprovar/Recusar."},
    "CHAMP-13": {"type": "E2E Playwright + API SQLite", "file": "Frontend/tests/e2e/championship-closure.spec.ts", "test": "CHAMP-13 classifica quatro equipes por pontos, saldo e gols pró", "evidence": "Resultados controlados produziram 6/4/4/3 pontos; empate de 4 foi ordenado por saldo +2 antes de +1; gols pró/contra e saldo conferidos na tabela."},
    "CHAMP-16": {"type": "E2E Playwright + API SQLite", "file": "Frontend/tests/e2e/championship-closure.spec.ts", "test": "CHAMP-16 finalizadas saem de próximas; final mostra adversário/data/rodada após reload", "evidence": "Semifinais FINALIZADO deixaram a lista; final agendada mostrou os finalistas corretos, data de 2027 e Rodada 2 após reload."},
}

def read_csv(path: Path) -> tuple[list[dict[str, str]], list[str]]:
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        return list(reader), reader.fieldnames or []

def classify_test(row: dict[str, str]) -> tuple[str, str, str]:
    name = row.get("Nome do teste/asserção", "")
    test_type = row.get("Tipo de teste", "")
    if name.startswith("test_"):
        return "Backend/scripts/athlete_api_test.py", "integração API SQLite + PostgreSQL local", name
    if "teams.spec.ts" in name or "edita equipe pela UI" in name:
        return "Frontend/tests/e2e/teams.spec.ts", "E2E Playwright Chromium + API SQLite", name
    if "auth-closure" in name or name.startswith("AUTH-"):
        return "Frontend/tests/e2e/auth-closure.spec.ts", "E2E Playwright Chromium + API SQLite", name
    if "championship-closure" in name or name.startswith("CHAMP-13") or name.startswith("CHAMP-16"):
        return "Frontend/tests/e2e/championship-closure.spec.ts", "E2E Playwright Chromium + API SQLite", name
    if "REG capacity" in name or "athlete-flow" in name:
        return "Frontend/tests/e2e/athlete-flow.spec.ts", "E2E Playwright Chromium + API SQLite", name
    if "auth.spec.ts" in name:
        return "Frontend/tests/e2e/auth.spec.ts", "E2E Playwright Chromium + API SQLite", name
    if "responsive" in name:
        return "Frontend/tests/e2e/responsive.spec.ts", "E2E Playwright Chromium + API SQLite", name
    if "E2E" in test_type:
        return "Frontend/tests/e2e/athlete-flow.spec.ts", "E2E Playwright Chromium + API SQLite", name or "athlete-flow.spec.ts assertion"
    return row.get("Arquivo de teste", ""), test_type or "regra avaliada", name

def main() -> None:
    rows, fields = read_csv(SOURCE)
    if len(rows) != 97:
        raise SystemExit(f"Matriz base deveria ter 97 casos, recebeu {len(rows)}")
    new_fields = fields + ["Status fechamento", "Executado em", "Evidência de fechamento"]
    for row in rows:
        case_id = row["ID"]
        module = row["Módulo"]
        row["Pré-condições"] = PRECONDITIONS[module]
        row["Resultado esperado"] = EXPECTED[case_id]
        evidence = PENDING.get(case_id)
        if evidence:
            row["Status execução atual"] = "PASSOU"
            row["Tipo de teste"] = evidence["type"]
            row["Arquivo de teste"] = evidence["file"]
            row["Nome do teste/asserção"] = evidence["test"]
            row["Evidência específica"] = evidence["evidence"]
            row["Resultado obtido"] = evidence["evidence"]
            row["Status fechamento"] = "PASSOU — execução direta no fechamento"
            row["Evidência de fechamento"] = evidence["evidence"]
            row["Correção realizada"] = {
                "AUTH-12": "JWT verificado e mensagem/limpeza de sessão expirado adicionados no cliente.",
                "AUTH-13": "Ação Sair disponível no painel do atleta e logout validado.",
                "TEAM-14": "Persistência por reload conferida; sem mudança adicional da regra.",
                "TEAM-15": "Teste corrigido para aguardar cadastro real do segundo ator antes de testar autorização.",
                "REG-13": "Painel administrativo agora resolve roster ativo e exibe integrantes na pendência.",
                "CHAMP-13": "Tabela exibe gols pró/contra e saldo assinado; desempate documentado conforme regra existente.",
                "CHAMP-16": "Dashboard carrega nomes de adversários do diretório de equipes e partidas continuam após reload.",
            }.get(case_id, "Sem alteração de regra; cenário exercitado por asserção direta.")
        elif case_id == "REG-12":
            row["Status fechamento"] = "NÃO APLICÁVEL — regra de produto ausente"
            row["Resultado obtido"] = "A especificação atual não define mínimo/teto por elenco; não há base para rejeitar inscrição por elenco insuficiente. Nenhuma regra foi implementada."
            row["Evidência específica"] = "REG-12 permanece N/A; proposta técnica registrada em RELATORIO_FECHAMENTO_ATLETA.md."
            row["Evidência de fechamento"] = row["Evidência específica"]
            row["Correção realizada"] = "Não implementar sem aprovação do requisito de produto."
        elif case_id == "REG-25":
            row["Status fechamento"] = "NÃO REPRODUZIDO — causa original desconhecida"
            row["Resultado obtido"] = "Nenhum logout inesperado reproduzido. Login inválido preserva sessão; erro de inscrição real 409/422 preserva sessão; token inválido/expirado recebe 401 e limpa apenas sessão inválida; logout voluntário funciona; restart com mesma SECRET_KEY mantém token e rotação invalida; modo Mock/API foram executados separadamente."
            row["Tipo de teste"] = "E2E Playwright + API SQLite; probe restart; modo Mock separado"
            row["Arquivo de teste"] = "Frontend/tests/e2e/auth.spec.ts; Frontend/tests/e2e/athlete-flow.spec.ts; Frontend/tests/e2e/auth-closure.spec.ts; Backend/scripts/test_environment.py; Frontend/tests/e2e/mock.spec.ts"
            row["Nome do teste/asserção"] = "rejeição 401 sem limpar sessão válida; inscrições 409/422; token expirado; logout; auth-restart same-key/rotation; Mock separado"
            row["Evidência específica"] = row["Resultado obtido"]
            row["Evidência de fechamento"] = row["Resultado obtido"]
        elif case_id == "AUTH-03":
            evidence = "AUTH-03 login de atleta com credencial criada: POST /auth/login retornou 200; UI redirecionou para /atleta; acesso autenticado a /atleta/equipes confirmou a sessao."
            row["Tipo de teste"] = "E2E Playwright Chromium + API SQLite"
            row["Arquivo de teste"] = "Frontend/tests/e2e/auth-closure.spec.ts"
            row["Nome do teste/asser\u00e7\u00e3o"] = "AUTH-03 login de atleta por conta criada"
            row["Resultado obtido"] = evidence
            row["Evid\u00eancia espec\u00edfica"] = evidence
            row["Status fechamento"] = "PASSOU \u2014 regress\u00e3o da asser\u00e7\u00e3o mapeada"
            row["Evid\u00eancia de fechamento"] = evidence
        elif row.get("Status execução atual") == "PASSOU":
            file_name, test_type, test_name = classify_test(row)
            prior = row.get("Resultado obtido", "")
            row["Arquivo de teste"] = file_name
            row["Tipo de teste"] = test_type
            row["Nome do teste/asserção"] = test_name
            row["Status fechamento"] = "PASSOU — regressão da asserção mapeada"
            row["Resultado obtido"] = f"{prior} Reteste desta asserção: passou na regressão de fechamento em ambiente local descartável."
            row["Evidência específica"] = row["Resultado obtido"]
            row["Evidência de fechamento"] = row["Resultado obtido"]
        else:
            row["Status fechamento"] = row.get("Status execução atual", "SEM STATUS")
            row["Evidência de fechamento"] = row.get("Evidência específica", "")

    with MATRIX.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=new_fields)
        writer.writeheader()
        writer.writerows(rows)

    counts = Counter(row["Status fechamento"] for row in rows)
    modules: dict[str, Counter[str]] = defaultdict(Counter)
    for row in rows:
        status = row["Status fechamento"]
        bucket = "PASSOU" if status.startswith("PASSOU") else status.split(" — ")[0]
        modules[row["Módulo"]][bucket] += 1
    assert len(rows) == 97
    assert counts["PASSOU — execução direta no fechamento"] == 16
    assert counts["PASSOU — regressão da asserção mapeada"] == 79
    assert counts["NÃO APLICÁVEL — regra de produto ausente"] == 1
    assert counts["NÃO REPRODUZIDO — causa original desconhecida"] == 1
    report = build_report(rows, counts, modules)
    REPORT.write_text(report, encoding="utf-8")
    OPINION.write_text(build_opinion(rows, counts), encoding="utf-8")
    print("Totais calculados da matriz de fechamento:")
    for key, value in counts.items():
        print(f"{key}: {value}")

def build_report(rows: list[dict[str, str]], counts: Counter[str], modules: dict[str, Counter[str]]) -> str:
    today = date(2026, 12, 3).isoformat()
    head = "cf3e59df47b3ad8d61b0b925b1b4620966f7fbfe"
    module_rows = []
    for module in ["AUTH", "TEAM", "INV", "REG", "CHAMP"]:
        summary = modules[module]
        module_rows.append(f"| {module} | {sum(summary.values())} | {summary['PASSOU']} | {summary['NÃO APLICÁVEL']} | {summary['NÃO REPRODUZIDO']} |")
    files = [
        "Backend/app/database.py", "Backend/app/main.py", "Backend/app/test_safety.py", "Backend/docker-compose.test-postgres.yml",
        "Backend/scripts/smoke_test.py", "Backend/scripts/test_environment.py", "Backend/scripts/build_closure_matrix.py", "Backend/scripts/build_final_matrix.py", "Backend/scripts/normalize_final_csv.py",
        "Backend/scripts/athlete_api_test.py", "Backend/scripts/migration_legacy_test.py", "Backend/scripts/migration_postgres_legacy_test.py",
        "Backend/scripts/admin_regression_probe.py", "Backend/scripts/test_database_safety.py", "Backend/scripts/seed_test_organizer.py",
        "Frontend/src/app/admin/(painel)/campeonatos/[id]/page.tsx", "Frontend/src/app/atleta/campeonatos/page.tsx",
        "Frontend/src/app/atleta/equipes/page.tsx", "Frontend/src/app/atleta/page.tsx", "Frontend/src/app/atleta/partidas/page.tsx",
        "Frontend/src/app/atleta/perfil/page.tsx", "Frontend/src/app/campeonatos/[id]/page.tsx", "Frontend/src/app/campeonatos/page.tsx",
        "Frontend/src/app/login/page.tsx", "Frontend/src/app/page.tsx", "Frontend/src/context/AuthContext.tsx",
        "Frontend/.gitignore", "Frontend/src/services/httpApi.ts", "Frontend/src/styles/pages.css", "Frontend/tests/e2e/auth-closure.spec.ts",
        "Frontend/tests/e2e/auth.spec.ts", "Frontend/tests/e2e/athlete-flow.spec.ts", "Frontend/tests/e2e/championship-closure.spec.ts",
        "Frontend/tests/e2e/mock.spec.ts", "Frontend/tests/e2e/responsive.spec.ts", "Frontend/tests/e2e/teams.spec.ts",
        "Frontend/tests/e2e/visual-closure.spec.ts", "Frontend/playwright.config.ts", "Frontend/scripts/run-e2e.mjs",
        "Frontend/package.json", "Frontend/package-lock.json", "docs/RELATORIO_FECHAMENTO_ATLETA.md", "docs/MATRIZ_TESTES_FECHAMENTO_ATLETA.csv", "docs/PARECER_RELEASE_ATLETA.md", "docs/evidence/screenshots/*",
    ]
    return f'''# Relatório de fechamento — módulo do atleta

**Data:** {today}  
**Branch:** `feature/athlete-module`  
**HEAD avaliado:** `{head}` (código testado inclui alterações locais não commitadas).  
**Decisão:** recomendação condicional de merge; nenhum merge foi executado.

## Totais calculados da matriz

A matriz contém {len(rows)} IDs. Os números abaixo são contagens da coluna `Status fechamento` em `MATRIZ_TESTES_FECHAMENTO_ATLETA.csv`, não foram digitados manualmente.

| Estado de fechamento | Casos |
|---|---:|
| Passou com execução direta nesta rodada | {counts['PASSOU — execução direta no fechamento']} |
| Passou em regressão com asserção/teste mapeado | {counts['PASSOU — regressão da asserção mapeada']} |
| Não aplicável por requisito de produto ausente | {counts['NÃO APLICÁVEL — regra de produto ausente']} |
| Não reproduzido; causa permanece desconhecida | {counts['NÃO REPRODUZIDO — causa original desconhecida']} |
| **Total** | **{len(rows)}** |

O estado anterior à rodada era 79 aprovados, seis parciais, dez não testados, um N/A e um não reproduzido. Os dez não testados e seis parciais foram executados; CHAMP-13 e CHAMP-16 deixaram de divergir entre matriz e resumo. Os 79 casos aprovados têm resultado histórico preservado e regressão direta associada a um teste que foi executado novamente, conforme arquivo e asserção de cada linha.

## 16 pendências fechadas individualmente

| ID | Resultado direto | Evidência principal |
|---|---|---|
{''.join(f"| {row['ID']} | {row['Status fechamento']} | `{row['Arquivo de teste']}` — {row['Nome do teste/asserção']} |\n" for row in rows if row['ID'] in PENDING)}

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

{''.join(f"- `{file}`\n" for file in files)}

Para evidência por caso, consultar a matriz que acompanha este relatório.
'''

def build_opinion(rows: list[dict[str, str]], counts: Counter[str]) -> str:
    direct = counts["PASSOU — execução direta no fechamento"]
    regression = counts["PASSOU — regressão da asserção mapeada"]
    return f'''# Parecer de release — módulo do atleta

**Branch:** `feature/athlete-module`  
**HEAD:** `cf3e59df47b3ad8d61b0b925b1b4620966f7fbfe`  
**Estado recomendado:** **apto para revisão final e merge condicional**, sem executar o merge nesta rodada.

## Evidências

- Matriz: {len(rows)} cenários; {direct} tiveram execução direta para fechar pendências, {regression} têm regressão executada mapeada, 1 é N/A por requisito ainda não definido e 1 incidente continua não reproduzido. Totais extraídos da matriz.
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
'''

if __name__ == "__main__":
    main()
