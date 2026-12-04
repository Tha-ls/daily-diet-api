# 🥗 Daily Diet API

API REST para gerenciamento de refeições e acompanhamento da dieta diária. Projeto de estudos desenvolvido para o desafio prático de Flask da Rocketseat.

## Funcionalidades

- Cadastro, login e logout de usuários.
- Registro de refeições com nome, descrição, data/hora e indicador de dieta.
- Consulta de todas as refeições do usuário autenticado ou de uma única refeição.
- Edição de todos os campos e exclusão de refeições.
- Persistência em SQLite, validação de dados e isolamento entre usuários.
- Testes automatizados de autenticação, CRUD, validação, isolamento e persistência.

## Tecnologias

Python 3.10+, Flask, Flask-SQLAlchemy, SQLite, Flask-Login, Werkzeug (hash scrypt), unittest e Git.

## Como executar (Windows / PowerShell)

Na pasta do projeto:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

Acesse <http://127.0.0.1:5000/> para verificar se a API está online. O banco é criado automaticamente em `instance/daily_diet.db` e não é versionado. Caso o comando `python` não exista, tente `py` no primeiro comando.

## Rotas

| Método | Rota | Finalidade | Login |
| --- | --- | --- | --- |
| GET | `/` | Verificar API | Não |
| POST | `/auth/register` | Criar conta | Não |
| POST | `/auth/login` | Iniciar sessão | Não |
| POST | `/auth/logout` | Encerrar sessão | Sim |
| GET | `/auth/me` | Consultar conta atual | Sim |
| POST | `/meals` | Criar refeição | Sim |
| GET | `/meals` | Listar refeições próprias | Sim |
| GET | `/meals/:id` | Consultar refeição | Sim |
| PUT | `/meals/:id` | Editar todos os campos | Sim |
| DELETE | `/meals/:id` | Excluir refeição | Sim |

## Exemplos de uso

Envie `Content-Type: application/json` nas requisições com corpo. Cadastre uma conta em `POST /auth/register`:

```json
{
  "name": "Usuário Teste",
  "email": "teste@example.com",
  "password": "senha-teste-123"
}
```

Em `POST /auth/login`, envie `email` e `password`. A autenticação utiliza cookie de sessão: mantenha o cookie nas próximas requisições (no Insomnia/Postman, use o gerenciador de cookies).

Em `POST /meals` ou `PUT /meals/:id`, envie os quatro campos:

```json
{
  "name": "Almoço",
  "description": "Arroz, feijão, frango e salada",
  "date_time": "2026-12-04T12:30:00",
  "is_on_diet": true
}
```

A data/hora utiliza ISO 8601, com ou sem fuso horário, preservando o horário informado. `is_on_diet` deve ser booleano (`true` ou `false`). O identificador e o usuário são definidos pela API. O PUT exige todos os quatro campos. Apenas o proprietário pode acessar, editar ou excluir sua refeição.

### Teste rápido pelo PowerShell

Com o servidor aberto em um terminal, execute em outro (use um e-mail novo se já cadastrou uma conta):

```powershell
$base = 'http://127.0.0.1:5000'
$account = @{ name = 'Teste'; email = 'teste@example.com'; password = 'senha-teste-123' } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "$base/auth/register" -ContentType 'application/json' -Body $account
$login = @{ email = 'teste@example.com'; password = 'senha-teste-123' } | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "$base/auth/login" -ContentType 'application/json' -Body $login -SessionVariable diet
$body = @{ name = 'Almoco'; description = 'Arroz e salada'; date_time = '2026-12-04T12:30:00'; is_on_diet = $true } | ConvertTo-Json
$meal = Invoke-RestMethod -Method Post -Uri "$base/meals" -ContentType 'application/json' -Body $body -WebSession $diet
$meal
Invoke-RestMethod -Uri "$base/meals" -WebSession $diet
Invoke-RestMethod -Uri "$base/meals/$($meal.id)" -WebSession $diet
$edit = @{ name = 'Jantar'; description = 'Pizza'; date_time = '2026-12-04T20:00:00'; is_on_diet = $false } | ConvertTo-Json
Invoke-RestMethod -Method Put -Uri "$base/meals/$($meal.id)" -ContentType 'application/json' -Body $edit -WebSession $diet
Invoke-RestMethod -Method Delete -Uri "$base/meals/$($meal.id)" -WebSession $diet
Invoke-RestMethod -Method Post -Uri "$base/auth/logout" -WebSession $diet
```

### Códigos de resposta

- `200`: consulta ou atualização bem-sucedida.
- `201`: registro criado.
- `204`: exclusão bem-sucedida, sem corpo.
- `400`: dados inválidos.
- `401`: autenticação necessária ou credenciais inválidas.
- `404`: recurso inexistente ou não pertencente ao usuário.
- `409`: e-mail já cadastrado.

## Testes automatizados

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Os testes utilizam bancos isolados em memória e um arquivo temporário para verificar persistência. Não alteram as refeições do banco de desenvolvimento.

## Estrutura

```text
daily-diet-api/
├── app.py
├── daily_diet/
│   ├── __init__.py
│   ├── auth.py
│   ├── extensions.py
│   ├── meals.py
│   └── models.py
├── tests/
│   └── test_api.py
├── requirements.txt
├── .gitignore
└── README.md
```

## Observações

A aplicação é destinada a estudos e execução local. A chave de sessão é gerada aleatoriamente a cada inicialização se a variável de ambiente `SECRET_KEY` não estiver definida; nesse caso, é preciso entrar novamente após reiniciar o servidor. Os dados continuam salvos. Para publicação em produção, configure uma chave persistente e secreta, HTTPS, cookies seguros, proteção CSRF e limitação de tentativas de login. O servidor de desenvolvimento do Flask não deve ser usado em produção.
