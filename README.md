# Remy

<img align="right" src="docs/images/remy-home.png" width="178" alt="Remy home screen in Ukrainian with a central microphone, keyboard shortcut and recent notes">

**A voice-first notebook and assistant for Telegram.** Capture a thought in chat, then find it again in a Mini App without scrolling through messages.

[Try the interface](#try-the-interface) · [Architecture](ARCHITECTURE.md) · [Roadmap](ROADMAP.md) · [Release notes](CHANGELOG.md)

### One thought, two ways in

On the way home, you remember you need batteries. Send a voice message or type **«Запиши: купити батарейки»** (“Write down: buy batteries”). Remy saves the note and sends a receipt. At the store, open **Нотатки** in the Mini App to find it.

Why have both? Telegram is already open when a thought comes up. A list works better when you need to find that thought three days later. The Mini App also has its own microphone for people who start there.

**My role** · I defined the capture and review flows, set priorities for the prototype and worked through the cost of AI requests. I used AI coding tools to turn those decisions into a testable build.

<br clear="both">

## Three product decisions

| Question | Decision in the prototype |
| --- | --- |
| Does saving a note need a language model? | An explicit typed note goes straight to the notes service after a balance check. Voice adds a transcription step. An empty note prompts a follow-up. |
| What if Telegram sends a message twice? | Remy uses the identity of the original Telegram message to look up its receipt. A delivery retry can return the same note without a second charge. Two separate messages with identical text are still two notes. |
| How do you make AI usage understandable? | A user sees a balance in **Neurons**. The service separately tracks daily token budgets for model groups. Audio can incur additional cost. |

## Try the interface

With Node.js and npm installed, run these commands from the repository root.

```sh
cd frontend
npm ci
npm run dev -- --host 127.0.0.1
```

Open [the local design preview](http://127.0.0.1:5173/?preview=design) in a narrow browser window. If Vite chooses another port, append `/?preview=design` to the address it prints. Open a sample note, try the keyboard and switch the assistant's speaking style in the profile.

The [preview adapter](frontend/src/api/designPreview.ts) uses sample data on localhost. It needs no bot token, database or AI key. A real transcription or Telegram delivery requires the backend.

## Current scope

**0.4.0-rc.1 · Test build.** The bot and Mini App accept voice and text. Replies default to text. The interface is in Ukrainian, and a focus of mobile testing is how transcription handles Ukrainian, Russian and mixed speech. The Android shortcut opens Telegram. Standalone access and billing are still on the [roadmap](ROADMAP.md).

The next test is simple. Starting on a phone's home screen, can someone save a thought, recognize the confirmation and find the exact note again? The [mobile checklist](docs/REMY_0_4_MOBILE_SMOKE.md) covers this on a device.

## Run the connected version

Set VITE_TELEGRAM_BOT_USERNAME in the frontend environment to the public username of your own bot. Rebuild to enable the chat shortcut and referral links. Keep the bot token on the server. To use a local development identity, explicitly set VITE_DEV_TG_ID in frontend/.env.local. The design preview needs neither setting.

For webhook mode, supply an independent WEBHOOK_SECRET and route /webhook/telegram to the backend. Restart the backend to register the URL. See the [deployment notes](backend/README.md#4-run-server).

1. Follow the [backend setup](backend/README.md) for Python, Telegram, OpenAI and PostgreSQL. Apply migrations **001 → 002 → 003** in order. Use a separate test bot and database.
2. For local development, set `VITE_API_URL=http://127.0.0.1:8000` in `frontend/.env.local`, restart Vite and open the app without the preview query.
3. Before hosting on Vercel, replace `https://api.example.invalid` in [the rewrites](frontend/vercel.json) and [the chat proxy](frontend/api/remy-chat.js) with the same trusted HTTPS API origin. Set the Mini App URL and allowed origins on the backend. Keep credentials on the server.

| Check | Where to run it | Command |
| --- | --- | --- |
| Type checking and production build | `frontend/` | `npm run build` |
| Backend tests with simulated model responses | `backend/` | `python -m unittest discover -s tests` |
| Two additional PostgreSQL checks in the same suite | `backend/` | Set [`REMY_TEST_PG_PORT`](backend/README.md#tests) to a disposable local server's port before running the suite. |

[React Mini App](frontend/src) · [FastAPI and aiogram](backend/app) · [Database migrations](backend/app/db/migrations) · [Test cases](backend/tests)
