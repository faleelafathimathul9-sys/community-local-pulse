import os
import base64
import logging
import asyncio

from uuid import UUID, uuid4

from fastapi import (
    APIRouter,
    HTTPException,
    UploadFile,
    File,
    Form
)

from fastapi.responses import Response
from pydantic import BaseModel, Field

from voice_agent import (
    process_passenger_query,
    reset_session,
    get_model
)

from speech_service import synthesize_speech


router = APIRouter(
    prefix="/api/voice",
    tags=["Intelligent Voice Agent"]
)

logger = logging.getLogger(__name__)

MAX_AUDIO_SIZE = 10 * 1024 * 1024

LANGUAGES = {
    "en": "English",
    "kn": "Kannada",
    "hi": "Hindi",
    "ml": "Malayalam"
}

ALLOWED_AUDIO_TYPES = {
    "audio/webm",
    "audio/wav",
    "audio/x-wav",
    "audio/mpeg",
    "audio/mp3",
    "audio/mp4",
    "audio/ogg",
    "audio/flac",
    "audio/aac"
}


class TextQueryRequest(BaseModel):

    question: str = Field(
        min_length=1,
        max_length=2000
    )

    session_id: str | None = None
    language: str = "auto"
    route_number: str | None = None
    speak: bool = True


class SpeechRequest(BaseModel):

    text: str = Field(
        min_length=1,
        max_length=4000
    )

    language: str = "en"


def validate_session_id(session_id):

    if not session_id:
        return str(uuid4())

    try:
        return str(UUID(session_id))

    except ValueError:
        raise HTTPException(
            status_code=422,
            detail="Invalid session ID"
        )


def validate_language(language):

    language = language.lower().split("-")[0]

    if language not in LANGUAGES and language != "auto":

        raise HTTPException(
            status_code=422,
            detail="Unsupported language"
        )

    return language


def check_ai_configuration():

    if not os.getenv("GEMINI_API_KEY"):

        raise HTTPException(
            status_code=503,
            detail="Gemini API key not configured"
        )


async def attach_audio(result, speak=True):

    result["audio_base64"] = None
    result["audio_mime_type"] = None
    result["speech_status"] = "not_requested"

    if not speak:
        return result

    try:

        audio = await synthesize_speech(
            result["answer"],
            result["language"]
        )

        result["audio_base64"] = (
            base64.b64encode(audio).decode("ascii")
        )

        result["audio_mime_type"] = "audio/mpeg"
        result["speech_status"] = "success"

    except Exception as exc:

        logger.warning(
            "Speech generation failed: %s",
            type(exc).__name__
        )

        result["speech_status"] = "unavailable"

    return result


async def execute_agent(**kwargs):

    try:

        return await asyncio.to_thread(
            process_passenger_query,
            **kwargs
        )

    except Exception as exc:

        logger.warning(
            "Voice agent failed: %s",
            type(exc).__name__
        )

        raise HTTPException(
            status_code=502,
            detail=(
                "Voice intelligence is temporarily "
                "unavailable. Please try again."
            )
        )


@router.get("/status")
def voice_status():

    configured = bool(
        os.getenv("GEMINI_API_KEY")
    )

    return {
        "agent": "Community Local Pulse",
        "ai_configured": configured,
        "model": get_model(),
        "status": (
            "configured"
            if configured
            else "API key not set"
        ),
        "speech_engine": "Edge TTS",
        "languages": LANGUAGES
    }


@router.get("/languages")
def supported_languages():

    return {
        "languages": [
            {
                "code": code,
                "name": name
            }
            for code, name in LANGUAGES.items()
        ]
    }


@router.post("/query")
async def text_query(request: TextQueryRequest):

    check_ai_configuration()

    session_id = validate_session_id(
        request.session_id
    )

    language = validate_language(
        request.language
    )

    result = await execute_agent(
        session_id=session_id,
        question=request.question,
        preferred_language=language,
        route_number=request.route_number
    )

    return await attach_audio(
        result,
        request.speak
    )


@router.post("/audio")
async def audio_query(

    audio: UploadFile = File(...),

    session_id: str | None = Form(None),

    language: str = Form("auto"),

    route_number: str | None = Form(None),

    speak: bool = Form(True)

):

    check_ai_configuration()

    session_id = validate_session_id(session_id)
    language = validate_language(language)

    mime_type = (
        audio.content_type or ""
    ).split(";")[0].lower()

    if mime_type in ("audio/x-m4a", "audio/m4a"):
        mime_type = "audio/mp4"

    if mime_type not in ALLOWED_AUDIO_TYPES and mime_type != "audio/mp4":

        await audio.close()

        raise HTTPException(
            status_code=415,
            detail="Unsupported audio format"
        )

    try:

        audio_data = await audio.read(
            MAX_AUDIO_SIZE + 1
        )

    finally:
        await audio.close()

    if not audio_data:

        raise HTTPException(
            status_code=400,
            detail="Empty audio recording"
        )

    if len(audio_data) > MAX_AUDIO_SIZE:

        raise HTTPException(
            status_code=413,
            detail="Audio recording exceeds 10 MB"
        )

    normalized_mime = {
        "audio/x-wav": "audio/wav",
        "audio/mp3": "audio/mpeg"
    }.get(mime_type, mime_type)

    result = await execute_agent(
        session_id=session_id,
        audio=audio_data,
        mime_type=normalized_mime,
        preferred_language=language,
        route_number=route_number
    )

    return await attach_audio(result, speak)


@router.post("/speak")
async def speak_text(request: SpeechRequest):

    language = validate_language(
        request.language
    )

    if language == "auto":
        language = "en"

    try:

        audio = await synthesize_speech(
            request.text,
            language
        )

        return Response(
            content=audio,
            media_type="audio/mpeg"
        )

    except Exception as exc:

        logger.warning(
            "Speech service failed: %s",
            type(exc).__name__
        )

        raise HTTPException(
            status_code=502,
            detail="Speech service unavailable"
        )


@router.delete("/session/{session_id}")
def clear_conversation(session_id: str):

    session_id = validate_session_id(session_id)

    reset_session(session_id)

    return {
        "message": "Conversation cleared"
    }