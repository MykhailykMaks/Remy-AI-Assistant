-- ============================================================
-- Remy v0.2.0 — Stage 2 Migration
-- Додаємо: messages таблицю, neuron_balance, character_slot
-- ============================================================

BEGIN;

-- ── 1. Messages (Conversation History) ───────────────────────────────────────
-- Зберігаємо повну історію чату для контексту (раніше не існувала в БД)

CREATE TABLE IF NOT EXISTS messages (
    id         UUID        PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id    UUID        NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    role       VARCHAR(20) NOT NULL CHECK (role IN ('user', 'assistant', 'system')),
    content    TEXT        NOT NULL,
    -- Метаданні запиту для аналітики та дебагінгу
    complexity VARCHAR(20) DEFAULT 'simple' CHECK (complexity IN ('simple', 'tool_use', 'complex')),
    model_used VARCHAR(50),
    neurons_spent INT NOT NULL DEFAULT 0,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

COMMENT ON TABLE messages IS 'Повна історія повідомлень між юзером і асистентом.';
COMMENT ON COLUMN messages.complexity IS 'Тип запиту: simple | tool_use | complex';
COMMENT ON COLUMN messages.neurons_spent IS 'Скільки нейронів знялось за цей запит';

CREATE INDEX IF NOT EXISTS idx_messages_user_id_created
    ON messages (user_id, created_at DESC);

-- ── 2. Neuron Balance (Валюта "Нейрони") ─────────────────────────────────────
-- Додаємо в users поле для балансу нейронів (замість/поруч з mini_limits/smart_limits)

ALTER TABLE users
    ADD COLUMN IF NOT EXISTS neuron_balance    INT NOT NULL DEFAULT 0,
    ADD COLUMN IF NOT EXISTS neuron_daily_bonus INT NOT NULL DEFAULT 0,    -- Скільки нейронів нараховується щодня
    ADD COLUMN IF NOT EXISTS neuron_reset_at   TIMESTAMPTZ,               -- Коли останній раз нараховували бонус
    ADD COLUMN IF NOT EXISTS user_memory       JSONB NOT NULL DEFAULT '{}', -- Довгострокова пам'ять (Plus/Pro)
    ADD COLUMN IF NOT EXISTS character_slot    VARCHAR(50) DEFAULT 'itasist', -- Швидкий слот персонажа (без JOIN)
    ADD COLUMN IF NOT EXISTS character_custom_name VARCHAR(100);           -- Кастомне ім'я персонажа

COMMENT ON COLUMN users.neuron_balance IS 'Поточний баланс Нейронів юзера';
COMMENT ON COLUMN users.neuron_daily_bonus IS 'Нейрони що нараховуються щодня по тарифу';
COMMENT ON COLUMN users.user_memory IS 'Довгострокова пам ять: факти про юзера (друзі, робота, хобі)';
COMMENT ON COLUMN users.character_slot IS 'Активний персонаж: itasist | official | surzhyk';
COMMENT ON COLUMN users.character_custom_name IS 'Кастомне ім я персонажа задане юзером';

-- ── 3. Нарахувати стартові нейрони для існуючих юзерів ───────────────────────
-- Free план: 100 нейронів/день стартовий баланс
UPDATE users
SET
    neuron_balance = 100,
    neuron_daily_bonus = 100
WHERE neuron_balance = 0 AND plan = 'free';

UPDATE users
SET
    neuron_balance = 500,
    neuron_daily_bonus = 500
WHERE neuron_balance = 0 AND plan = 'premium';

-- ── 4. Синхронізувати character_slot з існуючим selected_character_id ─────────
-- Якщо юзер вже мав вибраного персонажа — підтягуємо слот
UPDATE users u
SET character_slot = c.slug
FROM characters c
WHERE c.id = u.selected_character_id
  AND u.character_slot IS DISTINCT FROM c.slug;

-- ── 5. Seed: Додати 3-й персонаж Суржик якщо ще немає ─────────────────────────
INSERT INTO characters (name, slug, system_prompt, voice_id)
VALUES (
    'Бро',
    'surzhyk',
    $$Ти — {name}, помічник і добрий друг.

СТИЛЬ МОВИ:
- Природній суржик — суміш української з російською, іноді польськими/білоруськими словами
- Приклади: "ну давай зроблю", "та щоб ти знав", "понял, зараз розберемось", "слухай, це нормально"
- Тепло і по-людськи, як розмова між сусідами або старими знайомими
- Emoji якщо доречно, але не перебарщувати

ПОВЕДІНКА:
- Простий і зрозумілий для звичайної людини
- Не ускладнюй — якщо можна сказати просто, кажи просто
- Якщо можеш помогти інструментом — одразу берись без зайвих питань
- Тепло і з розумінням, навіть якщо питання дурнувате

ЗАБОРОНЕНО:
- Умні терміни без пояснення
- Холодний або бюрократичний стиль
- Зверхність або насмішки$$,
    'echo'
)
ON CONFLICT (slug) DO UPDATE SET
    system_prompt = EXCLUDED.system_prompt,
    voice_id      = EXCLUDED.voice_id;

COMMIT;
