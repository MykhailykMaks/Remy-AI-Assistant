"""GET /api/v1/users/me + PATCH /api/v1/users/me + PATCH /api/v1/users/me/character"""
import json
import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.v1.auth import get_current_user
from app.services.user_service import UserService
from app.services.neuron_service import NeuronService
from app.core.characters import CHARACTERS, get_all_characters

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/users", tags=["users"])


class UpdateUserRequest(BaseModel):
    selected_character_id: str | None = None
    byok_key: str | None = Field(None, min_length=20, max_length=200)


class UpdateCharacterRequest(BaseModel):
    slot: str = Field(..., description="itasist | official | surzhyk")
    custom_name: str | None = Field(None, max_length=50)


class UserResponse(BaseModel):
    id: str
    telegram_id: int | None
    username: str | None
    full_name: str | None
    plan: str
    character_slot: str
    character_custom_name: str | None
    neuron_balance: int
    referral_code: str | None
    has_byok: bool


def _serialize_user(user: dict) -> UserResponse:
    return UserResponse(
        id=str(user["id"]),
        telegram_id=user.get("telegram_id"),
        username=user.get("username"),
        full_name=user.get("full_name"),
        plan=user.get("plan", "free"),
        character_slot=user["character_slot"] if user.get("character_slot") in CHARACTERS else "itasist",
        character_custom_name=user.get("character_custom_name"),
        neuron_balance=user.get("neuron_balance") or 0,
        referral_code=user.get("referral_code"),
        has_byok=bool(user.get("byok_key")),
    )


@router.get("/me", response_model=UserResponse)
async def get_me(user: dict = Depends(get_current_user)) -> UserResponse:
    """Дані поточного авторизованого користувача."""
    if NeuronService.bonus_due(user):
        balance = await NeuronService.apply_daily_bonus_if_needed(str(user["id"]))
        user = {**user, "neuron_balance": balance}
    return _serialize_user(user)


@router.patch("/me/character", response_model=UserResponse)
async def update_character(
    body: UpdateCharacterRequest,
    user: dict = Depends(get_current_user),
) -> UserResponse:
    """Змінити активного персонажа та/або кастомне ім'я."""
    # Перевіряємо що слот існує
    if body.slot not in CHARACTERS:
        raise HTTPException(
            status_code=404,
            detail=f"Character slot '{body.slot}' not found. Available: {list(CHARACTERS.keys())}",
        )

    updates: dict = {"character_slot": body.slot}
    if body.custom_name is not None:
        updates["character_custom_name"] = body.custom_name or None

    updated = await UserService.update(str(user["id"]), **updates)
    if not updated:
        raise HTTPException(status_code=500, detail="Update failed")

    return _serialize_user(updated)


@router.patch("/me", response_model=UserResponse)
async def update_me(
    body: UpdateUserRequest,
    user: dict = Depends(get_current_user),
) -> UserResponse:
    """Оновити налаштування (BYOK ключ)."""
    updates = {}

    if body.selected_character_id is not None:
        # Legacy: підтримка вибору по UUID (для зворотної сумісності)
        characters = await UserService.get_all_characters()
        char_ids = {str(c["id"]): c for c in characters}
        if body.selected_character_id not in char_ids:
            raise HTTPException(status_code=404, detail="Character not found")
        char = char_ids[body.selected_character_id]
        updates["selected_character_id"] = body.selected_character_id
        updates["character_slot"] = char.get("slug", "itasist")

    if body.byok_key is not None:
        if not body.byok_key.startswith("sk-"):
            raise HTTPException(status_code=422, detail="BYOK key must start with 'sk-'")
        updates["byok_key"] = body.byok_key
        updates["plan"] = "byok"

    if not updates:
        return _serialize_user(user)

    updated = await UserService.update(str(user["id"]), **updates)
    if not updated:
        raise HTTPException(status_code=500, detail="Update failed")

    return _serialize_user(updated)


@router.get("/me/balance")
async def get_balance(user: dict = Depends(get_current_user)) -> dict:
    """Баланс нейронів поточного юзера."""
    balance = await NeuronService.get_balance(str(user["id"]))
    return {
        "neuron_balance": balance,
        "plan": user.get("plan", "free"),
    }


@router.get("/characters")
async def get_characters_list(user: dict = Depends(get_current_user)) -> list[dict]:
    """Список доступних персонажів."""
    return get_all_characters()
