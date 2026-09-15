"""
tools/weather.py — Погода через OpenWeatherMap.
"""
import logging
import httpx
from app.core.config import settings

logger = logging.getLogger(__name__)

WEATHER_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Отримати поточну погоду для міста",
            "parameters": {
                "type": "object",
                "properties": {
                    "city": {
                        "type": "string",
                        "description": "Назва міста (можна українською або англійською)",
                    }
                },
                "required": ["city"],
            },
        },
    }
]


async def execute_weather_tool(name: str, args: dict, user: dict) -> str:
    if name != "get_weather":
        return f"❓ Невідома weather-команда: {name}"

    city = args.get("city", settings.WEATHER_DEFAULT_CITY)
    api_key = settings.WEATHER_API_KEY

    if not api_key:
        return "❌ Weather API key не налаштовано"

    url = (
        f"https://api.openweathermap.org/data/2.5/weather"
        f"?q={city}&appid={api_key}&units=metric&lang=uk"
    )

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url)

        if resp.status_code == 404:
            return f"❌ Місто «{city}» не знайдено"
        if resp.status_code != 200:
            return f"❌ Помилка погодного сервісу ({resp.status_code})"

        data = resp.json()
        temp = data["main"]["temp"]
        feels = data["main"]["feels_like"]
        desc = data["weather"][0]["description"]
        humidity = data["main"]["humidity"]
        wind = data["wind"]["speed"]
        city_name = data["name"]

        return (
            f"🌤 **{city_name}**: {desc}\n"
            f"🌡 {temp:.0f}°C (відчувається як {feels:.0f}°C)\n"
            f"💧 Вологість: {humidity}% | 💨 Вітер: {wind} м/с"
        )

    except Exception as exc:
        logger.error("Weather API error: %s", exc)
        return "❌ Не вдалося отримати погоду"
