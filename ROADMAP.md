# Remy — Product & Engineering Roadmap

Updated **29 December 2026**. [Release history](./CHANGELOG.md) · [October code audit](./docs/PROJECT_AUDIT_2026-10-22.md)

Remy is a voice assistant for people in Ukraine who speak Ukrainian, Surzhyk, Russian, or a mix with local and IT slang. The first promise is simple: open Remy quickly, say what you want to remember, and trust that it was saved or will arrive on time.

Telegram chat is the daily workspace for voice and text. The Mini App is where users review notes and reminders, see their Neuron balance, and manage settings and integrations. Its primary button also records voice directly, so a user can start in either place.

- **Speech.** Accept mixed speech and slang without correcting users or asking them to switch languages. Ask a short follow-up when a time or intended action is ambiguous.
- **Quick access.** “Zero-Click” is the product name for fast entry. Test Telegram deep links, Android shortcuts, and iOS Shortcuts or Back Tap on supported devices, including any required permission steps.
- **Interface.** Keep one prominent microphone, the actual ⚡ balance, and a restrained green visual identity in light and dark mode. Put persona and custom name in Settings/Roles and BYOK in Premium. Preserve the three profiles, “Кент”, “Асистент”, and “Бро”, and let users choose the reply voice independently.
- **Trust.** Keep explicit notes and reminders separate from inferred personal memory. Users should control what Remy remembers and whether it sends proactive messages. Neurons should show what was charged, while Remy tracks its actual provider costs separately.

## How we got here

| Version | What it established |
|---|---|
| **v0.1 — Foundation** | Product plan, design direction, architecture, database, and backend service |
| **v0.2 — Product foundations** | Persona profiles, Mini App UI/UX, API and voice plumbing, plus the Neuron model for classifying requests, pricing them, and calculating usage |
| **v0.3 — Reliable Core** | Open Remy from the phone’s home screen and make a basic Telegram request work from start to finish |

The [October code audit](./docs/PROJECT_AUDIT_2026-10-22.md) records what was verified and what needs repair. The v0.1 and v0.2 labels describe historical development stages. The targets below define scope, with dates left open.

## v0.3 — Reliable Core

**Goal.** Open Remy’s Telegram chat from the phone’s home screen, send text or a voice message, and get a useful, truthful result. Start with the Telegram bot as the first end-to-end surface. Use the existing note tool as the first real action because the saved result is easy to verify.

| Try it on your phone | Expected result |
|---|---|
| Add Remy to the home screen and tap it | The shortcut or widget opens the Remy bot chat directly. From there, send a text or voice request |
| Type “Поясни коротко, що таке кеш” | Remy sends a relevant text answer |
| Say “Поясни коротко, що таке кеш” | Remy transcribes the recording and answers the actual question |
| Say or type “Запиши: купити батарейки” | Remy saves one note for the requesting user and confirms it after the write succeeds |
| Send audio Remy cannot read, or hit a provider or storage failure | Remy says what failed and offers a retry where appropriate. It never confirms a write that failed |

**Work in this order.**

