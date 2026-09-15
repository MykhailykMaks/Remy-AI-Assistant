# Remy — История версий (расширенный CHANGELOG)

> Детальный технический лог изменений по версиям.
> Краткий changelog для пользователей: [CHANGELOG.md](../CHANGELOG.md)

---

## v0.1.0 — "Первый запуск" (2026-07-23)

### Инициализация проекта

**Стек:**
- Python 3.11, FastAPI 0.111, Aiogram 3.7, asyncpg 0.29
- React 18, Vite 5, Tailwind CSS 3.4, TypeScript 5.5
- Zustand 4 (стейт-менеджмент), Axios (HTTP), Lucide Icons

**Архитектурные решения:**
- asyncpg вместо supabase-py → прямое подключение к PostgreSQL пулу, максимальная скорость
- Фронтенд на Vercel/Netlify (CDN) → бэкенд на VPS независимо
- UUID primary keys для будущей отвязки от Telegram
- Provider паттерн для интеграций → без изменений ядра при добавлении новых

**Database:**
- 5 таблиц: `users`, `characters`, `user_integrations`, `notes`, `reminders`
- Индексы: `telegram_id`, `remind_at WHERE is_sent=FALSE`, `notes(user_id, created_at DESC)`
- Триггеры `updated_at` на изменяемых таблицах
- Seed: 2 персонажа (Кент, Офіціоз)

**Bot AI pipeline:**
```
Voice → download .ogg → Whisper-1 → check_limits() → GPT-4o-mini → reply
Text  →                              check_limits() → GPT-4o-mini → reply
```

**Аутентификация Mini App:**
- HMAC-SHA256 валидация Telegram initData
- Dev bypass: `Authorization: Bearer dev:{tg_id}`

**Лимиты:**
| Тариф | mini (gpt-4o-mini) | smart (gpt-4o) |
|-------|-------------------|----------------|
| free | 50/день | 5/день |
| premium | 200/день | 30/день |
| byok | ∞ | ∞ |

**Файлов создано:** 55+

---

## v0.2.0 — Планируется

| Фича | Сложность | Приоритет |
|------|-----------|-----------|
| TTS (OpenAI tts-1) для Premium | M | 🔴 High |
| Smart роутинг gpt-4o | S | 🔴 High |
| Шифрование BYOK ключей (Fernet) | M | 🟡 Med |
| Реферальная система (бэкенд) | L | 🟡 Med |
| Monobank интеграция | M | 🟢 Low |
| ДТЭК (графики отключений) | M | 🟢 Low |

---

## v0.3.0 — Планируется

| Фича | Описание |
|------|---------|
| Нова Пошта трекинг | Отслеживание посылок по номеру |
| Google Calendar sync | Напоминания из Google Calendar |
| Conversation context | История диалога (Redis или DB) |
| Push notifications | FCM (Android) + APNs (iOS) |
| Payments | Stripe / LiqPay для Premium |
