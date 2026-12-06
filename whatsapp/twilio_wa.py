"""Canal WhatsApp del chofer vía Twilio (Sandbox para la demo, número propio en producción).

Entrante: Twilio hace POST (form-urlencoded) a /webhooks/whatsapp con From, Body, NumMedia, MediaUrl0...
Saliente: POST https://api.twilio.com/2010-04-01/Accounts/{SID}/Messages.json  (From/To con prefijo whatsapp:)
Sandbox: solo responde a números que hicieron "join <código>", 1 mensaje cada 3 s, sesión de 72 h,
y mensajes libres solo dentro de las 24 h desde el último mensaje del usuario.
"""
import asyncio
import logging
from typing import Optional

import httpx

from app.config import settings

log = logging.getLogger("whatsapp")
API = "https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"
INTERVALO_SANDBOX_S = 3.1
_cola: Optional[asyncio.Queue] = None
_worker: Optional[asyncio.Task] = None


def disponible() -> bool:
    return not settings.MOCK_WHATSAPP and bool(settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN)


def validar_firma(url: str, params: dict, firma: str) -> bool:
    if not settings.TWILIO_VALIDATE_SIGNATURE:
        return True
    from twilio.request_validator import RequestValidator
    return RequestValidator(settings.TWILIO_AUTH_TOKEN).validate(url, params, firma or "")


def enmascarar(numero: str) -> str:
    n = numero.replace("whatsapp:", "")
    return n[:-4].rstrip()[:6] + " •••• " + n[-4:] if len(n) > 8 else n


async def descargar_media(url: str) -> bytes:
    """Las URLs de media de Twilio pueden pedir Basic Auth; la mandamos siempre."""
    async with httpx.AsyncClient(timeout=20, follow_redirects=True) as c:
        r = await c.get(url, auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN))
        r.raise_for_status()
        return r.content


async def _enviar_ahora(to: str, texto: str, media_url: Optional[str] = None) -> None:
    datos = {"From": settings.TWILIO_WHATSAPP_FROM, "To": to, "Body": texto[:1500]}
    if media_url:
        datos["MediaUrl"] = media_url
    async with httpx.AsyncClient(timeout=15) as c:
        r = await c.post(API.format(sid=settings.TWILIO_ACCOUNT_SID), data=datos,
                         auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN))
    if r.status_code >= 300:
        log.warning("Twilio rechazó el mensaje (%s): %s", r.status_code, r.text[:300])


async def _loop() -> None:
    while True:
        to, texto, media = await _cola.get()
        try:
            await _enviar_ahora(to, texto, media)
        except Exception as e:
            log.warning("No se pudo enviar por WhatsApp: %s", e)
        await asyncio.sleep(INTERVALO_SANDBOX_S)


def enviar(to: str, texto: str, media_url: Optional[str] = None) -> None:
    """Encola el mensaje (respeta el límite de 1 msg / 3 s del Sandbox)."""
    global _cola, _worker
    if not disponible() or not to:
        return
    if _cola is None:
        _cola = asyncio.Queue()
    if _worker is None or _worker.done():
        _worker = asyncio.create_task(_loop())
    _cola.put_nowait((to, texto, media_url))
