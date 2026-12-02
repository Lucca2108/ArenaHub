# 🎮 ArenaHub - Backend API

O **ArenaHub** é uma plataforma desenvolvida para organizar e gerenciar campeonatos amadores de e-sports. Este repositório contém a API REST do backend, desenvolvida em **Python** com **FastAPI** e suporte dinâmico a múltiplos bancos de dados (**SQLite** para desenvolvimento e **NeonDB / PostgreSQL** para produção).

---

## 👥 1. Informações do Grupo e Projeto

* **Projeto:** ArenaHub
* **Instituição:** Universidade Tiradentes (UNIT)
* **Curso:** Sistemas de Informação
* **Disciplina:** Engenharia de Software (Semestre 2026.2)
* **Professor:** Felipe dos Anjos
* **Grupo:** Cauê e amigos

### 👨‍💻 Integrantes do Grupo
* Cauã Silva Souza Muniz
* Daniel Batista Albuquerque
* Danilo Vieira Fontes
* Guilherme dos Santos Guimarães
* Lucca Amaral Menendez
* Vitor Rafael Laurentino

---

## 🚀 2. Tecnologias Utilizadas

* **Linguagem:** Python 3.11 / 3.12
* **Framework Web:** FastAPI
* **Servidor ASGI:** Uvicorn
* **ORM:** SQLAlchemy 2.0
* **Validação de Dados:** Pydantic v2 (com suporte a `email-validator`)
* **Banco de Dados (Desenvolvimento):** SQLite
* **Banco de Dados (Produção):** NeonDB (Serverless PostgreSQL)
* **Gerenciamento de Dependências:** `pip`

### Banco de dados real

O banco de produção é PostgreSQL (recomendado: Neon). Para configurar:

1. Crie um projeto PostgreSQL no Neon e copie a URL de conexão.
2. Em `Backend`, copie `.env.example` para `.env` e preencha `DATABASE_URL` com a URL real.
3. Instale as dependências: `pip install -r requirements.txt`.
4. Execute as migrações: `alembic upgrade head`.
5. Inicie a API: `uvicorn app.main:app --reload`.

O endpoint `GET /health/db` testa a conexão. O frontend deve ser iniciado com `NEXT_PUBLIC_DATA_MODE=api`; sem essa variável ele continua usando dados demo no navegador.

## Área do atleta

O módulo de atleta usa as contas existentes com `role="jogador"`. O cadastro público em `POST /users` sempre cria atletas e ignora qualquer `role` enviado no corpo. Organizadores existentes continuam entrando pelo mesmo endpoint de login; todas as operações administrativas seguem exigindo o papel de organizador no backend.

Para habilitar o módulo localmente, configure `SECRET_KEY` e `DATABASE_URL` em `Backend/.env`, aplique as migrações com `alembic upgrade head` dentro da pasta `Backend` e rode o FastAPI. No `Frontend/.env.local`, use `NEXT_PUBLIC_DATA_MODE=api` e, se necessário, `API_URL=http://localhost:8000`.

As novas tabelas guardam integrantes, convites e notificações. Inscrições existentes em `tournament_teams` são preservadas e classificadas como aprovadas. O campo JSON `teams.jogadores` fica intacto como elenco legado; nomes sem uma conta associável não viram contas fictícias. Apenas o capitão já relacionado por `teams.capitao_id` é migrado para `team_members`.

Rotas principais do atleta: `/login`, `/atleta`, `/atleta/equipes`, `/atleta/campeonatos`, `/atleta/partidas`, `/atleta/notificacoes` e `/atleta/perfil`. A página pública de campeonato continua disponível em `/campeonatos/{id}`. Para conferir o frontend, rode `npm run build` em `Frontend`. As verificações de migração e API exigem Python com as dependências de `Backend/requirements.txt` instalado.

---

## 📌 3. Requisitos Atendidos

| Código | Descrição do Requisito Funcional | Status |
| :--- | :--- | :---: |
| **RF01** | O sistema deve permitir o cadastro e login de usuários | ⚙️ Implementado |
| **RF02** | O sistema deve permitir o cadastro de equipes e campeonatos | ⚙️ Implementado |
| **RF03** | O sistema deve gerar partidas, tabelas ou chaveamentos do torneio | 🛠️ Em progresso |
| **RF04** | O sistema deve registrar resultados e atualizar a classificação automaticamente | 🛠️ Em progresso |

---

## 📂 4. Estrutura do Projeto

```text
Backend/
├── app/
│   ├── __init__.py
│   ├── database.py    # Conexão com SQLite / NeonDB
│   ├── models.py      # Modelos SQLAlchemy (Banco de dados)
│   ├── schemas.py     # Schemas Pydantic (Validação das APIs)
│   └── main.py        # Rotas da aplicação (FastAPI)
├── .env.example       # Modelo das variáveis de ambiente
├── .gitignore         # Arquivos ignorados pelo Git
├── README.md          # Documentação do backend
└── requirements.txt   # Lista de dependências do projeto
