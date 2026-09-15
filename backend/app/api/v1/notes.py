"""CRUD /api/v1/notes"""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.v1.auth import get_current_user
from app.services.note_service import NoteService

router = APIRouter(prefix="/notes", tags=["notes"])


class CreateNoteRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=10000)
    title: str | None = Field(None, max_length=500)
    tags: list[str] = Field(default_factory=list)


class UpdateNoteRequest(BaseModel):
    content: str | None = Field(None, min_length=1, max_length=10000)
    title: str | None = Field(None, max_length=500)
    tags: list[str] | None = None


class NoteResponse(BaseModel):
    id: str
    title: str | None
    content: str
    tags: list[str]
    created_at: str
    updated_at: str


def _to_response(note: dict) -> NoteResponse:
    return NoteResponse(
        id=str(note["id"]),
        title=note.get("title"),
        content=note["content"],
        tags=note.get("tags") or [],
        created_at=str(note["created_at"]),
        updated_at=str(note["updated_at"]),
    )


@router.get("", response_model=list[NoteResponse])
async def list_notes(
    limit: int = 50,
    offset: int = 0,
    user: dict = Depends(get_current_user),
) -> list[NoteResponse]:
    notes = await NoteService.get_all(user["id"], limit=limit, offset=offset)
    return [_to_response(n) for n in notes]


@router.post("", response_model=NoteResponse, status_code=201)
async def create_note(
    body: CreateNoteRequest,
    user: dict = Depends(get_current_user),
) -> NoteResponse:
    note = await NoteService.create(
        user_id=user["id"],
        content=body.content,
        title=body.title,
        tags=body.tags,
    )
    return _to_response(note)


@router.get("/{note_id}", response_model=NoteResponse)
async def get_note(note_id: str, user: dict = Depends(get_current_user)) -> NoteResponse:
    note = await NoteService.get_by_id(note_id, user["id"])
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    return _to_response(note)


@router.patch("/{note_id}", response_model=NoteResponse)
async def update_note(
    note_id: str,
    body: UpdateNoteRequest,
    user: dict = Depends(get_current_user),
) -> NoteResponse:
    note = await NoteService.update(
        note_id=note_id,
        user_id=user["id"],
        content=body.content,
        title=body.title,
        tags=body.tags,
    )
    if not note:
        raise HTTPException(status_code=404, detail="Note not found")
    return _to_response(note)


@router.delete("/{note_id}", status_code=204)
async def delete_note(note_id: str, user: dict = Depends(get_current_user)) -> None:
    deleted = await NoteService.delete(note_id, user["id"])
    if not deleted:
        raise HTTPException(status_code=404, detail="Note not found")
