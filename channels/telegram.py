"""Canal del chofer por Telegram (Bot API oficial, https://core.telegram.org/bots/api).

Usa long polling (getUpdates), así que funciona en local y en la nube sin URL pública ni ngrok.
El chofer escribe o manda una nota de voz al bot; el agente le responde por el mismo chat.
"""
import asyncio
import logging
from typing import Awaitable, Callable, Optional

import httpx

from app.config import settings

log = logging.getLogger("telegram")
API = "https://api.telegram.org"
BIENVENIDA = ("Hola, soy Vuelta Llena, tu despachador. Dime hacia dónde vas, por ejemplo:\n"
              "\"voy saliendo de Santiago a San Antonio, quedo libre a las 3, refrigerado 24 pallets, mínimo 350 lucas\".\n"
              "Yo reviso los grupos de carga, negocio por ti y solo te pregunto si aceptas.")


def disponible() -> bool:
    return not settings.MOCK_TELEGRAM and bool(settings.TELEGRAM_BOT_TOKEN)


def _url(metodo: str) -> str:
    return f"{API}/bot{settings.TELEGRAM_BOT_TOKEN}/{metodo}"


async def enviar(chat_id: str, texto: str) -> None:
    if not disponible() or not chat_id:
        return
    try:
        async with httpx.AsyncClient(timeout=20) as c:
            r = await c.post(_url("sendMessage"), json={"chat_id": chat_id, "text": texto})
            if r.status_code != 200:
                log.warning("sendMessage falló: %s %s", r.status_code, r.text[:200])
    except Exception as e:
        log.warning("No se pudo enviar a Telegram: %s", e)


async def descargar_archivo(c: httpx.AsyncClient, file_id: str) -> bytes:
    r = await c.get(_url("getFile"), params={"file_id": file_id})
    ruta = r.json()["result"]["file_path"]
    archivo = await c.get(f"{API}/file/bot{settings.TELEGRAM_BOT_TOKEN}/{ruta}")
    archivo.raise_for_status()
    return archivo.content


Manejador = Callable[[str, str, str], Awaitable[None]]   # (chat_id, nombre, texto)


async def escuchar(al_recibir: Manejador, transcribir: Optional[Callable[[bytes, str], Awaitable[Optional[str]]]] = None):
    """Bucle de long polling. Corre mientras viva el servidor."""
    if not disponible():
        return
    offset = 0
    async with httpx.AsyncClient(timeout=40) as c:
        await c.post(_url("deleteWebhook"))   # getUpdates no funciona si hay webhook configurado
        log.info("Telegram: escuchando al chofer")
        while True:
            try:
                r = await c.get(_url("getUpdates"), params={"offset": offset, "timeout": 30,
                                                            "allowed_updates": '["message"]'})
                for upd in r.json().get("result", []):
                    offset = upd["update_id"] + 1
                    msg = upd.get("message") or {}
                    chat_id = str(msg.get("chat", {}).get("id", ""))
                    nombre = (msg.get("from") or {}).get("first_name", "chofer")
                    texto = (msg.get("text") or "").strip()
                    voz = msg.get("voice") or msg.get("audio")
                    if texto.startswith("/start"):
                        await enviar(chat_id, BIENVENIDA)
                        continue
                    if voz and not texto:
                        if transcribir:
                            try:
                                texto = (await transcribir(await descargar_archivo(c, voz["file_id"]), "nota.ogg")) or ""
                            except Exception as e:
                                log.warning("No se pudo transcribir la nota de voz: %s", e)
                        if not texto:
                            await enviar(chat_id, "Recibí tu audio, pero todavía no puedo escucharlos. Escríbeme hacia dónde vas, por favor.")
                            continue
                    if texto:
                        asyncio.create_task(al_recibir(chat_id, nombre, texto))
            except asyncio.CancelledError:
                raise
            except Exception as e:
                log.warning("Telegram getUpdates falló: %s", e)
                await asyncio.sleep(3)
