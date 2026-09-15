# Remy — System Architecture & Technical Design

This document details the engineering architecture, data design, cognitive pipelines, and business mechanics of **Remy** — an AI-powered voice assistant and autonomous task manager built for the Telegram ecosystem and the modern Web.

---

## 1. System Vision & Core Design Principles

Remy is engineered as a **hybrid voice-first cognitive platform**, resolving a fundamental friction in conversational AI: *chatting is easy, but task execution and configuration in a conversational interface are cumbersome.*

```
   ┌─────────────────────────────────────────────────────────────┐
   │                   Remy Dual-Interface Model                 │
   ├──────────────────────────────┬──────────────────────────────┤
   │      Telegram Chat Plane     │      Mini App / PWA Plane    │
   │  • Voice-first input         │  • Visual dashboards         │
   │  • Sub-second response       │  • Tool configuration        │
   │  • Conversational memory     │  • Integrations hub          │
   │  • Proactive reminders       │  • Token & plan management   │
   └──────────────────────────────┴──────────────────────────────┘
```

### Core Design Principles

1. **Zero-Click Voice Interaction**: Interactions begin naturally by pressing Telegram’s native voice recording button. No activation phrases, no nested menus.
2. **Cost-Arbitrated Cognitive Routing**: Rather than passing every single user input through expensive frontier models, a sub-millisecond local classifier routes intents across tiered models with strict tokenomic controls ("Neurons").
3. **Asynchronous Memory Cortex**: Extraction of long-term preferences and facts is decoupled from response generation, ensuring low voice latency while accumulating personal context over time.
4. **Resilient Direct Database Pooling**: Built on `asyncpg` directly with PostgreSQL to eliminate ORM abstraction overhead, delivering $<15\text{ms}$ query round-trips.
5. **Progressive Web App (PWA) Portability**: The Telegram Mini App is packaged with service workers and web manifests to support home screen installation and graceful offline fallback.

---

## 2. High-Level Architecture (C4 Model)

The following diagram illustrates the interaction between user touchpoints, the API gateway, the cognitive pipeline, storage, and external providers:

```mermaid
graph TB
    subgraph ClientLayer["Client Layer (User Interface)"]
        TG_Voice["Telegram Voice / Text Chat"]
        TG_TMA["Telegram Mini App (React + Vite)"]
        PWA["Standalone PWA (Desktop / Mobile)"]
    end

    subgraph GatewayLayer["Gateway & Security Layer"]
        FastAPI["FastAPI Gateway (Uvicorn / ASGI)"]
        AuthMiddleware["HMAC-SHA256 Auth & UserMiddleware"]
        RateLimiter["Neuron Balance & Limit Guardrail"]
    end

    subgraph EngineLayer["Cognitive AI Engine"]
        Classifier["Local Complexity Classifier (<1ms)"]
        Whisper["OpenAI Whisper-1 (STT)"]
        PersonaEngine["Multi-Persona Prompt Constructor"]
        ToolDispatcher["Agentic Tool Dispatcher (Function Calling)"]
        SelfReflection["Self-Reflection Validator (Complex Tasks)"]
        MemoryExtractor["Async Cortex Memory Extractor"]
        TTS["OpenAI TTS-1 Audio Engine"]
    end

    subgraph StorageLayer["Data & Persistence Layer"]
        PG[(PostgreSQL / Supabase via asyncpg Pool)]
        Scheduler["APScheduler (Reminders & Alarms)"]
    end

    subgraph ProviderLayer["External Services & Integrations"]
        OpenAI_API["OpenAI API (GPT-4o-mini / GPT-4o)"]
        Weather_API["OpenWeatherMap API"]
        External_Future["Logistics & FinTech (Nova Poshta / Monobank)"]
    end

    %% Flow connections
    TG_Voice -->|Webhook / Polling| FastAPI
    TG_TMA -->|HTTPS REST with initData| FastAPI
    PWA -->|HTTPS REST with Dev/Session Token| FastAPI

    FastAPI --> AuthMiddleware
    AuthMiddleware --> RateLimiter
    RateLimiter --> Classifier

    TG_Voice -.->|Audio .ogg| Whisper
    Whisper --> Classifier

    Classifier -->|Route simple / tool / complex| PersonaEngine
    PersonaEngine --> ToolDispatcher
    ToolDispatcher <--> OpenAI_API
    ToolDispatcher <--> Weather_API
    ToolDispatcher <--> StorageLayer

    ToolDispatcher --> SelfReflection
    SelfReflection --> TTS
    TTS -.->|Audio response| TG_Voice

    SelfReflection -.->|Async Trigger| MemoryExtractor
    MemoryExtractor -.->|Update user_memory JSONB| PG

    FastAPI <-->|High-speed SQL| PG
    Scheduler <-->|Poll due jobs| PG
    Scheduler -.->|Push notification| TG_Voice
```

