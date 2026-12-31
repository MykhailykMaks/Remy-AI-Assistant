# Remy backend

FastAPI serves the Mini App and aiogram handles Telegram messages. Both send chat requests to the same service. See [how a note is saved](../ARCHITECTURE.md) and the [product overview](../README.md).

## Project layout

```
app/
├── main.py              # FastAPI application + Aiogram dispatcher entrypoint
├── core/
│   ├── config.py        # Pydantic Settings (environment validation)
│   ├── database.py      # asyncpg connection pool
│   ├── scheduler.py     # In-process APScheduler background engine
│   └── characters.py    # Cultural persona prompt templates & voice mappings
├── db/migrations/       # PostgreSQL migrations
│   ├── 001_initial.sql      # Core schema (users, characters, notes, reminders)
│   ├── 002_stage2_core.sql  # Stage 2 schema (messages, neuron_balance, user_memory)
│   └── 003_openai_usage.sql # Daily provider usage and reservations
├── bot/
│   ├── handlers/        # Telegram Bot routers (/start, voice audio, text chat)
│   ├── middlewares/     # UserMiddleware (auto-registration & session context)
│   └── keyboards/       # Inline Telegram keyboard builders
├── services/
│   ├── ai_service.py              # Note commands, model calls and replies
│   ├── complexity_classifier.py   # Local request classifier
│   ├── neuron_service.py          # User credit balance and spending
│   ├── memory_extractor.py        # Background memory extraction
│   ├── ai/                        # Low-level AI adapters (Whisper STT, LLM, TTS)
│   └── tools/                     # Tools (alarms, calendar, notes, reminders, weather)
├── providers/           # Extensible external service integrations (BaseProvider)
└── api/v1/             # RESTful API endpoints for Mini App / PWA
```

---

## Setup

Run these commands from `backend/` with Python 3.11+ and a shell such as Bash. Use a dedicated Telegram test bot.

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

Export `DATABASE_URL` in the shell that runs `psql`. The command line client does not load the application’s `.env` file. Use a dedicated test database.

```bash
# Direct psql execution:
psql -v ON_ERROR_STOP=1 "$DATABASE_URL" -f app/db/migrations/001_initial.sql
psql -v ON_ERROR_STOP=1 "$DATABASE_URL" -f app/db/migrations/002_stage2_core.sql

# Required for the OpenAI system key, including upgrades from 002
psql -v ON_ERROR_STOP=1 "$DATABASE_URL" -f app/db/migrations/003_openai_usage.sql
```

The older Python runner applies migration 002 only. Run 003 as the backend table owner. It enables row-level security with no public access policy. All workers for one OpenAI organization must use the same database and budgets.

