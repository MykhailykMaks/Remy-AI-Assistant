# How Remy handles a request

[Product overview](README.md) · [Backend setup](backend/README.md) · [Test suite](backend/tests)

**0.4.0-rc.1** has two entry points. The Telegram bot is convenient for a quick message. The Mini App adds a microphone, a keyboard and a place to review what was saved. Both use the same Python service for chat requests.

```mermaid
flowchart TD
    TG["Telegram chat"] --> Bot["aiogram handlers"]
    App["React Mini App"] --> API["FastAPI"]
    Bot --> Input["Text or transcribed audio"]
    API --> Input
    Input --> Decide{"Explicit note?"}
    Decide -->|Yes| Notes["Save and verify"]
    Decide -->|No| AI["Model routing and tools"]
    AI -->|Note tool| Notes
    AI --> Budget["Token reservations"]
    Notes --> DB[("PostgreSQL")]
    Budget --> DB
    API -->|Review saved items| DB
```

## A note is a useful test of reliability

Consider the typed message **«Запиши: купити батарейки»**. Its meaning is clear enough to act on directly. The tricky part is what happens if Telegram retries delivery after the database has already accepted the note.

1. The [Telegram handler](backend/app/bot/handlers/request.py) derives a stable note ID from the bot, chat and message IDs. Two separate messages with the same words get different IDs.
2. [AIService.ask](backend/app/services/ai_service.py) checks for a note belonging to this user and request. If it finds one, it can return a receipt without spending more Neurons.
3. A recognized command with an empty body prompts the user for the missing text. For a new note with content, the service checks the user's balance and calls the [notes service](backend/app/services/note_service.py) directly.
4. A successful write produces a receipt. The Mini App can read the note through the [notes API](backend/app/api/v1/notes.py).

The retry guarantee is specific to the Telegram message ID. [Mini App chat](backend/app/api/v1/chat.py) also recognizes explicit notes, but separate submissions there do not carry that Telegram identifier. Voice messages require [transcription](backend/app/services/ai/whisper.py) before Remy can inspect the words.

## When a model is useful

For a question or a less explicit request, the [local classifier](backend/app/services/complexity_classifier.py) helps select a model. The service combines the user's [chosen speaking style](backend/app/core/characters.py) with conversation history and available memory. The model can request [tools](backend/app/services/tools), including notes and reminders. For complex answers the service can run a second review. If that review fails, it keeps the first answer.

### Two different limits

| What is limited | Where it lives | Why it matters |
| --- | --- | --- |
| A user's Neurons | [Balance service](backend/app/services/neuron_service.py) | Daily credits and costs give users a way to see how much they can do. An explicit note can still cost Neurons even though it skips text generation. |
| Shared model tokens | [Quota service](backend/app/services/ai/quota.py) and [migration 003](backend/app/db/migrations/003_openai_usage.sql) | Concurrent workers reserve capacity against a daily model group budget in PostgreSQL before sending a request. |

The shared ledger settles each reservation against reported usage. An ambiguous failure can leave the reservation in place for the UTC day. This trades available capacity for a lower risk of double counting the remaining allowance. Audio charges are separate. See [model configuration](backend/app/core/openai_config.py) and [usage controls](backend/README.md#openai-usage).

## Entry points and state

| Component | Responsibility |
| --- | --- |
| [React and TypeScript](frontend/src/App.tsx) | Render the Mini App, record audio, show saved items and manage profile settings. The [preview](frontend/src/api/designPreview.ts) simulates API responses locally. |
| [API client](frontend/src/api/client.ts) and [authentication](backend/app/api/v1/auth.py) | Pass Telegram Mini App launch data to FastAPI. The backend checks its signature and age. Development identities are for a private local environment only. |
| [Application lifecycle](backend/app/main.py) | Start the database pool, bot dispatcher and scheduler. Development defaults to polling. Production defaults to a webhook and can use polling with `TELEGRAM_MODE=polling`. |
| [PostgreSQL](backend/app/db/migrations) | Persist users, messages, notes, reminders, memory and usage records. All workers sharing a budget need access to the same ledger. |

Production frontend requests use same-origin routes. Before connecting a host, set the HTTPS API destination in both [Vercel rewrites](frontend/vercel.json) and [the chat proxy](frontend/api/remy-chat.js). Keep development authentication off on public hosts. The [Android shortcut](frontend/public/quick.html) launches Telegram.

## What to verify

- [Note and delivery tests](backend/tests/test_reliable_core.py) cover repeated messages, empty commands and voice input.
- [Model tests](backend/tests/test_openai.py) exercise routing, fallback and simulated provider responses.
- [Database tests](backend/tests/test_quota_postgres.py) exercise reservations against an isolated PostgreSQL instance.
- [Mobile checks](docs/REMY_0_4_MOBILE_SMOKE.md) cover the steps that automated tests cannot confirm on a phone, including shortcut behavior, recording and finding a saved note.
