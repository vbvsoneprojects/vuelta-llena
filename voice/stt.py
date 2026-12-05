"""Audio del chofer -> texto. Fase 2: ElevenLabs Speech-to-Text. En MOCK_VOICE no transcribe."""
from typing import Optional

from app.config import settings


def disponible() -> bool:
    return not settings.MOCK_VOICE and bool(settings.ELEVENLABS_API_KEY)


async def transcribir(audio: bytes, nombre: str = "audio.webm") -> Optional[str]:
    if not disponible():
        return None
    return None  # TODO fase 2
