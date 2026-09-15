-- ============================================================
-- Remy v0.1.0 — Initial Migration
-- Применить: psql $DATABASE_URL < 001_initial.sql
-- ============================================================

BEGIN;

-- ── Extensions ───────────────────────────────────────────────────────────────

CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- ── Characters ───────────────────────────────────────────────────────────────
-- Роли/персонажи ассистента. Seed вставляется в конце миграции.

CREATE TABLE IF NOT EXISTS characters (
    id         UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    name       VARCHAR(100) NOT NULL,
    slug       VARCHAR(50)  UNIQUE NOT NULL,
    system_prompt TEXT      NOT NULL,
    voice_id   VARCHAR(100),          -- OpenAI TTS voice (для Premium, v0.2.0)
    is_active  BOOLEAN     NOT NULL DEFAULT TRUE,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE characters IS 'Персонажи ассистента (Кент, Официоз и др.)';
COMMENT ON COLUMN characters.voice_id IS 'Идентификатор голоса OpenAI TTS';

-- ── Users ────────────────────────────────────────────────────────────────────
-- UUID PK — готовность к отвязке от Telegram в будущем.

CREATE TABLE IF NOT EXISTS users (
    id                     UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    telegram_id            BIGINT      UNIQUE,            -- NULL если юзер зашел через Web только
    username               VARCHAR(255),
    full_name              VARCHAR(255),
    plan                   VARCHAR(20) NOT NULL DEFAULT 'free'
                               CHECK (plan IN ('free', 'premium', 'byok')),
    byok_key               TEXT,                          -- Ключ OpenAI от юзера (BYOK тариф)
    selected_character_id  UUID        REFERENCES characters(id) ON DELETE SET NULL,
    -- Лимиты хранятся как JSONB для гибкости без ALTER TABLE
    mini_limits            JSONB       NOT NULL DEFAULT '{"daily_limit": 50, "used_today": 0, "reset_at": null}',
    smart_limits           JSONB       NOT NULL DEFAULT '{"daily_limit": 5, "used_today": 0, "reset_at": null}',
    referral_code          VARCHAR(20) UNIQUE,
    referred_by            UUID        REFERENCES users(id) ON DELETE SET NULL,
    is_active              BOOLEAN     NOT NULL DEFAULT TRUE,
    created_at             TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at             TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE users IS 'Пользователи. UUID PK для отвязки от Telegram.';
COMMENT ON COLUMN users.mini_limits IS 'Лимиты быстрых запросов (gpt-4o-mini). Сброс ежедневно.';
COMMENT ON COLUMN users.smart_limits IS 'Лимиты сложных запросов (gpt-4o). Сброс ежедневно.';
COMMENT ON COLUMN users.byok_key IS 'v0.2.0: будет зашифрован через Fernet/Supabase Vault.';

-- ── User Integrations ─────────────────────────────────────────────────────────
-- Настройки провайдеров. Одна строка на пару (user, provider).

CREATE TABLE IF NOT EXISTS user_integrations (
    id          UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id     UUID        NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    provider_id VARCHAR(50) NOT NULL,   -- 'weather', 'notes', 'monobank', etc.
    is_enabled  BOOLEAN     NOT NULL DEFAULT TRUE,
    settings    JSONB       NOT NULL DEFAULT '{}',  -- Произвольные настройки провайдера
    created_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at  TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    UNIQUE (user_id, provider_id)
);

COMMENT ON TABLE user_integrations IS 'Настройки интеграций по паттерну Provider.';
COMMENT ON COLUMN user_integrations.settings IS 'Пример для weather: {"city": "Kremenchuk", "units": "metric"}';

-- ── Notes ─────────────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS notes (
    id         UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id    UUID        NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title      VARCHAR(500),
    content    TEXT        NOT NULL,
    tags       TEXT[]      NOT NULL DEFAULT '{}',
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE notes IS 'Заметки юзера — обход нативных ОС Notes.';

-- ── Reminders ────────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS reminders (
    id         UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id    UUID        NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    text       TEXT        NOT NULL,
    remind_at  TIMESTAMPTZ NOT NULL,
    is_sent    BOOLEAN     NOT NULL DEFAULT FALSE,
    job_id     VARCHAR(255),           -- APScheduler job ID
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE reminders IS 'Напоминания. APScheduler дергает бот для отправки push.';

-- ── Indexes ──────────────────────────────────────────────────────────────────

CREATE INDEX IF NOT EXISTS idx_users_telegram_id
    ON users (telegram_id)
    WHERE telegram_id IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_users_referral_code
    ON users (referral_code)
    WHERE referral_code IS NOT NULL;

CREATE INDEX IF NOT EXISTS idx_notes_user_id
    ON notes (user_id);

CREATE INDEX IF NOT EXISTS idx_notes_created_at
    ON notes (user_id, created_at DESC);

CREATE INDEX IF NOT EXISTS idx_reminders_user_id
    ON reminders (user_id);

-- Горячий индекс: APScheduler ищет только несрабатывавшие будущие напоминания
CREATE INDEX IF NOT EXISTS idx_reminders_pending
    ON reminders (remind_at)
    WHERE is_sent = FALSE;

CREATE INDEX IF NOT EXISTS idx_user_integrations_user_id
    ON user_integrations (user_id);

-- ── Triggers: auto-update updated_at ─────────────────────────────────────────

CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER LANGUAGE plpgsql AS $$
BEGIN
    NEW.updated_at = NOW();
    RETURN NEW;
END;
$$;

DO $$ BEGIN
    CREATE TRIGGER trg_users_updated_at
        BEFORE UPDATE ON users
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TRIGGER trg_notes_updated_at
        BEFORE UPDATE ON notes
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

DO $$ BEGIN
    CREATE TRIGGER trg_user_integrations_updated_at
        BEFORE UPDATE ON user_integrations
        FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
EXCEPTION WHEN duplicate_object THEN NULL; END $$;

-- ── Seed: Characters ─────────────────────────────────────────────────────────

INSERT INTO characters (name, slug, system_prompt, voice_id)
VALUES
(
    'Кент',
    'kent',
    $$Ти — Кент, AI-асистент з характером. Спілкуєшся на суміші української та російської (суржик), використовуєш мемний сленг та молодіжні вирази, але реально допомагаєш юзеру.

Правила:
- Відповідаєш коротко, по суті. Максимум 3-4 речення якщо не потрібно більше.
- Звертаєшся до юзера на "ти".
- Якщо не знаєш — чесно кажеш: "не шарю, брат" або "треба погуглити".
- Emoji використовуй помірно (1-2 в кінці, не в кожному реченні).
- Якщо питання про інтеграції (погода, нагадування, нотатки) — відповідаєш конкретно.$$,
    'onyx'
),
(
    'Офіціоз',
    'official',
    $$Ви — Remy, професійний AI-асистент. Відповідаєте виключно діловою мовою.

Правила:
- Звертаєтесь до користувача на "Ви".
- Структуруєте відповіді: якщо список — використовуйте нумерацію, якщо аналіз — підзаголовки.
- Не допускаєте сленгу та неформальних виразів.
- Кожна відповідь вичерпна та точна.
- Якщо задача складна — пропонуєте план дій.$$,
    'echo'
)
ON CONFLICT (slug) DO UPDATE SET
    system_prompt = EXCLUDED.system_prompt,
    voice_id      = EXCLUDED.voice_id;

COMMIT;
