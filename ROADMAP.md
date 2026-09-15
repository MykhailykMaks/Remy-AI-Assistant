# Remy — Strategic Product & Engineering Roadmap

This document outlines the product evolution, architectural milestones, and delivery roadmap for **Remy** — the AI voice assistant and autonomous task companion designed for Telegram and the modern Web.

---

## Roadmap Overview

```
 [v0.1.0 MVP] ───► [v0.2.0 - v0.3.0] ───► [v0.4.0 Integrations] ───► [v1.0.0 Ecosystem]
  Core Pipeline      Cognitive System       Real-World APIs            Cross-Platform
  Voice + Mini App   Neurons + Memory       Logistics + FinTech        Global Scale
```

---

## Milestones & Release Schedule

### 🏁 Milestone 1: MVP Core & Conversational Engine (`v0.1.0`) — *Shipped*
> **Focus**: Foundational voice-to-text pipeline, dual-interface concept, and instant database layer.

- [x] **Dual Interaction Model**: Telegram Bot for high-frequency conversational input + Telegram Mini App (TMA) for configuration and data review.
- [x] **Zero-Click Voice Pipeline**: Telegram voice message (`.ogg`) $\rightarrow$ OpenAI Whisper STT $\rightarrow$ LLM generation $\rightarrow$ Telegram reply.
- [x] **High-Throughput Database Architecture**: Direct PostgreSQL connection pool via `asyncpg` (bypassing ORM overhead for $<15\text{ms}$ query latency).
- [x] **Telegram Security**: HMAC-SHA256 signature verification for Mini App `initData`, with secure developer bypass headers for local testing.
- [x] **Baseline Mini App UI**: React 18, Vite, and Tailwind CSS dashboard featuring 5 functional tabs (Dashboard, Integrations, Main, Premium, Roles).
- [x] **Initial Extensibility**: `BaseProvider` abstract class introduced with sample Weather and Notes providers.

---

### 🧠 Milestone 2: Cognitive Architecture & PWA (`v0.2.0` – `v0.3.0`) — *Current Release*
> **Focus**: Autonomous tool execution, intelligent cost routing, personality engine, and offline resilience.

- [x] **Progressive Web App (PWA) Layer**:
  - Offline fallback state with graceful mock hydration (`useUser`).
  - Native home screen installation prompts (`AddToHomeScreen` modal) for iOS, Android, and Desktop.
- [x] **Multi-Persona Engine**:
  - Three distinct cultural linguistic profiles:
    - **Itasist** (Techie / Startup slang, witty, concise).
    - **Official** (Literary standard, formal, structured).
    - **Surzhyk** (Authentic regional vernacular, warm, neighbourly).
  - Dynamic user-customizable assistant names.
- [x] **Local Zero-Cost Complexity Routing**:
  - Sub-millisecond ($<1\text{ms}$) regex-based intent classification running locally in Python without API roundtrips.
  - Automatically classifies queries into `simple` (1 Neuron), `tool_use` (5 Neurons), and `complex` (25 Neurons).
- [x] **Agentic Function Calling Loop**:
  - Multi-step iterative tool execution (up to 3 iterations per turn).
  - Tool set: `notes` (read/write/delete), `reminders` (scheduled via APScheduler), `weather` (OpenWeatherMap), `calendar` (event management), and `alarm` (wake-up alerts).
- [x] **"Neuron" Token Economy**:
  - Internal utility credit balance to arbitrate API costs and enforce unit profitability.
  - Tiered daily credits: Free ($100$), Plus ($500$), Pro ($2{,}000$), and BYOK (unlimited).
- [x] **Asynchronous Cortex Memory (Long-Term User Memory)**:
  - Non-blocking extraction of personal facts (profession, preferences, location, family, goals) stored as structured JSONB in PostgreSQL.
  - Dynamic prompt injection of user facts on subsequent interactions.
- [x] **Self-Reflection Verification Loop**:
  - Secondary verification pass on `complex` analytical tasks to eliminate hallucinations and verify factual integrity before dispatching replies.
- [x] **Voice Synthesis (TTS)**:
  - OpenAI `tts-1` integration for voice responses matching the persona's designated voice profile (`onyx`, `alloy`, `echo`).

