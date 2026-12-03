# Roteiro manual seguro — ArenaHub atleta/capitão

Use somente dados de teste. O roteiro abaixo inicia uma API local sobre SQLite dentro de uma pasta temporária e bloqueia destinos PostgreSQL remotos. Não carregue um dump de produção nem coloque credenciais reais.

## 1. Criar banco local descartável e iniciar API

No PowerShell, entre na pasta `Backend` e rode:

```powershell
$testRoot = Join-Path $env:TEMP 'arenahub-manual-test'
New-Item -ItemType Directory -Force -Path $testRoot | Out-Null
$env:ENVIRONMENT = 'test'
$env:ARENAHUB_TEST_MODE = '1'
$env:ARENAHUB_TEST_ROOT = $testRoot
$env:TEST_DATABASE_URL = 'sqlite:///' + ((Join-Path $testRoot 'manual.sqlite3').Replace('\', '/'))
$env:DATABASE_URL = $env:TEST_DATABASE_URL
$env:SECRET_KEY = [guid]::NewGuid().ToString('N') + [guid]::NewGuid().ToString('N')
python -m alembic upgrade head
python scripts/seed_test_organizer.py
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Mantenha essa janela aberta. Se o comando de validação recusar a URL, pare; não remova as guardas nem troque o banco pelo valor do `.env`.

O organizador de teste criado pelo seed é `organizer@e2e.example.com`, senha `ArenaHub-E2E-Only-2026`. É uma credencial sintética para o banco temporário; não a use em outro ambiente.

## 2. Iniciar frontend em outro PowerShell

Entre na pasta `Frontend` e rode:

```powershell
$env:NEXT_PUBLIC_DATA_MODE = 'api'
$env:API_URL = 'http://127.0.0.1:8000'
npm run dev -- --hostname 127.0.0.1
```

Abra `http://127.0.0.1:3000/login`. Cadastre dois atletas em navegadores/perfis independentes. Faça login com o primeiro atleta, crie equipe e envie convite ao segundo; aceite pelo segundo perfil e confira os integrantes na tela de equipes.

## 3. Testar inscrição e sessão

1. Entre como o organizador sintético e crie torneio de pontos corridos com duas vagas e inscrições abertas.
2. Volte ao navegador do capitão; abra campeonatos, escolha a equipe e solicite inscrição.
3. Confirme o estado pendente; atualize a página e navegue para outra tela do atleta. A sessão deve continuar ativa.
4. Com o organizador, aprove as duas equipes e gere partidas.
5. Repita o fluxo com um segundo campeonato no formato eliminatória.
6. Tente inscrever uma equipe adicional quando as vagas acabarem. A aplicação deve apresentar a rejeição sem mandar o capitão para `/login`.
7. Registre placar pelo organizador e consulte partida/resultado como atleta. Em pontos corridos, confira a classificação pública.
8. Abra notificações, atualize a página e confira que sessão e dados continuam disponíveis.

## 4. Executar a suíte automatizada isolada

Para teste repetível que cria e remove seu próprio diretório SQLite, não precisa deixar os servidores manuais ligados:

```powershell
# em Backend
python scripts/test_environment.py smoke

# em Frontend
npm run test:e2e
```

O E2E dirige Chromium, inicia backend e frontend em portas locais, cria organizer de fixture, e salva relatório, trace e screenshots somente quando necessário. Os artefatos passam pelo sanitizador antes de permanecer em `Frontend/test-results`.

## 5. Encerrar

Pare API e frontend com `Ctrl+C`. O fluxo automatizado remove sua pasta temporária ao terminar. No teste manual, mantenha `manual.sqlite3` e outros arquivos sob `$testRoot`; exclua apenas essa pasta de teste criada no passo 1 quando tiver certeza de que não precisa mais dos dados. Não execute limpeza recursiva em outra pasta.