1. Trace the existing text path from Telegram through the backend and model to the reply. Get one ordinary request working in a private test setup.
2. Bring voice into the same request path after transcription. Cover unusable audio, provider errors, and the clarification path for ambiguous requests.
3. Connect the note tool to that path and verify persistence under the correct account. Fix only the blockers needed for these scenarios, including any legacy gate that rejects an otherwise valid request or charges it twice.
4. Reproduce the existing home-screen setup failure. On Android and iOS, try Telegram’s chat shortcut or widget first. If Remy cannot be selected, test a shortcut using the bot’s plain Telegram link. On iOS, try Shortcuts and Add to Home Screen. On Android, a browser-created shortcut is a candidate if it hands the link off to the Remy chat. Document the working setup for each supported platform. [Telegram home-screen widgets](https://telegram.org/blog/autodelete-inv2#home-screen-widgets) · [Telegram bot links](https://core.telegram.org/bots/features#deep-linking) · [Apple Shortcuts](https://support.apple.com/guide/shortcuts/apd735880972/ios) · [Android Chrome shortcuts](https://support.google.com/chrome/answer/15085120?co=GENIE.Platform%3DAndroid&hl=en)
5. Repeat the smoke checks with a real test bot and database. On a supported Android phone and iPhone, create the home-screen entry, launch it with Telegram closed and in the background, and send a request. Record the device, OS, Telegram version, and which setup worked.

**Ready when** at least one home-screen setup on each supported platform opens Remy’s chat directly, ordinary text and voice requests both produce useful replies, note creation produces a verifiable database record, and controlled failures produce honest feedback. The first check is a private end-to-end demonstration. The wider beta has additional security, budget, and operational checks below.

## v0.4 — Voice & Access Beta

**Current scope · 0.4.0-rc.1.** Open Remy from a phone shortcut, ask one question by voice or keyboard and get a natural written answer. Keep the approved visual design. Leave speech synthesis off. [Mobile checks](./docs/REMY_0_4_MOBILE_SMOKE.md)

- Test the Android chat launcher and Telegram's own Mini App shortcut separately. Record cold and warm launch time, tap count and permission prompts. The launcher hands off to Telegram. Direct Mini App links require the bot owner's Main Mini App configuration.
- Try “шо такое кеш”, “чому телефон гальмує?” and a follow-up asking for details in each role. Кент follows the speaker's language, Асистент uses formal Ukrainian and Бро uses conversational Surzhyk. Check changes of role within a conversation.
- Route ordinary questions to GPT-5.4 mini in one completion and reserve GPT-5.4 for complex work. Keep the configured BYOK policy and quota fallback. Explicit “Запиши: …” notes bypass generation.
- Verify recording, cancellation, denied permissions, interrupted requests and note persistence. Measure time from send or stop to the visible reply.

**Ready when** the shortcut, voice, keyboard and note checks pass on a physical Android device and the test API remains reachable through repeated launches.

### Deferred until after the single-request test

Before inviting external users, verify Mini App authorization and session expiry, remove webhook secrets from URLs and logs, protect BYOK keys or disable BYOK, and enforce a shared usage budget under concurrent text and voice requests. Cover startup, migrations, and basic lint in the release checks. Keep unfinished tools and inferred memory disabled in the beta.

- Extend the note flow to the Mini App. Verify reminder creation, cancellation, timezone handling, delivery after restart, and prevention of duplicate sends. Add the local calendar migration and safe tool input handling before offering calendar actions.

- Measure launch-to-record time and tap count on the home-screen paths verified in v0.3. Verify the big microphone starts recording, shows recording and upload state, and supports cancel and retry.
- Verify permission denial and recovery, returning from the background, session expiry, interrupted uploads, and chat history recovery across reloads. A partially failed API request should leave a clear, actionable error.
- Use a fixed set of Ukrainian, Surzhyk, mixed-language, and IT-slang examples to check transcription and the resulting action separately. Include names, relative times, and requests that should produce a clarification.
- Finish the main-screen and navigation details needed for those journeys. Show available and spent ⚡ correctly. Keep persona settings in Settings/Roles and BYOK in Premium. Independent voice selection can follow the basic recording and task flow.
- Record task completion, common failures, and whether participants come back to use notes or reminders. Use these observations to choose what to improve next.

**Wider beta gate.** The note and reminder flows pass on the supported Android and iOS device setups, including recording in the Mini App, and pilot users can repeat those flows on their own. Record the baseline for task success and latency.

**Standalone PWA is a separate release decision.** Offer it as an independent client once there is a production login tied to the same account and tests cover installation icons, asset updates, and offline behaviour. An unsent task must never look saved. A mascot can be explored separately after the voice experience works.

## What follows the voice beta

The version numbers below are planning labels. Each milestone has a reason to start. Their order can change based on beta results.

| Target | Start when | Deliver and verify |
|---|---|---|
| **v0.5 — Personal Assistant Beta** | Users complete the core tasks repeatedly and ask for help that carries over between sessions | Verify the local calendar before using it in briefings. Fix JSONB memory storage and normalize existing values before enabling it for eligible plans. Add controls to enable, inspect, correct, forget, and clear facts. Pilot an optional Telegram morning briefing from weather and local events, with time, timezone, quiet hours, and an off switch. Confirm that opted-out users receive no further briefings |
| **v0.6 — Paid Beta** | Repeat use and observed costs support a specific offer | Agree on Free/Plus/Pro/BYOK and map existing Premium accounts. Validate the historical 1/5/25 Neuron charges, +10 TTS surcharge, and daily allowances before publishing prices or quotas. Choose one supported payment path, test payment through entitlement and cancellation/refund, and show understandable spend history. Treat BYOK as a way to shift provider charges while accounting for Remy's operating costs |
| **v0.7 — Integration Pilot** | Users identify a recurring task and the team verifies a provider’s access, data quality, and operating cost | Start with one complete flow from connect to voice result and disconnect. Prefer read-only access for the pilot. Consider Nova Poshta tracking, Monobank, DTEK, or one external calendar based on demand. An optional arrival alert uses the same delivery and opt-out rules as core reminders. Review actual usage and failure rates before adding another provider |

Reflection, model routing, and audio processing should earn their latency and cost on the fixed set of scenarios. Referral rewards follow reliable accounting and duplicate-message prevention. Two-way calendar sync, Web Push, more payment channels, native clients, team features, self-hosted models, and wider language support can be revisited when there is evidence of demand and capacity.

## v1.0 — Stable Public Release

The public release is ready when Telegram and the Mini App support daily use, with an independent PWA included if it meets its access and reliability criteria. Paid access and providers enter the release if their pilots meet their own criteria.

- Publish supported devices and record task success and measured p50/p95 latency for text, voice, and actions. Set the release targets after collecting the beta baseline.
- Verify delivery and cancellation after restart, account and credential deletion, deployment and migrations, backup recovery, and rollback. Document who handles support and incidents.
- Track duplicate sends, provider failures, spend, and repeat usage over a defined period. Resolve failures that compromise identity, saved data, delivery, or usage budgets before launch.

Update this roadmap after each beta round using the observed task results, reliability, and cost. Keep implementation history and evidence in the changelog and audit so the roadmap stays focused on decisions about what ships next.