---

## 3. Cognitive Request Pipeline (10-Step Execution Lifecycle)

Every incoming query undergoes a coordinated 10-step pipeline managed by `AIService`:

```mermaid
sequenceDiagram
    autonumber
    actor User
    participant Bot as Telegram Bot / TMA
    participant AI as AIService
    participant Class as Complexity Classifier
    participant DB as PostgreSQL (asyncpg)
    participant OpenAI as OpenAI API
    participant Tools as Tool Dispatcher
    participant Mem as Async Memory Extractor

    User->>Bot: Send Voice / Text message
    Bot->>AI: dispatch(user_id, text, voice_flag)
    AI->>DB: Credit daily neuron bonus if first daily request
    AI->>Class: classify_complexity(text) -> simple | tool_use | complex
    AI->>DB: Check Neuron balance >= cost threshold
    alt Insufficient Balance
        AI-->>User: Reply with "Limit reached. Upgrade or switch to BYOK"
    end
    AI->>DB: Load Persona + Long-Term Memory (user_memory JSONB)
    AI->>DB: Load recent conversation history (Context Window: 10-100 msgs)
    AI->>OpenAI: Request completion with tools enabled
    loop Function Calling (up to 3 iterations)
        OpenAI-->>AI: Call tool (e.g. create_note, get_weather)
        AI->>Tools: execute_tool(name, args)
        Tools-->>AI: Tool response
        AI->>OpenAI: Submit tool result
    end
    OpenAI-->>AI: Final generated response
    opt If Complex Query
        AI->>OpenAI: Self-Reflection Pass (verify against hallucination)
    end
    AI->>DB: Deduct spent Neurons from balance
    par Non-blocking execution
        AI-)Mem: extract_and_save(user_id, user_message)
        Mem->>DB: Upsert detected facts into user_memory JSONB
    and Return response
        AI->>DB: Save user & assistant messages to messages table
        AI-->>Bot: Deliver Text or TTS Voice Audio
        Bot-->>User: Display answer in Telegram
    end
```

### The 10 Pipeline Stages Explained:

1. **Daily Neuron Reset**: Checks `neuron_reset_at`. If 24 hours have elapsed, credits the tier’s daily grant (`100` for Free, `500` for Plus, `2000` for Pro).
2. **Local Zero-Cost Complexity Classification**: Sub-millisecond regex classifier categorizes the message locally into:
   - `simple` (standard conversation, small talk)
   - `tool_use` (matches triggers for notes, weather, reminders, calendar, alarms)
   - `complex` (analytical prompts, coding, long writing, detailed explanations)
3. **Balance Guardrail**: Checks if `neuron_balance >= MIN_REQUIRED[complexity]`. If deficient, fails gracefully with an upgrade prompt.
4. **Dynamic System Prompt Assembly**: Blends the chosen character persona (Itasist, Official, Surzhyk), user-defined nickname, and stored long-term memory facts.
5. **Sliding Context Window Hydration**: Loads conversation history from `messages` based on subscription plan:
   - Free: 10 messages
   - Plus: 30 messages
   - Pro: 50 messages
   - BYOK: 100 messages
6. **Agentic Tool Execution Loop**: Up to 3 iterations of tool calls supported. The agent can check calendar events, store a note, and schedule a reminder in a single query.
7. **Self-Reflection Verification**: For `complex` reasoning tasks, an independent reflection prompt verifies the drafted response against hallucinations and logical consistency.
8. **Neuron Debiting**: Exact cost deducted atomically from the user's balance based on model and tool usage.
9. **Asynchronous Non-Blocking Cortex Memory Extraction**: Fired as a background task (`asyncio.create_task`), parsing personal disclosures (job, city, family, preferences, goals) and saving them to `users.user_memory`.
10. **Telemetry & Message Persistence**: Logs the prompt, response, model version, complexity tag, and token burn into the database for auditability and analytics.

