# CHANGELOG — Remy AI Assistant

> Версионирование в стиле патчноутов игры. Каждая версия — это конкретный набор фич и изменений.

---

## [v0.1.0] — 2026-07-23 — "Первый запуск"

### 🚀 Что добавили

**Backend (FastAPI + Aiogram 3.x)**
- Инициализирован проект на Python 3.11 с FastAPI и Aiogram 3.x
- Настроен двойной режим работы бота: `polling` (dev) / `webhook` (production)
- Реализован `UserMiddleware` — авто-регистрация пользователей при первом контакте с ботом
- Хэндлер `/start` с инлайн-кнопкой открытия Mini App через `web_app`
- Хэндлер голосовых сообщений: pipeline `Telegram audio → Whisper STT → GPT-4o-mini → ответ в чат`
- Хэндлер текстовых сообщений: pipeline `text → GPT-4o-mini → ответ в чат`
- Rate-limit проверка лимитов (mini/smart) перед каждым AI-запросом
- APScheduler для отправки напоминаний в фоне

**AI Engine**
- `WhisperService` — транскрипция аудио через OpenAI Whisper API (`whisper-1`)
- `LLMService` — роутинг между `gpt-4o-mini` (Free/Premium) и `gpt-4o` (Smart)
- Поддержка BYOK (Bring Your Own Key) — юзер передаёт свой ключ, используется вместо системного
- `TTSService` — заглушка для Premium голосовых ответов (v0.2.0+)

**База данных (asyncpg + PostgreSQL/Supabase)**
- SQL-миграция `001_initial.sql` — 5 таблиц: `users`, `characters`, `user_integrations`, `notes`, `reminders`
- Seed: персонажи "Кент" (суржик/мем) и "Официоз" (деловой стиль)
- UUID primary keys везде — готовность к отвязке от Telegram
- Триггеры `updated_at`, индексы на горячие столбцы

**REST API (v1)**
- `GET /api/v1/users/me` — данные и лимиты текущего юзера
- `PATCH /api/v1/users/me` — смена персонажа, ввод BYOK-ключа
- `GET/POST/DELETE /api/v1/notes` — CRUD заметок
- `GET/POST/DELETE /api/v1/reminders` — CRUD напоминаний
- `GET /api/v1/integrations` — список провайдеров + статус
- `PUT /api/v1/integrations/{provider_id}` — сохранить настройки провайдера
- Аутентификация через Telegram `initData` (HMAC-SHA256 validation)

**Providers (паттерн)**
- `BaseProvider` ABC — интерфейс для всех интеграций
- `WeatherProvider` — OpenWeatherMap API, дефолт город: Кременчуг
- `NotesProvider` — системный провайдер для внутренних заметок

**Frontend (React + Vite + Tailwind)**
- 5 табов: Чек (Dashboard), Связи (Integrations), Главная (Main), Прем (Premium), Роли (Settings)
- `MainTab` — анимированная кнопка микрофона, прогресс-бары лимитов, реферальная ссылка
- `DashboardTab` — лента активных напоминаний, заметок, данных из интеграций
- `IntegrationsTab` — модульный хаб провайдеров с тоглами
- `PremiumTab` — карточки тарифов (Free / Premium / BYOK)
- `RolesTab` — переключение персонажей, поле для BYOK ключа
- `useTelegram` hook — обёртка над Telegram WebApp SDK
- Zustand store для глобального стейта
- Axios клиент с auto-inject `initData` в хедер

**DevOps**
- `Dockerfile` для backend (multi-stage build)
- `.env.example` с полным списком переменных

### 🐛 Известные ограничения v0.1.0
- TTS (голосовые ответы) — заглушка, не реализована (v0.2.0)
- Smart-лимиты (gpt-4o) заложены в БД, но роутинг на v0.2.0
- Реферальная система — UI готов, бэкенд на v0.2.0
- BYOK ключ хранится в plaintext (v0.2.0 — шифрование через Fernet)
- Интеграции Нова Пошта, Monobank — шаблон провайдера готов, реализация на v0.3.0+

---

## [v0.2.0] — 2026-08-03 — "Персонажі, Інструменти та PWA"

### 🚀 Що додали

**Frontend (React + Vite + Tailwind)**
- **PWA (Progressive Web App)**: додано `manifest.json` та `sw.js` для встановлення Mini App на екран телефону (iOS/Android) та Desktop.
- **Модалки**:
  - `CharacterPicker.tsx` — вибір 1 з 3 слотів персонажів з можливістю вказати власне ім'я.
  - `AddToHomeScreen.tsx` — покрокова інструкція по встановленню PWA для кожної ОС.
- **Новий Dashboard (`MainTab`)**: перероблено під grid-дизайн. Додано показ використаних лімітів, обраного персонажа, кнопку "На екран" та велику кнопку мікрофона.
- **Вкладка Тарифів (`PremiumTab`)**: оновлено дизайн, додано детальні картки для Free, Premium та BYOK планів із функціями та обмеженнями.
- **Демо-режим (Офлайн)**: graceful fallback у `useUser.ts` — якщо бекенд лежить, підставляються мокові дані, щоб юзер міг взаємодіяти з інтерфейсом.

**Backend (FastAPI + AI)**
- **AI Engine (`ai_service.py`)**: 
  - Повноцінний цикл спілкування з підтримкою *Function Calling* та контексту (10/50/100 повідомлень).
  - Підтримка TTS (голосові відповіді через `tts-1`) для користувачів Premium/BYOK.
- **Персонажі (`characters.py`)**:
  - Три унікальні слоти: *itasist* (Айтішник, сленг), *official* (Офіційний, чиста літературна), *surzhyk* (Суржик, простий як сусід).
- **AI Tools (Інструменти)**:
  - `notes.py`: створення, читання та видалення нотаток.
  - `reminders.py`: встановлення нагадувань на точний час (інтегровано з APScheduler).
  - `weather.py`: отримання погоди через OpenWeatherMap.
  - `calendar.py`: створення подій календаря.
  - `alarm.py`: встановлення будильників (через систему нагадувань).
- Переписано `text.py` та `voice.py` хендлери для роботи з новим AI Service.

### 🐛 Відомі обмеження v0.2.0
- Реферальна система — UI готовий, бэкенд нарахування бонусів у процесі.
- Шифрування BYOK ключа (Fernet / Supabase Vault) у процесі.

## [v0.3.0] — *Запланировано*

- [ ] Нова Пошта трекинг посылок
- [ ] Google Calendar синхронизация
- [ ] Мультиязычность (UA / RU / Суржик авто-детект)
- [ ] Push-уведомления через FCM (Android) + APNs (iOS)
