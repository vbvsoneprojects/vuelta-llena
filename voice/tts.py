"""Texto -> voz para responderle al chofer con ElevenLabs Text-to-Speech.

Docs: https://elevenlabs.io/docs/api-reference/text-to-speech/convert
POST /v1/text-to-speech/{voice_id}?output_format=mp3_44100_64, header xi-api-key, JSON {text, model_id}.
El MP3 se guarda en data/audio y se sirve en /audio/<archivo> (dashboard) y se manda como nota de voz (Telegram).
"""
import hashlib
import logging
from pathlib import Path
from typing import Optional

import httpx

from app.config import ROOT, settings

log = logging.getLogger("tts")
CARPETA = ROOT / "data" / "audio"
_voz_auto: Optional[str] = None


def disponible() -> bool:
    return not settings.MOCK_VOICE and bool(settings.ELEVENLABS_API_KEY)


async def _voz(c: httpx.AsyncClient) -> Optional[str]:
    """La voz configurada o, si no hay, la primera voz prediseñada de la cuenta (GET /v2/voices)."""
    global _voz_auto
    if settings.ELEVENLABS_VOICE_ID:
        return settings.ELEVENLABS_VOICE_ID
    if not _voz_auto:
        r = await c.get("https://api.elevenlabs.io/v2/voices", headers={"xi-api-key": settings.ELEVENLABS_API_KEY},
                        params={"category": "premade", "page_size": 50})
        voces = r.json().get("voices", []) if r.status_code == 200 else []
        if voces:
            _voz_auto = voces[0]["voice_id"]
            log.info("Usando la voz prediseñada %s (%s)", voces[0].get("name"), _voz_auto)
    return _voz_auto


def _limpiar(texto: str) -> str:
    """Saca emojis y saltos de línea para que la voz suene natural."""
    import re
    texto = re.sub(r"[🀀-🫿☀-➿️]", "", texto or "")
    texto = re.sub(r"https?://\S+", "", texto)                       # los links no se leen en voz alta
    texto = re.sub(r"\s*\n+\s*", ". ", texto.strip())               # cada línea, una pausa
    texto = re.sub(r"([.:!?¿¡])\s*\.", r"\1", texto)
    return re.sub(r"\s+", " ", texto).strip()


def _acortar(texto: str, maximo: int = 600) -> str:
    """Los textos largos se dicen hasta la última frase completa que cabe; el detalle queda por escrito."""
    if len(texto) <= maximo:
        return texto
    corte = max(texto.rfind(". ", 0, maximo), texto.rfind("? ", 0, maximo))
    return (texto[:corte + 1] if corte > 100 else texto[:maximo]) + " Te dejé el detalle por escrito."


def ruta(url: str) -> Path:
    return CARPETA / Path(url).name


async def sintetizar(texto: str) -> Optional[str]:
    """Devuelve la URL /audio/<archivo>.mp3 o None si no hay voz configurada o falla."""
    texto = _acortar(_limpiar(texto))
    if not disponible() or not texto:
        return None
    CARPETA.mkdir(parents=True, exist_ok=True)
    nombre = hashlib.sha1(f"{settings.ELEVENLABS_VOICE_ID}{texto}".encode()).hexdigest()[:16] + ".mp3"
    destino = CARPETA / nombre
    if destino.exists():
        return f"/audio/{nombre}"
    try:
        async with httpx.AsyncClient(timeout=60) as c:
            voz = await _voz(c)
            if not voz:
                log.warning("No hay voz disponible en ElevenLabs")
                return None
            r = await c.post(f"https://api.elevenlabs.io/v1/text-to-speech/{voz}",
                             params={"output_format": "mp3_44100_64"},
                             headers={"xi-api-key": settings.ELEVENLABS_API_KEY},
                             json={"text": texto, "model_id": settings.ELEVENLABS_TTS_MODEL})
            if r.status_code != 200:
                log.warning("TTS falló: %s %s", r.status_code, r.text[:200])
                return None
            destino.write_bytes(r.content)
            return f"/audio/{nombre}"
    except Exception as e:
        log.warning("TTS falló: %s", e)
        return None