---

## 4. Product & Economic Model: The "Neuron" Tokenomics

To prevent API cost overruns and establish predictable SaaS margins, Remy uses an internal utility currency called **Neurons**.

### Consumption Matrix

| Query Type | Underlying Engine | Neuron Cost | Unit Margin Objective |
|---|---|---|---|
| **Simple Chat** | `gpt-4o-mini` | **1 Neuron** | High-volume free engagement |
| **Tool Execution** | `gpt-4o-mini` + Tool Dispatcher | **5 Neurons** | Covers multi-turn function calling |
| **Complex Analysis** | `gpt-4o` + Self-Reflection pass | **25 Neurons** | Premium intelligence pass |
| **Voice Synthesis** | OpenAI `tts-1` | **+10 Neurons** | Audio generation surcharge |

### Subscription Tiers

```
┌─────────────────┬─────────────────┬─────────────────┬─────────────────┐
│      Free       │      Plus       │       Pro       │      BYOK       │
├─────────────────┼─────────────────┼─────────────────┼─────────────────┤
│ 100 Neurons/day │ 500 Neurons/day │ 2000 Neurons/day│ Unlimited       │
│ 10 msg context  │ 30 msg context  │ 50 msg context  │ 100 msg context │
│ Basic Tools     │ All Tools       │ All Tools       │ All Tools       │
│ No TTS          │ TTS Audio       │ Priority TTS    │ Custom TTS/Key  │
│ No Memory       │ Cortex Memory   │ Cortex Memory   │ Cortex Memory   │
└─────────────────┴─────────────────┴─────────────────┴─────────────────┘
```

- **BYOK (Bring Your Own Key)**: Users provide their own OpenAI API key. The platform eliminates all neuron checks and provides maximum context windows (100 messages), incurring **$0 marginal infrastructure AI cost**.

---

## 5. Multi-Persona Cognitive Engine

Remy avoids rigid, robotic responses by offering three distinct linguistic and cultural personas with dynamic naming:

```
                  ┌──────────────────────────────┐
                  │      Persona Engine          │
                  └──────────────┬───────────────┘
          ┌──────────────────────┼──────────────────────┐
          ▼                      ▼                      ▼
┌───────────────────┐  ┌───────────────────┐  ┌───────────────────┐
│     Itasist       │  │     Official      │  │     Surzhyk       │
│  "Кент" (Onyx)    │  │  "Офіціоз" (Alloy)│  │   "Бро" (Echo)    │
│ Tech/startup      │  │ Literary standard │  │ Vernacular blend, │
│ slang, witty,     │  │ Ukrainian, formal,│  │ friendly, warm,   │
│ concise           │  │ precise           │  │ neighbourly       │
└───────────────────┘  └───────────────────┘  └───────────────────┘
```

- **Dynamic Name Injection**: The user can rename any persona (e.g. changing "Кент" to "Макс"). The system dynamically updates prompt templates.
- **Dialect & Slang Resilience**: The system prompt instructs the models to recognize Ukrainian, Russian, English tech jargon, and Surzhyk interchangeably without correcting the user.

---

## 6. Security & Identity Architecture

### 1. Telegram WebApp HMAC-SHA256 Authentication
All requests from the Mini App send Telegram's signed `initData` in the `Authorization: Bearer <initData>` header.

```
[Telegram WebApp] ──► Authorization: Bearer query_id=...&user=...&hash=...
                           │
                           ▼
                 [FastAPI Auth Middleware]
                           │
  1. Parse key-value pairs sorted alphabetically (excluding hash)
  2. data_check_string = "key=value\n..."
  3. secret_key = HMAC_SHA256("WebAppData", TELEGRAM_BOT_TOKEN)
  4. calculated_hash = HMAC_SHA256(secret_key, data_check_string)
  5. Assert calculated_hash == hash
  6. Assert (current_time - auth_date) < 86400 seconds (Replay protection)
```

