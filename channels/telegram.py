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
from extraction.formatos import FORMATO_CHOFER, FORMATO_CLIENTE

BIENVENIDA = ("Hola, soy Vuelta Llena, tu despachador. Yo reviso los grupos de carga, negocio por ti "
              "y solo te pregunto si aceptas.\n\n" + FORMATO_CHOFER +
              "\n\n🎙️ ¿Prefieres no escribir? Escribe /boton y te doy un botón de voz para tu pantalla de inicio."
              "\n📒 Escribe /viajes para ver tus viajes y la plata que llevas ganada.")


def disponible() -> bool:
    return not settings.MOCK_TELEGRAM and bool(settings.TELEGRAM_BOT_TOKEN)


def _url(metodo: str) -> str:
    return f"{API}/bot{settings.TELEGRAM_BOT_TOKEN}/{metodo}"


# Respuestas que la negociación está esperando: (chat_id, user_id) -> Future con el texto
_esperando: dict[tuple[str, str], asyncio.Future] = {}


async def esperar_respuesta(chat_id: str, user_id: str, timeout: float) -> Optional[str]:
    """Espera el próximo mensaje de ese usuario en ese chat (o por privado). None si no responde a tiempo."""
    fut = asyncio.get_running_loop().create_future()
    _esperando[(str(chat_id), str(user_id))] = fut
    try:
        return await asyncio.wait_for(fut, timeout)
    except asyncio.TimeoutError:
        return None
    finally:
        _esperando.pop((str(chat_id), str(user_id)), None)


def _entregar(chat_id: str, user_id: str, texto: str) -> bool:
    for clave in ((chat_id, user_id), *[k for k in _esperando if k[1] == user_id]):   # en el grupo o por privado
        fut = _esperando.get(clave)
        if fut and not fut.done():
            fut.set_result(texto)
            return True
    return False


async def enviar(chat_id: str, texto: str, responder_a: Optional[int] = None) -> None:
    if not disponible() or not chat_id:
        return
    cuerpo = {"chat_id": chat_id, "text": texto}
    if responder_a:
        cuerpo["reply_parameters"] = {"message_id": responder_a, "allow_sending_without_reply": True}
    try:
        async with httpx.AsyncClient(timeout=20) as c:
            r = await c.post(_url("sendMessage"), json=cuerpo)
            if r.status_code != 200:
                log.warning("sendMessage falló: %s %s", r.status_code, r.text[:200])
    except Exception as e:
        log.warning("No se pudo enviar a Telegram: %s", e)


async def enviar_voz(chat_id: str, archivo) -> None:
    """Nota de voz (MP3) para que el chofer escuche sin mirar el celular."""
    if not disponible() or not chat_id:
        return
    try:
        async with httpx.AsyncClient(timeout=40) as c:
            datos = archivo.read_bytes()
            r = await c.post(_url("sendVoice"), data={"chat_id": chat_id}, files={"voice": ("vuelta_llena.mp3", datos, "audio/mpeg")})
            if r.status_code != 200:   # algunas versiones solo aceptan OGG en sendVoice: va como audio
                await c.post(_url("sendAudio"), data={"chat_id": chat_id, "title": "Vuelta Llena"},
                             files={"audio": ("vuelta_llena.mp3", datos, "audio/mpeg")})
    except Exception as e:
        log.warning("No se pudo enviar la voz a Telegram: %s", e)


async def hablar(chat_id: str, texto: str) -> None:
    """Responde al chofer siempre con nota de voz y además el texto."""
    from voice import tts
    url = await tts.sintetizar(texto)
    if url:
        await enviar_voz(chat_id, tts.ruta(url))
    await enviar(chat_id, texto)


async def descargar_archivo(c: httpx.AsyncClient, file_id: str) -> bytes:
    r = await c.get(_url("getFile"), params={"file_id": file_id})
    ruta = r.json()["result"]["file_path"]
    archivo = await c.get(f"{API}/file/bot{settings.TELEGRAM_BOT_TOKEN}/{ruta}")
    archivo.raise_for_status()
    return archivo.content


Manejador = Callable[[str, str, str], Awaitable[None]]   # (chat_id, nombre, texto)
USUARIOS: dict[str, str] = {}   # user_id -> @usuario de Telegram, para dejar en contacto a chofer y cliente


def contacto(user_id: str) -> str:
    u = USUARIOS.get(str(user_id))
    if not u:
        from app import db
        u = ((db.chofer(user_id) or db.cliente(user_id) or {}).get("usuario_telegram"))
    return f"https://t.me/{u}" if u else ""


