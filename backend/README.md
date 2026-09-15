# Remy Backend Engine

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111+-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Aiogram](https://img.shields.io/badge/Aiogram-3.x-2CA5E0?style=flat&logo=telegram&logoColor=white)](https://docs.aiogram.dev)
[![asyncpg](https://img.shields.io/badge/PostgreSQL-asyncpg-4169E1?style=flat&logo=postgresql&logoColor=white)](https://github.com/MagicStack/asyncpg)

The core asynchronous backend engine powering **Remy** — handling real-time voice ingestion, local intent classification, agentic tool execution, long-term memory extraction, and PostgreSQL persistence.

---

## ⚡ Architecture Overview

```
app/
├── main.py              # FastAPI application + Aiogram dispatcher entrypoint
├── core/
│   ├── config.py        # Pydantic Settings (environment validation)
│   ├── database.py      # High-performance asyncpg connection pool
│   ├── scheduler.py     # In-process APScheduler background engine
│   └── characters.py    # Cultural persona prompt templates & voice mappings
├── db/migrations/       # Production PostgreSQL migrations
│   ├── 001_initial.sql      # Core schema (users, characters, notes, reminders)
│   └── 002_stage2_core.sql  # Stage 2 schema (messages, neuron_balance, user_memory)
├── bot/
│   ├── handlers/        # Telegram Bot routers (/start, voice audio, text chat)
│   ├── middlewares/     # UserMiddleware (auto-registration & session context)
│   └── keyboards/       # Inline Telegram keyboard builders
├── services/
│   ├── ai_service.py              # Central cognitive orchestration pipeline
│   ├── complexity_classifier.py   # Sub-millisecond zero-cost local router
│   ├── neuron_service.py          # Token economy & balance ledger
│   ├── memory_extractor.py        # Asynchronous Cortex long-term memory extraction
│   ├── ai/                        # Low-level AI adapters (Whisper STT, LLM, TTS)
│   └── tools/                     # Agentic tools (alarms, calendar, notes, reminders, weather)
├── providers/           # Extensible external service integrations (BaseProvider)
└── api/v1/             # RESTful API endpoints for Mini App / PWA
```

---

## 🚀 Setup & Execution

### 1. Install Dependencies

```bash
python -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
# Edit .env and provide TELEGRAM_BOT_TOKEN, OPENAI_API_KEY, and DATABASE_URL
```

### 3. Apply Migrations

```bash
# Direct psql execution:
psql $DATABASE_URL < app/db/migrations/001_initial.sql
psql $DATABASE_URL < app/db/migrations/002_stage2_core.sql

# Or using the included asyncpg migration runner:
python run_migration_002.py
```

### 4. Run Server

```bash
# Development mode (Telegram Long Polling + Hot Reload):
APP_ENV=development uvicorn app.main:app --reload --port 8000

# Production mode (Telegram Webhook):
APP_ENV=production uvicorn app.main:app --host 0.0.0.0 --port 8000
```

---

## 🔌 API Endpoints Summary

| Method | Path | Auth | Purpose |
|---|---|---|---|
| `GET` | `/health` | — | System health & database connectivity check |
| `GET` | `/api/v1/users/me` | Bearer `initData` | Current user profile, plan, and Neuron balance |
| `PATCH` | `/api/v1/users/me` | Bearer `initData` | Update persona selection, custom name, or BYOK key |
| `GET` | `/api/v1/users/characters` | Bearer `initData` | List available personas with voice & prompt metadata |
| `GET` | `/api/v1/notes` | Bearer `initData` | Retrieve user notes |
| `POST` | `/api/v1/notes` | Bearer `initData` | Create a note |
| `DELETE` | `/api/v1/notes/{id}` | Bearer `initData` | Delete a note |
| `GET` | `/api/v1/reminders` | Bearer `initData` | Retrieve active scheduled reminders |
| `POST` | `/api/v1/reminders` | Bearer `initData` | Schedule a new reminder |
| `DELETE` | `/api/v1/reminders/{id}`| Bearer `initData` | Cancel an active reminder |
| `GET` | `/api/v1/integrations` | Bearer `initData` | List provider integration statuses |
| `PUT` | `/api/v1/integrations/{id}` | Bearer `initData` | Update provider configuration |

### Authentication Modes

1. **Production**: Telegram WebApp cryptographic `initData` string sent as `Authorization: Bearer <initData>` (validated with HMAC-SHA256 against `TELEGRAM_BOT_TOKEN`).
2. **Local Development**: Bypass enabled when `APP_ENV=development`:
   ```
   Authorization: Bearer dev:<your_telegram_id>
   ```

---

## 🐳 Docker Container

```bash
# Build image
docker build -t remy-backend .

# Run container
docker run -d -p 8000:8000 --env-file .env --name remy-backend remy-backend
```