### 2. Developer Bypass
For local UI development without opening Telegram:
- Header: `Authorization: Bearer dev:<telegram_id>`
- Permitted strictly when `APP_ENV=development`.

---

## 7. Data Architecture & Database Schema

The database is built on **PostgreSQL** (hosted on Supabase) accessed via high-performance connection pools in `asyncpg`.

```mermaid
erDiagram
    USERS ||--o{ MESSAGES : generates
    USERS ||--o{ NOTES : owns
    USERS ||--o{ REMINDERS : schedules
    USERS ||--o{ USER_INTEGRATIONS : configures
    USERS }o--|| CHARACTERS : selects

    USERS {
        uuid id PK
        bigint telegram_id UK
        varchar username
        varchar first_name
        varchar plan
        int neuron_balance
        int neuron_daily_bonus
        timestamptz neuron_reset_at
        jsonb user_memory
        varchar character_slot
        varchar character_custom_name
        text byok_key
        timestamptz created_at
    }

    MESSAGES {
        uuid id PK
        uuid user_id FK
        varchar role
        text content
        varchar complexity
        varchar model_used
        int neurons_spent
        timestamptz created_at
    }

    NOTES {
        uuid id PK
        uuid user_id FK
        varchar title
        text content
        varchar source
        timestamptz created_at
        timestamptz updated_at
    }

    REMINDERS {
        uuid id PK
        uuid user_id FK
        text text
        timestamptz remind_at
        boolean is_sent
        timestamptz created_at
    }

    CHARACTERS {
        uuid id PK
        varchar name
        varchar slug UK
        text system_prompt
        varchar voice_id
    }

    USER_INTEGRATIONS {
        uuid id PK
        uuid user_id FK
        varchar provider_id
        boolean is_enabled
        jsonb config
        timestamptz updated_at
    }
```

### Database Performance Highlights:
- **UUID Primary Keys**: Decouples the database from Telegram-specific integer IDs, allowing future web/email/WhatsApp accounts to bind to the same records.
- **Partial Indexes**: `idx_reminders_pending ON reminders(remind_at) WHERE is_sent = FALSE` enables instantaneous lookup for background schedulers.
- **JSONB Cortex Storage**: Schema-less `user_memory` allows flexible fact extraction without requiring constant migration runs for new personal attribute types.

---

## 8. Extensibility & The Provider Pattern

Remy isolates all external 3rd-party services behind a unified `BaseProvider` abstraction:

```python
class BaseProvider(ABC):
    provider_id: str
    name: str

    @abstractmethod
    async def get_data(self, user_id: str, config: dict) -> dict:
        """Fetch real-time data for dashboard or tool execution."""
        pass

    @abstractmethod
    async def execute_action(self, user_id: str, action: str, params: dict) -> dict:
        """Execute action triggered by LLM tool dispatcher."""
        pass
```

### Adding Future Integrations
Adding services like **Nova Poshta** (tracking), **Monobank** (balances), or **DTEK** (power outages) only requires implementing `BaseProvider` and registering the provider in `app/providers/`. The core AI engine automatically registers the tool declarations without altering core routing logic.

---

## 9. Deployment Topology

```
             ┌────────────────────────┐
             │   Cloudflare / DNS     │
             └───────────┬────────────┘
                         │
        ┌────────────────┴────────────────┐
        ▼                                 ▼
┌──────────────────┐            ┌──────────────────┐
│  Vercel / Netlify│            │  VPS / Docker    │
│  (Frontend PWA)  │            │  (FastAPI Backend│
│  React 18 + Vite │            │   + Aiogram 3.x) │
└──────────────────┘            └────────┬─────────┘
                                         │ asyncpg (Direct Pool)
                                         ▼
                                ┌──────────────────┐
                                │ PostgreSQL 15+   │
                                │ (Supabase DB)    │
                                └──────────────────┘
```

- **Backend**: Containerized via Docker (`backend/Dockerfile`), exposed via Uvicorn ASGI with auto-reconnecting `asyncpg` pools.
- **Frontend**: Zero-config static deployment via Vercel (`frontend/vercel.json`), proxied to the backend domain with environment configuration.
