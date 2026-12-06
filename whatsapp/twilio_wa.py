"""WhatsApp por Twilio (sirve con el Sandbox): enviar mensajes y audios, bajar notas de voz y validar la firma."""
import base64
import hashlib
import hmac
import logging
from typing import Optional

import httpx

from app.config import settings

log = logging.getLogger("whatsapp")
API = "https://api.twilio.com/2010-04-01/Accounts/{sid}/Messages.json"


def disponible() -> bool:
    return bool(settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN and settings.TWILIO_WHATSAPP_FROM)


def _auth() -> tuple[str, str]:
    return settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN


def tel_de(origen: str) -> str:
    """'whatsapp:+56912345678' -> '+56912345678'."""
    tel = origen.replace("whatsapp:", "").strip()
    return "+" + tel if tel.isdigit() else tel     # un '+' sin codificar llega como espacio


async def enviar(tel: str, texto: Optional[str] = None, media_url: Optional[str] = None) -> bool:
    if not disponible():
        return False
    datos = {"From": settings.TWILIO_WHATSAPP_FROM, "To": f"whatsapp:{tel}"}
    if texto:
        datos["Body"] = texto
    if media_url:
        datos["MediaUrl"] = media_url
    try:
        async with httpx.AsyncClient(timeout=20) as cli:
            r = await cli.post(API.format(sid=settings.TWILIO_ACCOUNT_SID), data=datos, auth=_auth())
        if r.status_code >= 300:
            log.warning("Twilio respondió %s: %s", r.status_code, r.text[:300])
            return False
        return True
    except httpx.HTTPError as e:
        log.warning("No se pudo enviar el WhatsApp: %s", e)
        return False


async def bajar_media(url: str) -> Optional[bytes]:
    try:
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as cli:
            r = await cli.get(url, auth=_auth())
        r.raise_for_status()
        return r.content
    except httpx.HTTPError as e:
        log.warning("No se pudo bajar la nota de voz: %s", e)
        return None


def firma_valida(url: str, params: dict, firma: str) -> bool:
    """Valida X-Twilio-Signature (HMAC-SHA1 de la URL + parámetros ordenados)."""
    if not settings.TWILIO_AUTH_TOKEN:
        return False
    s = url + "".join(k + str(params[k]) for k in sorted(params))
    esperado = base64.b64encode(hmac.new(settings.TWILIO_AUTH_TOKEN.encode(), s.encode(), hashlib.sha1).digest()).decode()
    return hmac.compare_digest(esperado, firma or "")
