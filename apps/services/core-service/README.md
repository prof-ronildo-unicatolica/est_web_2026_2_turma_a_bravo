# Core Service - Backend (FastAPI + PostgreSQL + MongoDB + RabbitMQ)

API principal do Sistema de Reservas de Rede Hoteleira. Cadastro de cidades, hotéis, quartos,
comodidades, serviços adicionais e tarifas de temporada; reserva assíncrona (Transactional
Outbox + RabbitMQ), cancelamento com multa, avaliações e trilha de auditoria.

Processos do projeto: `core-service` (API), `outbox-worker`, `reservation-worker` e
`audit-worker`, todos em `docker-compose.yml`.

## Tecnologias e Dependências

* **Framework Web**: [FastAPI](https://fastapi.tiangolo.com/) (assíncrono e de alto desempenho).
* **Banco de Dados Relacional**: PostgreSQL (gerenciado via SQLAlchemy ORM).
* **Versionamento de Banco**: Alembic (gerencia migrações e seeds).
* **Banco de Dados NoSQL**: MongoDB (acessado assincronamente através da biblioteca Motor).
* **Validação de Dados**: Pydantic e Pydantic Settings (carrega variáveis do `.env`).
* **Segurança/Criptografia**: passlib com bcrypt (para criptografar senhas).

---

## Como Executar o Backend Localmente

### 1. Pré-requisitos
Certifique-se de que os containers do banco de dados estejam rodando na raiz do projeto:
```bash
# Na raiz do monorepo:
# Configure primeiro o .env da raiz conforme o README principal.
docker compose up -d postgres mongodb rabbitmq
```

### 2. Configurar o Arquivo de Variáveis (.env)
Duplique o arquivo de modelo `.env.exemplo` com o nome `.env`:
* **Linux/macOS**: `cp .env.exemplo .env`
* **Windows (PowerShell)**: `Copy-Item .env.exemplo .env`

---


Preencha as variáveis obrigatórias no `.env` do Core Service:
POSTGRES_PASSWORD, MONGODB_URL, RABBITMQ_URL e SECRET_KEY.
Para execução local, utilize localhost nas conexões e as credenciais configuradas nos respectivos serviços.
Nunca versione o arquivo `.env` real.
### 3. Instalação e Execução

#### Opção A: Com Virtualenv Padrão (`venv`)
1. **Criar e Ativar Ambiente Virtual**:
   * No Linux/macOS:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```
   * No Windows (PowerShell):
     ```powershell
     python -m venv .venv
     .venv\Scripts\Activate.ps1
     ```
2. **Instalar Dependências**:
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```
3. **Rodar Migrações e Seeds (Alembic)**:
   ```bash
   alembic upgrade head
   ```
4. **Executar o Servidor**:
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```

---

#### Opção B: Com Poetry
1. **Instalar e Ativar Ambiente**:
   ```bash
   poetry config virtualenvs.in-project true
   poetry install
   poetry shell
   ```
2. **Rodar Migrações e Seeds (Alembic)**:
   ```bash
   poetry run alembic upgrade head
   ```
3. **Executar o Servidor**:
   ```bash
   poetry run uvicorn app.main:app --reload --port 8000
   ```

---

## Rotas Disponíveis (Endpoints)

Documentação interativa: **`http://localhost:8000/docs`**. Prefixo das rotas: `/api/v1`.
Coleção Postman em [`../../../docs/postman`](../../../docs/postman/README.md).

| Área | Rotas | Acesso |
| :--- | :--- | :--- |
| Saúde | `GET /health` | Público (503 se Postgres ou Mongo cair) |
| Autenticação | `POST /auth/login`, `GET /auth/me`, `POST /auth/register` | Login público; `register` só admin |
| Cidades e hotéis | `/cidades`, `/hoteis` (CRUD) | Leitura pública; escrita admin |
| Quartos | `/quartos` (CRUD) | Leitura pública; escrita admin |
| Comodidades | `/comodidades` (CRUD), `/hoteis/{id}/comodidades` | Leitura pública; escrita admin |
| Serviços adicionais | `/servicos-adicionais` (CRUD) | Leitura pública; escrita admin |
| Tarifas de temporada | `/tarifas-temporada` (CRUD) | Leitura pública; escrita admin |
| Reservas | `POST /reservas` (202), `GET /reservas`, `GET /reservas/{id}`, `GET /reservas/{id}/multa`, `POST /reservas/{id}/cancelar` | Usuário autenticado |
| Avaliações | `POST /avaliacoes`, `GET /avaliacoes/minhas` | Usuário autenticado |
| Auditoria | `GET /auditoria` | Somente admin |

Erros seguem o formato `{"detail": "mensagem", "codigo": "codigo_do_erro", "detalhes": {}}`.

Detalhes em [`docs/sprint10-cruds-admin.md`](docs/sprint10-cruds-admin.md) e
[`docs/auditoria-api.md`](docs/auditoria-api.md).

## Testes

    pytest -q --cov=app --cov-report=term-missing

## Estrutura de Diretórios Interna

```text
├── alembic/                  # Configurações e scripts de migração do banco relacional
│   └── versions/             # Histórico de alterações e dados seeds estruturados
├── app/
│   ├── api/
│   │   └── v1/               # Controladores e Rotas da API (health e sobre)
│   ├── core/
│   │   ├── config.py         # Variáveis e configurações obtidas do .env
│   │   ├── database.py       # Gerenciamento de conexões com Postgres e MongoDB
│   │   └── seed_mongo.py     # Script de inicialização automática de usuários no MongoDB
│   ├── models/               # Modelos ORM SQLAlchemy (relacionamento 1:1, 1:N, N:M)
│   ├── schemas/              # Schemas Pydantic (validação de dados e Swagger)
│   ├── repositories/         # Camada de abstracao de dados (queries SQL)
│   ├── services/             # Logica de negocio intermediaria
│   └── main.py               # Inicializador do app FastAPI e eventos de startup
├── .env.exemplo               # Template visível de variáveis de ambiente para os alunos
├── pyproject.toml            # Arquivo de dependências do Poetry
└── requirements.txt          # Dependências legíveis para instalação via pip tradicional
```
