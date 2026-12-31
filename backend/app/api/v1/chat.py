"""
chat.py — POST /api/v1/chat

Головний ендпоінт чату Mini App.
Приймає текстове повідомлення, повертає відповідь Remy.
"""
import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.v1.auth import get_current_user
from app.services.ai_service import AIService
from app.services.ai.quota import ProviderError

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/chat", tags=["chat"])


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)


class ChatResponse(BaseModel):
    reply: str
    neurons_spent: int
    complexity: str


@router.post("", response_model=ChatResponse)
async def send_message(
    body: ChatRequest,
    user: dict = Depends(get_current_user),
) -> ChatResponse:
    """
    Відправити повідомлення асистенту і отримати відповідь.
    Вся логіка (нейрони, routing, memory) всередині AIService.
    """
    try:
        reply, neurons_spent = await AIService.ask(user, body.message)
    except ProviderError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc)) from None
    except RuntimeError:
        raise HTTPException(status_code=503, detail="Не вдалося отримати відповідь.") from None

    # Визначаємо complexity для відображення в UI (з reply беремо що зберіг сервіс)
    from app.services.complexity_classifier import classify_complexity
    complexity = classify_complexity(body.message)

    return ChatResponse(
        reply=reply,
        neurons_spent=neurons_spent,
        complexity=complexity,
    )


class VoiceResponse(BaseModel):
    transcript: str
    reply: str
    neurons_spent: int
    complexity: str


from fastapi import UploadFile, File
from app.services.ai.whisper import WhisperService

@router.post("/voice", response_model=VoiceResponse)
async def send_voice_message(
    audio: UploadFile = File(...),
    user: dict = Depends(get_current_user),
) -> VoiceResponse:
    """
    Приймає голосове повідомлення (ogg/webm/mp4), розпізнає через Whisper 
    і відправляє як текстове повідомлення в AIService.
    """
    if not audio:
        raise HTTPException(status_code=400, detail="No audio file provided")

    try:
        audio_bytes = await audio.read()
    except Exception as exc:
        logger.error("Failed to read audio file for user %s: %s", user.get("id"), exc)
        raise HTTPException(status_code=400, detail="Could not read audio file")

    api_key = AIService._resolve_api_key(user)
    
    try:
        transcript = await WhisperService.transcribe(audio_bytes, api_key=api_key, filename=audio.filename or "voice.webm")
    except ProviderError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc)) from None
    except Exception:
        logger.error("Whisper error for user %s", user.get("id"))
        raise HTTPException(status_code=503, detail="Не вдалося розпізнати голос")

    if not transcript.strip():
        raise HTTPException(status_code=400, detail="Не почув нічого або пустий запис")

    # Pass the transcribed text to AI Service just like a normal chat request
    try:
        reply, neurons_spent = await AIService.ask(user, transcript)
    except ProviderError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc)) from None
    except RuntimeError:
        raise HTTPException(status_code=503, detail="Не вдалося отримати відповідь.") from None

    from app.services.complexity_classifier import classify_complexity
    complexity = classify_complexity(transcript)

    return VoiceResponse(
        transcript=transcript,
        reply=reply,
        neurons_spent=neurons_spent,
        complexity=complexity,
    )
