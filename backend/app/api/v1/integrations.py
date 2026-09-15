"""
GET  /api/v1/integrations        — список провайдеров + статус юзера
PUT  /api/v1/integrations/{id}   — сохранить настройки провайдера
"""
import json
import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.api.v1.auth import get_current_user
from app.core import database as db
from app.providers.base import get_all_providers, get_provider

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/integrations", tags=["integrations"])


class UpdateIntegrationRequest(BaseModel):
    is_enabled: bool = True
    settings: dict = {}


@router.get("")
async def list_integrations(user: dict = Depends(get_current_user)) -> list[dict]:
    """
    Вернуть список всех зарегистрированных провайдеров с текущим статусом юзера.
    """
    providers = get_all_providers()
    user_id = user["id"]

    # Загружаем все интеграции юзера одним запросом
    rows = await db.fetch(
        "SELECT provider_id, is_enabled, settings FROM user_integrations WHERE user_id = $1",
        user_id,
    )
    user_integrations = {r["provider_id"]: dict(r) for r in rows}

    result = []
    for provider in providers:
        user_int = user_integrations.get(provider.provider_id, {})
        is_enabled = user_int.get("is_enabled", False)
        user_settings = user_int.get("settings") or {}
        if isinstance(user_settings, str):
            user_settings = json.loads(user_settings)

        # Для системных провайдеров (notes) — всегда включен
        if provider.provider_id == "notes":
            is_enabled = True

        status_data = {}
        if is_enabled:
            try:
                status_result = await provider.get_status(
                    {**provider.get_default_settings(), **user_settings, "user_id": user_id}
                )
                status_data = status_result
            except Exception as exc:
                logger.warning("Provider %s status error: %s", provider.provider_id, exc)
                status_data = {"is_connected": False, "error": str(exc)}

        result.append({
            **provider.to_dict(),
            "is_enabled": is_enabled,
            "user_settings": {**provider.get_default_settings(), **user_settings},
            "status": status_data,
        })

    return result


@router.put("/{provider_id}")
async def update_integration(
    provider_id: str,
    body: UpdateIntegrationRequest,
    user: dict = Depends(get_current_user),
) -> dict:
    """Сохранить настройки провайдера для юзера (upsert)."""
    provider = get_provider(provider_id)
    if not provider:
        raise HTTPException(status_code=404, detail=f"Provider '{provider_id}' not found")

    user_id = user["id"]

    row = await db.fetchrow(
        """
        INSERT INTO user_integrations (user_id, provider_id, is_enabled, settings)
        VALUES ($1, $2, $3, $4::jsonb)
        ON CONFLICT (user_id, provider_id) DO UPDATE SET
            is_enabled = EXCLUDED.is_enabled,
            settings   = EXCLUDED.settings,
            updated_at = NOW()
        RETURNING *
        """,
        user_id, provider_id, body.is_enabled, json.dumps(body.settings),
    )

    integration = dict(row)
    settings_dict = integration.get("settings") or {}
    if isinstance(settings_dict, str):
        settings_dict = json.loads(settings_dict)

    return {
        "provider_id": provider_id,
        "is_enabled": integration["is_enabled"],
        "settings": settings_dict,
    }
