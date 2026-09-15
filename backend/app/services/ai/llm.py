"""
LLMService — роутинг запросов к OpenAI Chat Completions.

Модели:
- gpt-4o-mini: Быстрые запросы (Free / Premium mini_limits)
- gpt-4o:      Сложная аналитика (Premium / BYOK smart_limits) — v0.2.0
"""
import logging

import httpx

logger = logging.getLogger(__name__)

_CHAT_URL = "https://api.openai.com/v1/chat/completions"

# Дефолтные параметры генерации
_DEFAULT_TEMPERATURE = 0.75
_DEFAULT_MAX_TOKENS = 1024


class LLMService:
    @staticmethod
    async def chat(
        user_message: str,
        system_prompt: str,
        model: str = "gpt-4o-mini",
        api_key: str = "",
        temperature: float = _DEFAULT_TEMPERATURE,
        max_tokens: int = _DEFAULT_MAX_TOKENS,
        conversation_history: list[dict] | None = None,
    ) -> str:
        """
        Отправить сообщение в OpenAI Chat Completions и получить ответ.

        Args:
            user_message: Текст от пользователя
            system_prompt: Системный промпт персонажа
            model: OpenAI model ID
            api_key: API ключ (системный или BYOK)
            temperature: Температура генерации (0.0 — 2.0)
            max_tokens: Максимальное число токенов в ответе
            conversation_history: Предыдущие сообщения для контекста (опционально)

        Returns:
            Текст ответа LLM

        Raises:
            RuntimeError: При ошибке API
        """
        messages = [{"role": "system", "content": system_prompt}]

        # Подставляем историю разговора если есть (будет в v0.2.0)
        if conversation_history:
            messages.extend(conversation_history)

        messages.append({"role": "user", "content": user_message})

        payload = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }

        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                _CHAT_URL,
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
            )

        if response.status_code != 200:
            logger.error("LLM API error %d: %s", response.status_code, response.text[:200])
            raise RuntimeError(f"OpenAI API returned {response.status_code}")

        data = response.json()
        content = data["choices"][0]["message"]["content"].strip()

        usage = data.get("usage", {})
        logger.debug(
            "LLM [%s] prompt=%d completion=%d total=%d",
            model,
            usage.get("prompt_tokens", 0),
            usage.get("completion_tokens", 0),
            usage.get("total_tokens", 0),
        )

        return content

    @staticmethod
    def resolve_model(user: dict, request_type: str = "mini") -> str:
        """
        Выбрать модель по тарифу и типу запроса.

        request_type: 'mini' | 'smart'
        """
        plan = user.get("plan", "free")

        # В v0.1.0 все запросы — gpt-4o-mini (smart роутинг в v0.2.0)
        if request_type == "smart" and plan in ("premium", "byok"):
            return "gpt-4o"

        return "gpt-4o-mini"
