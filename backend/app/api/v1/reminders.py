"""CRUD /api/v1/reminders"""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field, field_validator

from app.api.v1.auth import get_current_user
from app.services.reminder_service import ReminderService

router = APIRouter(prefix="/reminders", tags=["reminders"])


class CreateReminderRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=1000)
    remind_at: datetime

    @field_validator("remind_at")
    @classmethod
    def must_be_future(cls, v: datetime) -> datetime:
        if v.tzinfo is None:
            v = v.replace(tzinfo=timezone.utc)
        if v <= datetime.now(tz=timezone.utc):
            raise ValueError("remind_at must be in the future")
        return v


class ReminderResponse(BaseModel):
    id: str
    text: str
    remind_at: str
    is_sent: bool
    created_at: str


def _to_response(r: dict) -> ReminderResponse:
    return ReminderResponse(
        id=str(r["id"]),
        text=r["text"],
        remind_at=str(r["remind_at"]),
        is_sent=r.get("is_sent", False),
        created_at=str(r["created_at"]),
    )


@router.get("", response_model=list[ReminderResponse])
async def list_reminders(user: dict = Depends(get_current_user)) -> list[ReminderResponse]:
    reminders = await ReminderService.get_all(user["id"])
    return [_to_response(r) for r in reminders]


@router.post("", response_model=ReminderResponse, status_code=201)
async def create_reminder(
    body: CreateReminderRequest,
    request: Request,
    user: dict = Depends(get_current_user),
) -> ReminderResponse:
    # Берём bot из app.state (устанавливается в lifespan)
    bot = request.app.state.bot
    reminder = await ReminderService.create(
        user_id=user["id"],
        text=body.text,
        remind_at=body.remind_at,
        bot=bot,
    )
    return _to_response(reminder)


@router.delete("/{reminder_id}", status_code=204)
async def delete_reminder(
    reminder_id: str,
    user: dict = Depends(get_current_user),
) -> None:
    deleted = await ReminderService.delete(reminder_id, user["id"])
    if not deleted:
        raise HTTPException(status_code=404, detail="Reminder not found")
