"""
complexity_classifier.py — Визначення складності запиту юзера.

Результати:
  "simple"   → звичайна бесіда, прості питання
  "tool_use" → потрібен інструмент (погода, нотатки, календар, нагадування, будильник)
  "complex"  → глибока аналітика, написання великих текстів, порівняння, дослідження

Класифікація відбувається ЛОКАЛЬНО (без API) за допомогою ключових слів.
Це безкоштовно і миттєво (< 1ms).
Fallback: якщо нічого не підходить → "simple"
"""

import re

# Ключові слова що вказують на використання інструментів
_TOOL_PATTERNS = [
    # Погода
    r"\b(погод[аиу]|температур[аи]|дощ|сніг|вітер|weather|хмарно|сонячно|прогноз)\b",
    # Нотатки
    r"\b(запиш[и]?|нотатк[аи]|нагадай|замітк[аи]|збереж[и]?|запам[\'']ятай)\b",
    # Нагадування
    r"\b(нагадування|нагадай|remind|нагад[аи]|не забудь)\b",
    # Будильник
    r"\b(будильник|поставь|встановь|alarm|прокинути|розбуди)\b",
    # Час / дата
    r"\b(о котрій|о скільки|коли|розклад|план[и]?|календар)\b",
    r"\b(через \d+|о \d+:\d+|завтра|сьогодні|в понеділок|у вівторок|в середу|в четвер|в п[\'']ятницю|в суботу|в неділю)\b",
]

# Ключові слова що вказують на складний аналіз
_COMPLEX_PATTERNS = [
    # Аналіз
    r"\b(проаналізуй|аналіз[уй]?|порівняй|дослід[и]?|оціни|рецензія)\b",
    # Генерація великих текстів
    r"\b(напиш[и]? (статт|есе|реферат|звіт|план|текст|лист|резюме|бізнес-план))\b",
    r"\b(склади (план|текст|звіт|список|стратегію))\b",
    # Пояснення складних тем
    r"\b(поясни детально|розкажи про|що таке|як працює|чому|в чому різниця)\b",
    r"\b(explain|analyze|compare|research|summarize|translate)\b",
    # Код
    r"\b(напиш[и]? код|зроби (скрипт|функцію|клас)|debug|debugg[ui]|виправ помилку в коді)\b",
    # Обсяг
    r"\b(детально|докладно|розгорнуто|повністю|комплексно|всебічно)\b",
]

# Мінімальна довжина для complex (якщо запит дуже довгий — скоріш за все складний)
_COMPLEX_MIN_LENGTH = 200


def classify_complexity(text: str) -> str:
    """
    Класифікувати складність запиту юзера.

    Returns:
        "simple" | "tool_use" | "complex"
    """
    text_lower = text.lower().strip()

    # 1. Перевіряємо на complex (пріоритет вищий ніж tool_use)
    for pattern in _COMPLEX_PATTERNS:
        if re.search(pattern, text_lower, re.IGNORECASE | re.UNICODE):
            return "complex"

    # Довгий текст → complex
    if len(text) >= _COMPLEX_MIN_LENGTH:
        return "complex"

    # 2. Перевіряємо на tool_use
    for pattern in _TOOL_PATTERNS:
        if re.search(pattern, text_lower, re.IGNORECASE | re.UNICODE):
            return "tool_use"

    # 3. Default → simple
    return "simple"


# Маппінг складності на модель OpenAI
MODEL_BY_COMPLEXITY = {
    "simple":   "gpt-4o-mini",
    "tool_use": "gpt-4o-mini",   # Mini справляється з tools
    "complex":  "gpt-4o",        # Важка аналітика → повна модель
}


def get_model(complexity: str, user_plan: str, byok_key: str | None = None) -> str:
    """
    Вибрати модель з урахуванням складності запиту та тарифу юзера.

    - BYOK: завжди gpt-4o (юзер платить сам)
    - Free: може отримати complex але тільки якщо є нейрони
    - Plus/Pro: повний доступ до всіх моделей
    """
    if user_plan == "byok" and byok_key:
        return "gpt-4o"  # BYOK — завжди найкраще
    return MODEL_BY_COMPLEXITY.get(complexity, "gpt-4o-mini")
