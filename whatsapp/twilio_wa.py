"""Canal WhatsApp por Twilio: mensajes, audio y validación de firma."""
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
    return (not settings.MOCK_WHATSAPP and
            bool(settings.TWILIO_ACCOUNT_SID and settings.TWILIO_AUTH_TOKEN and
                 settings.TWILIO_WHATSAPP_FROM))


def tel_de(origen: str) -> str:
    tel = origen.replace("whatsapp:", "").strip()
    return "+" + tel if tel.isdigit() else tel


def enmascarar(numero: str) -> str:
    n = numero.replace("whatsapp:", "")
    return n[:-4].rstrip()[:6] + " •••• " + n[-4:] if len(n) > 8 else n


async def enviar(tel: str, texto: Optional[str] = None, media_url: Optional[str] = None) -> bool:
    if not disponible() or not tel:
        return False
    destino = tel if tel.startswith("whatsapp:") else f"whatsapp:{tel}"
    datos = {"From": settings.TWILIO_WHATSAPP_FROM, "To": destino}
    if texto:
        datos["Body"] = texto[:1500]
    if media_url:
        datos["MediaUrl"] = media_url
    try:
        async with httpx.AsyncClient(timeout=20) as cli:
            r = await cli.post(API.format(sid=settings.TWILIO_ACCOUNT_SID), data=datos,
                               auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN))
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
            r = await cli.get(url, auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN))
        r.raise_for_status()
        return r.content
    except httpx.HTTPError as e:
        log.warning("No se pudo bajar la nota de voz: %s", e)
        return None


async def descargar_media(url: str) -> Optional[bytes]:
    return await bajar_media(url)


def firma_valida(url: str, params: dict, firma: str) -> bool:
    if not settings.TWILIO_VALIDATE_SIGNATURE and not settings.TWILIO_VALIDAR:
        return True
    if not settings.TWILIO_AUTH_TOKEN:
        return False
    cadena = url + "".join(k + str(params[k]) for k in sorted(params))
    esperado = base64.b64encode(hmac.new(settings.TWILIO_AUTH_TOKEN.encode(), cadena.encode(), hashlib.sha1).digest()).decode()
    return hmac.compare_digest(esperado, firma or "")


def validar_firma(url: str, params: dict, firma: str) -> bool:
    return firma_valida(url, params, firma)
