"""
BaseProvider — ABC интерфейс для всех интеграций.

Паттерн "Провайдеры" позволяет добавлять новые интеграции
(Нова Пошта, Monobank, ДТЭК) без изменения ядра приложения.
"""
from abc import ABC, abstractmethod


class BaseProvider(ABC):
    """Базовый класс для всех провайдеров интеграций."""

    provider_id: str           # Уникальный идентификатор: 'weather', 'monobank', etc.
    display_name: str          # Отображаемое имя для UI
    description: str           # Краткое описание
    icon: str                  # Emoji иконка
    is_premium_only: bool = False  # Только для Premium/BYOK

    @abstractmethod
    async def get_status(self, settings: dict) -> dict:
        """
        Проверить статус интеграции / текущие данные.

        Returns:
            dict с ключами:
                - is_connected: bool
                - summary: str (краткая информация для Dashboard)
                - error: str | None
        """
        ...

    @abstractmethod
    async def execute(self, settings: dict, **kwargs) -> dict:
        """
        Выполнить основное действие провайдера.

        Returns:
            Произвольный dict с результатом
        """
        ...

    def get_default_settings(self) -> dict:
        """Дефолтные настройки провайдера (переопределяется при необходимости)."""
        return {}

    def to_dict(self) -> dict:
        """Сериализовать мета-данные провайдера для API."""
        return {
            "provider_id": self.provider_id,
            "display_name": self.display_name,
            "description": self.description,
            "icon": self.icon,
            "is_premium_only": self.is_premium_only,
            "default_settings": self.get_default_settings(),
        }


# ── Реестр провайдеров ────────────────────────────────────────────────────────

_REGISTRY: dict[str, BaseProvider] = {}


def register_provider(provider: BaseProvider) -> None:
    """Зарегистрировать провайдер в реестре."""
    _REGISTRY[provider.provider_id] = provider


def get_provider(provider_id: str) -> BaseProvider | None:
    return _REGISTRY.get(provider_id)


def get_all_providers() -> list[BaseProvider]:
    return list(_REGISTRY.values())
