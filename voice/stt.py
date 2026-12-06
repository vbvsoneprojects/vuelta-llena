"""Audio -> texto con ElevenLabs Speech-to-Text. En MOCK_VOICE (o sin clave) no transcribe y devuelve None."""
import logging
from typing import Optional

import httpx

from app.config import settings

log = logging.getLogger("stt")
URL = "https://api.elevenlabs.io/v1/speech-to-text"


def disponible() -> bool:
    return not settings.MOCK_VOICE and bool(settings.ELEVENLABS_API_KEY)


async def transcribir(audio: bytes, nombre: str = "audio.webm", tipo: str = "application/octet-stream") -> Optional[str]:
    if not disponible():
        return None
    try:
        async with httpx.AsyncClient(timeout=60) as cli:
            r = await cli.post(URL, headers={"xi-api-key": settings.ELEVENLABS_API_KEY},
                               data={"model_id": settings.ELEVENLABS_STT_MODEL, "language_code": "spa"},
                               files={"file": (nombre, audio, tipo)})
        r.raise_for_status()
        texto = (r.json().get("text") or "").strip()
        return texto or None
    except (httpx.HTTPError, ValueError) as e:
        log.warning("No se pudo transcribir: %s", e)
        return None