The backend verifies Supabase hostnames with the [public Supabase CA](https://supabase-downloads.s3-ap-southeast-1.amazonaws.com/prod/ssl/prod-ca-2021.crt) bundled in `app/core/supabase-root.cer`. Refresh the public certificate if [Supabase rotates it](https://supabase.com/docs/guides/platform/ssl-enforcement). Other PostgreSQL hosts retain their DSN settings.

### 4. Run Server

Webhook deployments use the fixed path /webhook/telegram. Set a separate random WEBHOOK_SECRET using letters, digits, underscores or hyphens. For example, generate it locally with Python's secrets.token_urlsafe(32). The backend verifies the Telegram secret header before processing updates. Route the new path to FastAPI and restart to register it with Telegram. Polling does not need a webhook secret.

Choose one mode. Only use development mode on a private machine. Configure `WEBHOOK_URL`, `WEBHOOK_SECRET`, `MINI_APP_URL` and `CORS_ORIGINS` before using a public webhook.

```bash
# Development mode (Telegram Long Polling + Hot Reload):
APP_ENV=development uvicorn app.main:app --reload --port 8000

# Production mode (Telegram Webhook):
APP_ENV=production uvicorn app.main:app --host 0.0.0.0 --port 8000
```

---

## OpenAI usage

Remy calls [Chat Completions](https://developers.openai.com/api/reference/resources/chat/subresources/completions/methods/create/) directly with `httpx`. The Python OpenAI SDK is not on the request path. Edit [openai_config.py](app/core/openai_config.py) to change model IDs, eligible groups, output caps, timeouts, reasoning and sampling. Confirm eligibility and update plan labels when changing models. The local classifier still prioritizes complex requests over tools and treats messages of at least 200 characters as complex. Nano is available in the junior group but classification stays local.

Set the following variables in the backend environment. Keep the existing `OPENAI_API_KEY` private.

| Variable | Default | Effect |
|---|---:|---|
| `OPENAI_SENIOR_DAILY_TOKENS` | 250000 | Maximum daily senior allocation, can be lowered to zero |
| `OPENAI_JUNIOR_DAILY_TOKENS` | 2500000 | Shared Mini and Nano allocation, can be lowered to zero |
| `OPENAI_RESERVE_PERCENT` | 5 | Withhold 1–100% from each allocation |
| `OPENAI_PAID_AUDIO` | true | Set to false to stop system-key Whisper and TTS |
| `OPENAI_TTS_ENABLED` | false | Set to true and restart the backend to enable voice replies on eligible plans |

Each chat turn, function follow-up, reflection and memory request reserves the serialized UTF-8 size plus framing allowance and `max_completion_tokens`. This deliberately conservative estimate can cause early fallback or refusal for long histories. Each response replaces its reservation with `usage.total_tokens` on the original UTC day. A definite rejection such as HTTP 429 releases the hold. Timeouts, lost responses, missing usage and ambiguous server errors leave the hold in place for that day. Remy never automatically retries a generation. A missing table or failed budget check blocks system-key traffic. Failed reflection preserves the first answer.

Inspect recent usage with this query. A missing row means zero local usage for that day and group.

```sql
SELECT day_utc, tier, used_tokens, reserved_tokens,
       used_tokens + reserved_tokens AS committed
FROM openai_daily_usage
ORDER BY day_utc DESC, tier
LIMIT 14;
```

**Before rollout**, verify [data sharing](https://platform.openai.com/settings/organization/data-controls/sharing) for the project, positive balance and [organization usage](https://platform.openai.com/usage). The local ledger starts empty. Start at 00:00 UTC or lower allocations to cover earlier traffic and other clients. OpenAI can bill the entire request that crosses a group limit. These controls cannot guarantee a zero invoice. [Offer conditions](https://help.openai.com/en/articles/10306912-sharing-feedback-evaluation-and-fine-tuning-data-and-api-inputs-and-outputs-with-openai) also exclude tool fees. Remy executes its own functions locally. Avoid sending confidential prompts, history, tool results or memory to a sharing-enabled project.

Audio has separate charges and no dollar cap here. System-key audio stops if both text budgets are exhausted. Transcription can still cost money if the resulting text cannot be served. A distinct personal BYOK key uses its own billing and does not consume Remy's allowance.

### Tests

From `backend/`, run `python -m unittest discover -s tests`. OpenAI responses are simulated. To include the two database tests, set `REMY_TEST_PG_PORT` to the port of a disposable local PostgreSQL server with a `remy_test` role able to create schemas in the `postgres` database. The tests use isolated schemas on 127.0.0.1.

## API endpoints

| Method | Path | Auth | Purpose |
|---|---|---|---|
| `GET` | `/health` | — | Process status, version and environment |
| `GET` | `/api/v1/users/me` | Bearer `initData` | Current user profile, plan, and Neuron balance |
| `PATCH` | `/api/v1/users/me` | Bearer `initData` | Update character ID or a personal API key |
| `PATCH` | `/api/v1/users/me/character` | Bearer `initData` | Change the active speaking style and custom name |
| `POST` | `/api/v1/chat` | Bearer `initData` | Submit a text request |
| `POST` | `/api/v1/chat/voice` | Bearer `initData` | Submit audio for transcription and a reply |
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

1. **Production** uses `Authorization: Bearer <initData>`. The server verifies the signed Telegram launch data and checks its age.
2. **Local development** accepts a development identity when `APP_ENV=development`.
   ```
   Authorization: Bearer dev:<your_telegram_id>
   ```

---

## Docker container

```bash
# Build image
docker build -t remy-backend .

# Run container
docker run -d -p 127.0.0.1:8000:8000 --env-file .env --name remy-backend remy-backend
```
