"""Texto -> audio MP3 con ElevenLabs. Devuelve la ruta servida por la app (/audio/xxx.mp3) o None sin voz."""
import hashlib
import logging
from typing import Optional

import httpx

from app.config import ROOT, settings

log = logging.getLogger("tts")
CARPETA = ROOT / "data" / "audio"
URL = "https://api.elevenlabs.io/v1/text-to-speech/{voz}?output_format=mp3_44100_64"


def disponible() -> bool:
    return not settings.MOCK_VOICE and bool(settings.ELEVENLABS_API_KEY and settings.ELEVENLABS_VOICE_ID)


async def sintetizar(texto: str) -> Optional[str]:
    if not disponible() or not texto.strip():
        return None
    nombre = hashlib.sha1(f"{settings.ELEVENLABS_VOICE_ID}|{texto}".encode()).hexdigest()[:16] + ".mp3"
    archivo = CARPETA / nombre
    if not archivo.exists():                      # caché: el mismo texto no se paga dos veces
        try:
            async with httpx.AsyncClient(timeout=45) as cli:
                r = await cli.post(URL.format(voz=settings.ELEVENLABS_VOICE_ID),
                                   headers={"xi-api-key": settings.ELEVENLABS_API_KEY},
                                   json={"text": texto, "model_id": settings.ELEVENLABS_TTS_MODEL})
            r.raise_for_status()
        except httpx.HTTPError as e:
            log.warning("No se pudo sintetizar la voz: %s", e)
            return None
        CARPETA.mkdir(parents=True, exist_ok=True)
        archivo.write_bytes(r.content)
    return f"/audio/{nombre}"
