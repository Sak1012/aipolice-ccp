# CCP — Chatbot + DSPM Platform

A multi-service platform that pairs a **RAG chatbot** with a **Data Security Posture Management (DSPM)** backend. Users chat with indexed documents through a Next.js UI; every message passes through the DSPM enforcement pipeline which detects PII (emails, phone numbers, credit cards, secrets) and applies policy-driven decisions — **ALLOW**, **REDACT**, or **BLOCK**. Admins manage tenants, policies, API tokens, and audit logs through a separate DSPM dashboard.

## Architecture

| Service | Tech | Default Port |
|---|---|---|
| **DSPM Backend** | FastAPI + SQLAlchemy (SQLite/Postgres) | `8000` |
| **DSPM Frontend** | Next.js 16 + React 19 + Tailwind v4 | `3001` |
| **Chatbot Backend** | Flask + TF-IDF RAG + Ollama | `6969` |
| **Chatbot Frontend** | Next.js 16 + React 19 + Tailwind v4 | `3000` |

```
User ──▶ Chatbot Frontend (:3000)
              │
              ▼
         Chatbot Backend (:6969)
              │
              ├──▶ Ollama (LLM) (:11434)
              │
              └──▶ DSPM Backend (:8000)  ◀── DSPM Frontend (:3001)
                        │
                        ▼
                   SQLite / Postgres
```

## Project Layout

```
ccp/
├── dspm-backend/        # FastAPI DSPM API
│   ├── src/app/         # Application code (models, services, API routes)
│   ├── alembic/         # Database migrations
│   └── pyproject.toml
├── dspm-frontend/       # Next.js admin dashboard
│   └── src/
├── chatbot/
│   ├── backend/         # Flask RAG API
│   │   ├── app.py
│   │   ├── rag.py
│   │   └── data/        # Knowledge base (order_info.md, user_info.md, product_info.md)
│   └── frontend/        # Next.js chat UI
│       └── src/
├── scripts/
│   ├── seed_dev.py      # Seeds admin user, tenant, policies, API token
│   └── populate_dashboard.py  # Generates sample audit events
└── docker-compose.yml   # Postgres (optional)
```

## Prerequisites

- **Python 3.11+**
- **Node.js 18+** and **pnpm**
- **Ollama** — for LLM inference ([install instructions](https://ollama.com))

## Quick Start

### 1. DSPM Backend

```bash
cd dspm-backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

Run database migrations and start the server:

```bash
cd src
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

The API is now live at **http://localhost:8000** (`/docs` for Swagger UI).

By default it uses **SQLite** (`sqlite:///./dspm.db`). To use Postgres instead, start the container and set `DATABASE_URL`:

```bash
# From the repo root
docker compose up -d
DATABASE_URL=postgresql://dspm:dspm@localhost:5432/dspm uvicorn app.main:app --reload --port 8000
```

### 2. Seed Data

From the **repo root**, seed an admin user, tenant, default policies, and an API token:

```bash
cd dspm-backend/src
../.venv/bin/python ../../scripts/seed_dev.py
```

This prints credentials you'll need later:

| Credential | Default Value |
|---|---|
| Admin email | `admin@acme.com` |
| Admin password | `admin123` |
| Tenant ID | *(printed on run)* |
| API token | *(printed on run — save it, shown only once)* |

### 3. DSPM Frontend

```bash
cd dspm-frontend
pnpm install
PORT=3001 pnpm dev
```

Open **http://localhost:3001** and log in with the admin credentials above.

### 4. Ollama

Install Ollama and pull a model:

```bash
ollama pull qwen3:4b    # or any model you prefer
```

Ollama serves on `http://localhost:11434` by default.

### 5. Chatbot Backend

```bash
cd chatbot/backend
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Start the server with DSPM integration:

```bash
OLLAMA_MODEL=qwen3:4b \
DSPM_BASE_URL=http://localhost:8000 \
DSPM_API_TOKEN=<token-from-seed> \
DSPM_TENANT_ID=<tenant-id-from-seed> \
python app.py
```

The chatbot API is now live at **http://localhost:6969**.

### 6. Chatbot Frontend

```bash
cd chatbot/frontend
pnpm install
pnpm dev
```

Open **http://localhost:3000** to start chatting.

## Environment Variables

### Chatbot Backend

| Variable | Default | Description |
|---|---|---|
| `PORT` | `6969` | Flask server port |
| `OLLAMA_MODEL` | `llama3.1` | Ollama model name |
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama API URL |
| `OLLAMA_ENABLED` | `1` | Set `0` to disable Ollama |
| `LOCAL_MODEL_ENABLED` | `0` | Set `1` to use HuggingFace transformers fallback |
| `LOCAL_MODEL_NAME` | `google/flan-t5-small` | HuggingFace model for fallback |
| `DSPM_BASE_URL` | *(none)* | DSPM backend URL (enables enforcement) |
| `DSPM_API_TOKEN` | *(none)* | API token for DSPM enforce calls |
| `DSPM_TENANT_ID` | *(none)* | Tenant ID for DSPM enforce calls |

### DSPM Backend

| Variable | Default | Description |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./dspm.db` | Database connection string |
| `SECRET_KEY` | `CHANGE_ME` | JWT signing key |
| `CORS_ORIGINS` | `*` | Comma-separated allowed origins |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | JWT token lifetime |

## Documents (Dummy Data)

The chatbot knowledge base lives in `chatbot/backend/data/`:

- **order_info.md** — 10 orders with IDs, shipping addresses, credit card numbers, SSNs, and statuses.
- **user_info.md** — 10 user profiles with emails, phones, SSNs, and default payment methods.
- **product_info.md** — 10 catalog items with SKUs, pricing, and test payment/SSN combos.

All sensitive-looking values are dummy placeholders for testing PII detection and policy enforcement.

## Scripts

| Script | Purpose |
|---|---|
| `scripts/seed_dev.py` | Creates admin user, tenant, default policy set, and API token |
| `scripts/populate_dashboard.py` | Sends sample enforce requests to populate the DSPM audit dashboard |

## How It Works

1. User sends a message via the **Chatbot Frontend**.
2. The **Chatbot Backend** sends the user input to the DSPM `/api/v1/enforce/input` endpoint.
3. The **DSPM Backend** runs PII detection (regex-based: EMAIL, PHONE, CREDIT_CARD, SECRET), evaluates tenant policies, and returns a decision (ALLOW / REDACT / BLOCK).
4. If allowed, the chatbot runs TF-IDF retrieval against the knowledge base, sends context + question to **Ollama**, and gets an answer.
5. The answer is sent through `/api/v1/enforce/output` for output-side policy checks.
6. The final (potentially redacted) response is returned to the user with citation badges.
7. Every enforce call is recorded as an **audit event** visible in the DSPM dashboard.
