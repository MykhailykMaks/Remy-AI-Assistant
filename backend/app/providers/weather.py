"""
WeatherProvider — интеграция с OpenWeatherMap API.
Дефолтный город: Кременчуг.
"""
import logging

import httpx

from app.core.config import settings
from app.providers.base import BaseProvider, register_provider

logger = logging.getLogger(__name__)

_OWM_BASE = "https://api.openweathermap.org/data/2.5"
_OWM_ICON_BASE = "https://openweathermap.org/img/wn"


class WeatherProvider(BaseProvider):
    provider_id = "weather"
    display_name = "Погода"
    description = "Актуальна погода та прогноз на тиждень"
    icon = "🌤"

    def get_default_settings(self) -> dict:
        return {
            "city": settings.WEATHER_DEFAULT_CITY,
            "units": "metric",  # metric | imperial
            "lang": "uk",       # Язык ответа
        }

    async def get_status(self, user_settings: dict) -> dict:
        """Получить текущую погоду — краткая сводка для Dashboard."""
        api_key = settings.WEATHER_API_KEY
        if not api_key:
            return {"is_connected": False, "summary": "API ключ не налаштовано", "error": "no_api_key"}

        city = user_settings.get("city") or settings.WEATHER_DEFAULT_CITY
        units = user_settings.get("units", "metric")
        lang = user_settings.get("lang", "uk")

        try:
            data = await _fetch_current(city, units, lang, api_key)
            temp = round(data["main"]["temp"])
            feels = round(data["main"]["feels_like"])
            desc = data["weather"][0]["description"].capitalize()
            unit_sym = "°C" if units == "metric" else "°F"

            summary = f"{desc}, {temp}{unit_sym} (відчувається {feels}{unit_sym})"
            return {
                "is_connected": True,
                "summary": summary,
                "data": {
                    "city": data.get("name", city),
                    "temp": temp,
                    "feels_like": feels,
                    "description": desc,
                    "humidity": data["main"]["humidity"],
                    "wind_speed": data.get("wind", {}).get("speed", 0),
                    "icon": data["weather"][0]["icon"],
                    "unit": unit_sym,
                },
                "error": None,
            }
        except Exception as exc:
            logger.error("WeatherProvider error: %s", exc)
            return {"is_connected": False, "summary": "Помилка отримання погоди", "error": str(exc)}

    async def execute(self, user_settings: dict, **kwargs) -> dict:
        """Полный ответ погоды (для запроса из чата бота)."""
        return await self.get_status(user_settings)


async def _fetch_current(city: str, units: str, lang: str, api_key: str) -> dict:
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{_OWM_BASE}/weather",
            params={
                "q": city,
                "appid": api_key,
                "units": units,
                "lang": lang,
            },
        )
    if resp.status_code != 200:
        raise RuntimeError(f"OpenWeatherMap API {resp.status_code}: {resp.text[:100]}")
    return resp.json()


# Регистрируем в реестре при импорте
register_provider(WeatherProvider())
