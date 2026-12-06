"""Audio del chofer -> texto con ElevenLabs Speech-to-Text (Scribe).

Docs: https://elevenlabs.io/docs/api-reference/speech-to-text/convert
POST /v1/speech-to-text, header xi-api-key, multipart: file + model_id (+ language_code). Respuesta: campo "text".
En MOCK_VOICE (o sin clave) no transcribe y devuelve None.
"""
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
        async with httpx.AsyncClient(timeout=60) as c:
            for modelo in dict.fromkeys([settings.ELEVENLABS_STT_MODEL, "scribe_v2"]):   # respaldo si el modelo no existe
                r = await c.post(URL, headers={"xi-api-key": settings.ELEVENLABS_API_KEY},
                                 data={"model_id": modelo, "language_code": "es"},
                                 files={"file": (nombre, audio, tipo)})
                if r.status_code == 200:
                    texto = (r.json().get("text") or "").strip()
                    log.info("Audio transcrito (%s): %s", modelo, texto[:80])
                    return texto or None
                log.warning("STT %s falló: %s %s", modelo, r.status_code, r.text[:200])
    except (httpx.HTTPError, ValueError) as e:
        log.warning("No se pudo transcribir: %s", e)
    return None
