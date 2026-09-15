"""
NotesProvider — системный провайдер для внутренних заметок.
Показывает на Dashboard сводку заметок.
"""
from app.providers.base import BaseProvider, register_provider
from app.services.note_service import NoteService


class NotesProvider(BaseProvider):
    provider_id = "notes"
    display_name = "Нотатки"
    description = "Швидкий доступ до ваших нотаток прямо в Telegram"
    icon = "📝"

    async def get_status(self, user_settings: dict) -> dict:
        user_id = user_settings.get("user_id")
        if not user_id:
            return {"is_connected": True, "summary": "Нотатки активні", "error": None}

        count = await NoteService.count(user_id)
        recent = await NoteService.get_all(user_id, limit=3)

        summary = f"{count} нотаток"
        if recent:
            last_note = recent[0]
            preview = (last_note.get("content") or "")[:50]
            summary = f"Остання: «{preview}…»" if len(last_note.get("content", "")) > 50 else f"Остання: «{preview}»"

        return {
            "is_connected": True,
            "summary": summary,
            "data": {
                "total": count,
                "recent": [
                    {
                        "id": n["id"],
                        "title": n.get("title"),
                        "preview": (n.get("content") or "")[:80],
                        "created_at": str(n.get("created_at")),
                    }
                    for n in recent
                ],
            },
            "error": None,
        }

    async def execute(self, user_settings: dict, **kwargs) -> dict:
        return await self.get_status(user_settings)


register_provider(NotesProvider())
