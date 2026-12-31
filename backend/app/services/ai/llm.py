"""One budgeted transport for all text-only Chat Completions requests."""
import asyncio
import logging
from dataclasses import replace

import httpx

from app.core import openai_config as config
from app.core.config import settings
from app.services.ai import quota
from app.services.ai.quota import ProviderError, RateLimited

logger = logging.getLogger(__name__)
_CHAT_URL = "https://api.openai.com/v1/chat/completions"


# The server owns the pool. Credentials belong only to individual requests.
_client: httpx.AsyncClient | None = None


def start_client() -> None:
    global _client
    _client = httpx.AsyncClient(limits=httpx.Limits(keepalive_expiry=30))


async def close_client() -> None:
    global _client
    if _client is not None:
        await _client.aclose()
        _client = None


async def post(url: str, api_key: str, timeout: float, **kwargs) -> httpx.Response:
    # No automatic retries. A timeout may already have incurred usage.
    try:
        async with asyncio.timeout(timeout):
            headers = {"Authorization": f"Bearer {api_key}"}
            limits = httpx.Timeout(timeout, connect=5)
            if _client is not None:
                return await _client.post(url, headers=headers, timeout=limits, **kwargs)
            # Standalone jobs run without the FastAPI lifespan.
            async with httpx.AsyncClient(timeout=limits) as client:
                return await client.post(url, headers=headers, **kwargs)
    except (TimeoutError, httpx.TimeoutException):
        raise ProviderError("Час очікування OpenAI вичерпано. Спробуй пізніше.") from None
    except Exception:
        raise ProviderError("Не вдалося з’єднатися з OpenAI.") from None


def check_status(response: httpx.Response) -> None:
    if response.status_code == 200:
        return
    logger.warning("OpenAI HTTP %d", response.status_code)
    if response.status_code == 429:
        raise RateLimited("OpenAI тимчасово обмежує запити. Спробуй пізніше.")
    raise ProviderError("Сервіс OpenAI зараз недоступний.")


async def complete(messages: list[dict], model: str, api_key: str, profile: config.Generation,
                   *, tools: list[dict] | None = None) -> tuple[dict, str]:
    if profile.max_completion_tokens <= 0 or any(
        not isinstance(m.get("content"), (str, type(None))) for m in messages
    ):
        raise ProviderError("Некоректний формат текстового запиту.")
    payload = {
        "model": model,
        "messages": messages,
        "reasoning_effort": profile.reasoning_effort,
        "max_completion_tokens": profile.max_completion_tokens,
    }
    if profile.reasoning_effort == "none" and profile.temperature is not None:
        payload["temperature"] = profile.temperature
    if tools:
        payload.update(tools=tools, tool_choice="auto")

    selected, hold = await quota.reserve(model, quota.estimate(payload), api_key)
    payload["model"] = selected
    response = await post(_CHAT_URL, api_key, profile.timeout, json=payload)
    if response.status_code in (400, 401, 403, 404, 422, 429):
        await quota.settle(hold, 0)  # Rejected before generation.
    check_status(response)
    try:
        data = response.json()
        usage = data.get("usage") or {}
        total = usage.get("total_tokens") if isinstance(usage, dict) else None
        if type(total) is int and total > 0:
            await quota.settle(hold, total)
        elif hold:
            logger.warning("Missing OpenAI usage. Keeping %s reservation", hold.tier)
        choice = data["choices"][0]
        message = choice["message"]
        if not isinstance(message, dict):
            raise ValueError()
        if choice.get("finish_reason") == "tool_calls":
            calls = message.get("tool_calls")
            if not tools or not isinstance(calls, list) or not calls:
                raise ValueError()
            for call in calls:
                if not (isinstance(call["id"], str) and isinstance(call["function"]["name"], str)
                        and isinstance(call["function"].get("arguments", "{}"), str)):
                    raise ValueError()
        if choice.get("finish_reason") in ("length", "content_filter"):
            raise ProviderError("OpenAI не завершив відповідь. Спробуй скоротити запит.")
        return choice, selected
    except (KeyError, TypeError, ValueError, AttributeError, IndexError):
        raise ProviderError("Некоректна відповідь OpenAI.") from None


def reply_text(choice: dict) -> str:
    text = choice["message"].get("content")
    if not isinstance(text, str) or not text.strip():
        raise ProviderError("OpenAI returned an empty reply")
    return text.strip()


class LLMService:
    """Compatibility adapter for callers outside AIService."""

    @staticmethod
    async def chat(
        user_message: str,
        system_prompt: str,
        model: str = config.JUNIOR_MODEL,
        api_key: str = "",
        temperature: float = config.LEGACY_CHAT.temperature,
        max_tokens: int = config.LEGACY_CHAT.max_completion_tokens,
        conversation_history: list[dict] | None = None,
    ) -> str:
        messages = [
            {"role": "system", "content": system_prompt},
            *(conversation_history or []),
            {"role": "user", "content": user_message},
        ]
        profile = replace(config.LEGACY_CHAT, temperature=temperature, max_completion_tokens=max_tokens)
        choice, _ = await complete(messages, model, api_key or settings.OPENAI_API_KEY, profile)
        return reply_text(choice)

    @staticmethod
    def resolve_model(user: dict, request_type: str = "mini") -> str:
        if request_type == "smart" and user.get("plan") in ("premium", "byok"):
            return config.SENIOR_MODEL
        return config.JUNIOR_MODEL
