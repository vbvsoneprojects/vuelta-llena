"""Entrada y salida de mensajes. Todo pasa por el bus (lo ve el simulador y la plataforma) y, si el usuario es
real y Twilio está configurado, sale también por WhatsApp, con nota de voz cuando hay ElevenLabs."""
import re
import time
from typing import Optional

from app.config import settings
from app.events import bus
from bot.modelos import Usuario
from bot.store import store
from negotiation.policy import lucas
from voice import tts
from whatsapp import twilio_wa

_EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐⬆↔-⇿️]")


def para_voz(texto: str) -> str:
    """El mismo mensaje, pero dicho como lo diría una persona por teléfono."""
    t = _EMOJI.sub("", texto)
    t = re.sub(r"\$(\d{1,3}(?:\.\d{3})+)", lambda m: lucas(int(m.group(1).replace(".", ""))), t)
    t = t.replace("→", " a ").replace("m³", " metros cúbicos").replace("★", " estrellas")
    t = re.sub(r"(\d)\s*kg\b", r"\1 kilos", t)
    t = re.sub(r"^\s*(\d)\)\s*", r"Opción \1: ", t, flags=re.M)
    t = re.sub(r"^\s*[•\-]\s*", "", t, flags=re.M)
    t = t.replace("*", "").replace("_", "").replace('"', "")
    t = re.sub(r"\s*\n+\s*", ". ", t)
    return re.sub(r"\s{2,}", " ", re.sub(r"\.\s*\.", ".", t)).strip()


def _registrar(u: Usuario, direccion: str, texto: str, audio: Optional[str], es_audio: bool = False) -> dict:
    item = {"tel": u.telefono, "nombre": u.nombre, "rol": u.rol, "dir": direccion, "texto": texto,
            "audio": audio, "es_audio": es_audio, "ts": time.time()}
    store.chats.append(item)
    bus.publish("wa_msg", item)
    return item


async def entrada(u: Usuario, texto: str, audio: Optional[str] = None, es_audio: bool = False) -> None:
    _registrar(u, "in", texto, audio, es_audio)


async def enviar(u: Usuario, texto: str, voz: bool = False) -> None:
    audio = await tts.sintetizar(para_voz(texto)) if voz else None
    _registrar(u, "out", texto, audio)
    if u.simulado or not twilio_wa.disponible():
        return
    await twilio_wa.enviar(u.telefono, texto)
    if audio and settings.PUBLIC_BASE_URL:
        await twilio_wa.enviar(u.telefono, media_url=settings.PUBLIC_BASE_URL.rstrip("/") + audio)