async def _turno_registro(chat_id: str, nombre: str, texto: str, al_recibir: "Manejador") -> None:
    """Una respuesta del registro (camionero o cliente). Si el chofer había pedido un viaje, se procesa al terminar."""
    from channels import registro

    async def decir(t):
        await hablar(chat_id, t)

    async def mandar(t):
        await enviar(chat_id, t)
    try:
        pendiente = await registro.turno(chat_id, texto, decir, mandar)
        if pendiente:
            await al_recibir(chat_id, nombre, pendiente)
    except Exception as e:
        log.warning("Registro falló: %s", e)
ManejadorGrupo = Callable[[dict], Awaitable[None]]       # {chat_id, grupo, autor, user_id, message_id, texto}


async def escuchar(al_recibir: Manejador, transcribir: Optional[Callable[[bytes, str], Awaitable[Optional[str]]]] = None,
                   al_recibir_grupo: Optional[ManejadorGrupo] = None):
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
                    chat = msg.get("chat", {})
                    chat_id = str(chat.get("id", ""))
                    autor = msg.get("from") or {}
                    user_id = str(autor.get("id", ""))
                    if autor.get("username"):
                        USUARIOS[user_id] = autor["username"]
                    nombre = autor.get("first_name", "chofer")
                    texto = (msg.get("text") or msg.get("caption") or "").strip()
                    if autor.get("is_bot"):
                        continue
                    if texto and _entregar(chat_id, user_id, texto):     # respuesta a una negociación en curso
                        continue
                    if chat.get("type") in ("group", "supergroup") and (
                            any(m.get("is_bot") for m in msg.get("new_chat_members") or [])
                            or texto.startswith(("/formato", "/start"))):
                        await enviar(chat_id, FORMATO_CLIENTE)       # al entrar al grupo o con /formato
                        continue
                    if chat.get("type") in ("group", "supergroup"):
                        if texto and not texto.startswith("/") and al_recibir_grupo:
                            asyncio.create_task(al_recibir_grupo({
                                "chat_id": chat_id, "grupo": chat.get("title", "grupo"), "autor": nombre,
                                "user_id": user_id, "message_id": msg.get("message_id"), "texto": texto}))
                        continue
                    voz = msg.get("voice") or msg.get("audio")
                    from channels import registro
                    if texto.startswith(("/start", "/registro")):
                        if texto.startswith("/start") and registro.registrado(chat_id):
                            await hablar(chat_id, BIENVENIDA)
                        else:
                            await hablar(chat_id, registro.iniciar(chat_id))   # pregunta: ¿camionero o cliente?
                        continue
                    if texto.startswith("/boton"):
                        from channels import boton
                        boton.NOMBRES[chat_id] = nombre
                        await hablar(chat_id, "🎙️ Este es tu botón para hablarme sin escribir:\n" + boton.link(chat_id) +
                                     "\n\n1. Ábrelo.\n2. En el menú del navegador toca \"Agregar a pantalla de inicio\".\n"
                                     "3. Listo: tocas el ícono Vuelta Llena, tocas el botón y hablas.")
                        continue
                    if texto.startswith(("/viajes", "/mis_viajes")):
                        from channels import boton
                        await enviar(chat_id, "📒 Tus viajes, la plata que llevas y los km que no hiciste vacío:\n" +
                                     boton.link(chat_id).replace("/boton?", "/mis-viajes?"))
                        continue
                    if voz and not texto:
                        if transcribir:
                            try:
                                texto = (await transcribir(await descargar_archivo(c, voz["file_id"]), "nota.ogg")) or ""
                            except Exception as e:
                                log.warning("No se pudo transcribir la nota de voz: %s", e)
                        if not texto:
                            await hablar(chat_id, "Recibí tu audio, pero todavía no puedo escucharlos. Escríbeme hacia dónde vas, por favor.")
                            continue
                    if not texto:
                        continue
                    if registro.en_curso(chat_id):
                        asyncio.create_task(_turno_registro(chat_id, nombre, texto, al_recibir))
                        continue
                    if not registro.registrado(chat_id):
                        if registro.cliente(chat_id):
                            await hablar(chat_id, "Estás registrado como cliente. Publica tus cargas en el grupo de "
                                                  "cargas y yo te consigo chofer. Si también manejas, escribe /registro.")
                        else:
                            from app.geo import buscar_lugares
                            await hablar(chat_id, registro.iniciar(chat_id, pendiente=texto if buscar_lugares(texto) else None))
                        continue
                    asyncio.create_task(al_recibir(chat_id, nombre, texto))
            except asyncio.CancelledError:
                raise
            except Exception as e:
                log.warning("Telegram getUpdates falló: %s", e)
                await asyncio.sleep(3)
