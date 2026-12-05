"""Texto -> audio para responderle al chofer. Fase 2: ElevenLabs TTS. En MOCK_VOICE devuelve None (solo texto)."""
from typing import Optional

from app.config import settings


def disponible() -> bool:
    return not settings.MOCK_VOICE and bool(settings.ELEVENLABS_API_KEY and settings.ELEVENLABS_VOICE_ID)


async def sintetizar(texto: str) -> Optional[str]:
    """Devuelve la URL de un audio servido por la app, o None si no hay voz configurada."""
    if not disponible():
        return None
    return None  # TODO fase 2
