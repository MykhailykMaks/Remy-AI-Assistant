<div align="center">

# 🎙️ Remy — Autonomous AI Voice Companion & Task Platform

**Voice-first intelligence for Telegram and the Web with Zero-Click accessibility, cognitive intent routing, and unit-economic tokenomics.**

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.111+-009688?style=flat&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![Aiogram](https://img.shields.io/badge/Aiogram-3.x-2CA5E0?style=flat&logo=telegram&logoColor=white)](https://docs.aiogram.dev)
[![React](https://img.shields.io/badge/React-18-61DAFB?style=flat&logo=react&logoColor=black)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.5-3178C6?style=flat&logo=typescript&logoColor=white)](https://www.typescriptlang.org)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-asyncpg-4169E1?style=flat&logo=postgresql&logoColor=white)](https://www.postgresql.org)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

[Architecture Guide](./ARCHITECTURE.md) • [Product Roadmap](./ROADMAP.md) • [Changelog](./CHANGELOG.md)

</div>

---

## 💡 Executive Summary & Value Proposition

Most conversational AI bots suffer from three critical commercial flaws:
1. **Friction in Task Execution**: Conversational interfaces are great for speaking, but terrible for organizing, reviewing lists, and managing configurations.
2. **Fragile Unit Economics**: Routing every casual query or greeting through high-parameter reasoning models results in unsustainable API bills.
3. **Impersonal, Robotic Experience**: Standard assistants lack local cultural nuance, speaking in sterile translated boilerplate while forgetting user context across sessions.

**Remy solves this with a purpose-built dual-surface architecture:**
- **The Telegram Voice Plane**: Zero-Click voice communication with sub-second response times, native audio transcription, and autonomous tool calling.
- **The Mini App / PWA Plane**: A rich visual control dashboard (Telegram Mini App + installable PWA) for organizing notes, active reminders, integration settings, and token balances.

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

---

## ⚡ Key Innovations & Architectural Highlights

### 1. Cost-Arbitrated Intelligence: The "Neuron" Economy
Instead of uncontrolled API consumption, Remy operates on an internal utility currency called **Neurons**:
- **Zero-Latency Local Routing (<1ms)**: A local keyword classifier evaluates prompt complexity *before* touching external APIs.
- **Cost Arbitration**:
  - `Simple` queries ($1\text{ Neuron}$) $\rightarrow$ `gpt-4o-mini`.
  - `Tool Use` queries ($5\text{ Neurons}$) $\rightarrow$ `gpt-4o-mini` with multi-turn Function Calling.
  - `Complex` queries ($25\text{ Neurons}$) $\rightarrow$ `gpt-4o` with a dedicated Self-Reflection verification loop.
  - `Voice Audio` ($+10\text{ Neurons}$) $\rightarrow$ OpenAI `tts-1` synthesis.
- **Sustainable Tiers**: Free ($100$/day), Plus ($500$/day), Pro ($2{,}000$/day), and **BYOK** (Bring Your Own Key) for unlimited zero-marginal-cost operation.

### 2. Autonomous Agentic Tool Dispatcher
Remy does not merely converse — it executes real-world actions via iterative function calling (up to 3 turns per intent):
- 📝 **Notes Management**: Create, search, update, and delete unstructured notes with automatic topic categorisation.
- ⏰ **Proactive Reminders & Alarms**: Scheduled via an in-process `APScheduler` worker engine.
- 🌤️ **Real-Time Weather**: Geospatial weather forecasts via OpenWeatherMap.
- 📅 **Calendar Automation**: Event scheduling and natural language itinerary planning.

### 3. Asynchronous Cortex Memory (Non-Blocking)
Personal facts (profession, hometown, family, preferences, goals) are parsed asynchronously (`extract_and_save`) in the background after the response is sent. Extracted facts are stored in `users.user_memory` (JSONB) and dynamically injected into future conversation contexts.

### 4. Multi-Persona Speech & Cultural Dialects
Users can select from three tailored cultural linguistic profiles or assign custom names:
- **Itasist ("Кент")**: Ukrainian tech / startup slang, witty, punchy, and concise. Voice: `onyx`.
- **Official ("Офіціоз")**: Pure literary Ukrainian, precise, structured, and formal. Voice: `alloy`.
- **Surzhyk ("Бро")**: Authentic regional vernacular blend, warm, neighborly, and empathetic. Voice: `echo`.

### 5. High-Throughput Direct Connection Pooling
Remy eschews heavy ORMs in favor of direct **`asyncpg` connection pools** to PostgreSQL/Supabase. Queries achieve $<15\text{ms}$ latency, essential for real-time voice conversational agents.

---

## 🏗️ High-Level System Architecture

```mermaid
graph LR
    subgraph Clients["Clients"]
        Voice["Telegram Voice"]
        TMA["Telegram Mini App"]
        PWA["Standalone PWA"]
    end

    subgraph Core["FastAPI Core & Security"]
        Gateway["API Gateway & Webhook"]
        Auth["HMAC-SHA256 Auth"]
        Router["Neuron Guardrail & Classifier"]
    end

    subgraph AI["Cognitive Layer"]
        Whisper["Whisper STT"]
        LLM["Tool Dispatcher (GPT-4o / mini)"]
        TTS["TTS-1 Audio"]
        Cortex["Async Memory Extractor"]
    end

    subgraph Data["Persistence Layer"]
        DB[(PostgreSQL / asyncpg)]
        Sched["APScheduler Engine"]
    end

    Voice --> Gateway
    TMA --> Gateway
    PWA --> Gateway

    Gateway --> Auth
    Auth --> Router
    Router --> Whisper
    Whisper --> LLM
    LLM <--> Data
    LLM --> TTS
    LLM -.-> Cortex
    Cortex -.-> DB
    Sched <--> DB
```

> 📘 **For the complete architectural design, C4 diagrams, and security specifications, read [ARCHITECTURE.md](./ARCHITECTURE.md).**

---

## 🗺️ Product Roadmap

- [x] **v0.1.0 — MVP Core**: Voice-to-text pipeline, Telegram Bot + Mini App, initial asyncpg schema.
- [x] **v0.2.0 - v0.3.0 — Cognitive Architecture & PWA**: Neuron economy, local classifier, agentic tools, multi-persona engine, PWA installation, and async Cortex memory.
- [ ] **v0.4.0 — Real-World Integrations (In Progress)**: Nova Poshta parcel tracking, Monobank open banking balances, DTEK blackout schedules, Google Calendar 2-way sync.
- [ ] **v1.0.0 — Global Scale**: Multilingual voice detection, omnichannel WhatsApp/Web presence, automated Stripe & LiqPay billing.

> 🗺️ **For detailed milestones, timelines, and feature breakdowns, read [ROADMAP.md](./ROADMAP.md).**

---

## 📂 Repository Structure

```
remy/
├── backend/                  # FastAPI Application & Cognitive Engine
│   ├── app/
│   │   ├── api/v1/           # REST Endpoints (users, notes, reminders, chat, integrations)
│   │   ├── bot/              # Aiogram 3.x Telegram Bot (handlers, middlewares, keyboards)
│   │   ├── core/             # Configuration, asyncpg database pool, scheduler, personas
│   │   ├── db/migrations/    # Production SQL migrations (001_initial, 002_stage2_core)
│   │   ├── providers/        # Extensible BaseProvider implementations (weather, notes)
│   │   └── services/         # AIService, NeuronService, MemoryExtractor, Tools
│   ├── Dockerfile            # Containerized backend build
│   └── requirements.txt      # Python dependencies
│
├── frontend/                 # Telegram Mini App & Progressive Web App
│   ├── src/
│   │   ├── api/              # Axios HTTP client with auto-inject Telegram initData
│   │   ├── components/       # UI Tabs, Modals (CharacterPicker, AddToHomeScreen)
│   │   ├── hooks/            # useTelegram, useUser, useAudioRecorder
│   │   └── store/            # Zustand global reactive store
│   ├── public/               # PWA Manifest and Service Worker
│   └── package.json          # React 18, Vite 5, Tailwind CSS dependencies
│
├── docs/                     # Detailed architectural archives & notes
├── ARCHITECTURE.md           # Comprehensive Technical System Specification
├── ROADMAP.md                # Strategic Product Roadmap & Milestones
├── CHANGELOG.md              # Historical version changelog
└── README.md                 # Project Overview & Executive Pitch
```

---

## 🚀 Quickstart for Developers

### Prerequisites
- Python 3.11+
- Node.js 18+
- PostgreSQL 15+ (or Supabase instance)
- Telegram Bot Token (from [@BotFather](https://t.me/BotFather))
- OpenAI API Key

### 1. Backend Setup

```bash
cd backend

# Create environment file from template
cp .env.example .env
# Edit .env and supply TELEGRAM_BOT_TOKEN, OPENAI_API_KEY, and DATABASE_URL

# Install Python dependencies
pip install -r requirements.txt

# Run migrations
psql $DATABASE_URL < app/db/migrations/001_initial.sql
psql $DATABASE_URL < app/db/migrations/002_stage2_core.sql

# Start backend in development mode (Polling)
APP_ENV=development uvicorn app.main:app --reload --port 8000
```

### 2. Frontend Setup

```bash
cd frontend

# Install Node dependencies
npm install

# Setup environment
cp .env.example .env.local
# Set VITE_API_URL=http://localhost:8000 (or your tunnel URL)

# Start development server
npm run dev

# Build production bundle
npm run build
```

---

## 🔒 Security & Privacy

- **Telegram initData Validation**: Every request from the Mini App is validated against Telegram's cryptographic HMAC-SHA256 signature with replay prevention.
- **BYOK Privacy**: Bring-Your-Own-Key tokens are utilized exclusively for the respective user's API calls and can be revoked at any moment.
- **Zero Credentials in Git**: All sensitive tokens and credentials are strictly excluded via `.gitignore`.

---

## 📄 License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.