---

### 🔌 Milestone 3: Real-World Integrations & Automation Hub (`v0.4.0`) — *In Progress*
> **Focus**: Deep utility integrations into Ukrainian and global daily services, eliminating friction for everyday tasks.

- [ ] **Logistics & Delivery (Nova Poshta)**:
  - Automated tracking of parcels by tracking number (TTN).
  - Push notifications on parcel arrival and department delivery.
- [ ] **FinTech & Expense Tracking (Monobank Open API)**:
  - Read-only balance queries and categorized spending digests via voice.
  - Alerts for cashback opportunities and balance thresholds.
- [ ] **Energy & Infrastructure (DTEK Blackout Schedules)**:
  - City/district schedule lookup for planned power outages.
  - Proactive reminders 30 minutes before scheduled power cuts.
- [ ] **Calendar Synchronization**:
  - Two-way synchronization with Google Calendar and Apple iCloud via CalDAV.
  - Natural language scheduling: *"Reschedule my 3 PM meeting to tomorrow morning"*.
- [ ] **Unified Web & Mobile Push Notifications**:
  - Firebase Cloud Messaging (FCM) and Apple Push Notification service (APNs) integration for notifications independent of Telegram client state.
- [ ] **BYOK Key Encryption**:
  - Fernet AES-128 / Supabase Vault hardware-grade encryption for user-provided API keys.

---

### 🌍 Milestone 4: Global Scale & Platform Independence (`v1.0.0`) — *Planned*
> **Focus**: Multi-platform accessibility, native subscription monetization, and localized voice models.

- [ ] **Omnichannel Client Interfaces**:
  - Standalone desktop client (Tauri / Electron).
  - WhatsApp Business and Discord bot integrations sharing the same unified backend and memory cortex.
- [ ] **Multilingual Real-Time Voice Intelligence**:
  - Automatic language detection and dialect adaptation across Ukrainian, Polish, English, German, and Spanish.
- [ ] **Automated Monetization & Billing**:
  - Stripe and LiqPay recurring subscriptions for Plus and Pro tiers.
  - Crypto payment rails (USDT / TON) for privacy-conscious users.
- [ ] **Team & Household Workspaces**:
  - Multi-user shared memory, collaborative note spaces, and assigned group reminders.
- [ ] **Local LLM & On-Premise Support**:
  - Compatibility with Ollama and vLLM for privacy-sensitive enterprise deployments.

---

## Feature Complexity & Priority Matrix

| Feature | Target Version | Technical Complexity | Business Impact | Status |
|---|---|---|---|---|
| Zero-Click Voice Pipeline | v0.1.0 | Medium | High | **Shipped** |
| Telegram Mini App Dashboard | v0.1.0 | Medium | High | **Shipped** |
| Multi-Persona Speech Engine | v0.2.0 | Medium | High | **Shipped** |
| Local Zero-Latency Classifier | v0.3.0 | Low | High (Cost reduction) | **Shipped** |
| Neuron Token Economy | v0.3.0 | Medium | Critical (Unit margins) | **Shipped** |
| Asynchronous Cortex Memory | v0.3.0 | High | High (Retention) | **Shipped** |
| Self-Reflection Validator | v0.3.0 | Medium | High (Trust/Accuracy) | **Shipped** |
| Nova Poshta Tracking | v0.4.0 | Medium | High (Local Utility) | In Development |
| Monobank Open Banking | v0.4.0 | Medium | High (Engagement) | In Development |
| DTEK Blackout Alerts | v0.4.0 | Medium | High (High urgency) | Planned |
| Google Calendar 2-Way Sync | v0.4.0 | High | High (Productivity) | Planned |
| Stripe / LiqPay Billing | v1.0.0 | High | Critical (Revenue) | Planned |
| Omnichannel WhatsApp / Web | v1.0.0 | Very High | Critical (TAM Growth) | Planned |

---

## Contributing & Feature Suggestions

To propose features or follow active development tickets:
- Review technical specifications in [ARCHITECTURE.md](./ARCHITECTURE.md).
- Track version changelogs in [CHANGELOG.md](./CHANGELOG.md).
- Open an Issue or Discussion on the GitHub repository.
