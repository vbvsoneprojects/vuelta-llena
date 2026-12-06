"""FastAPI: API, SSE y archivos del dashboard."""
import asyncio
import logging
import time

from fastapi import Depends, FastAPI, File, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.agent import agente
from app.config import ROOT, settings
from app.events import bus, sse
from app.models import Mensaje
from voice import stt
from whatsapp import twilio_wa
from channels import telegram

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)   # sus logs incluyen la URL con el token del bot
app = FastAPI(title="Vuelta Llena")
DASH = ROOT / "dashboard"
AUDIO = ROOT / "data" / "audio"
AUDIO.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=DASH), name="static")
app.mount("/audio", StaticFiles(directory=AUDIO), name="audio")


def admin(x_admin_token: str = Header("")):
    """Controles de la demo: abiertos en local, protegidos con ADMIN_TOKEN cuando está publicado."""
    if settings.ADMIN_TOKEN and x_admin_token != settings.ADMIN_TOKEN:
        raise HTTPException(401, "Solo el equipo puede controlar la demo")


# ---------- Botón de voz del chofer (pantalla de inicio del celular) ----------
from channels import boton  # noqa: E402


def _chofer(t: str) -> str:
    chat_id = boton.chat_de(t)
    if not chat_id:
        raise HTTPException(401, "Link no válido: pídele tu botón al bot con /boton")
    return chat_id


@app.get("/boton")
def boton_pagina():
    return FileResponse(DASH / "boton.html")


@app.get("/boton/manifest.json")
def boton_manifest(t: str = ""):
    return {"name": "Vuelta Llena", "short_name": "Vuelta Llena", "display": "standalone",
            "start_url": f"/boton?t={t}", "background_color": "#0b1f17", "theme_color": "#0b6e4f",
            "icons": [{"src": "/boton/icono.png", "sizes": "192x192", "type": "image/png"},
                      {"src": "/boton/icono-512.png", "sizes": "512x512", "type": "image/png"}]}


@app.get("/boton/icono.png")
def boton_icono():
    return Response(boton.icono_png(192), media_type="image/png", headers={"Cache-Control": "max-age=86400"})


@app.get("/boton/icono-512.png")
def boton_icono_grande():
    return Response(boton.icono_png(512), media_type="image/png", headers={"Cache-Control": "max-age=86400"})


@app.post("/api/boton/audio")
async def boton_audio(t: str = "", audio: UploadFile = File(...)):
    chat_id = _chofer(t)
    if not stt.disponible():
        raise HTTPException(503, "La voz no está activa ahora; escríbele al bot por Telegram")
    texto = await stt.transcribir(await audio.read(), audio.filename or "voz.webm")
    if not texto:
        raise HTTPException(422, "No te escuché bien, intenta de nuevo")
    asyncio.create_task(agente.mensaje_chofer(texto, canal="telegram", numero=chat_id, nombre=boton.NOMBRES.get(chat_id)))
    return {"ok": True, "texto": texto}


class TextoBoton(BaseModel):
    texto: str


@app.post("/api/boton/texto")
async def boton_texto(body: TextoBoton, t: str = ""):
    chat_id = _chofer(t)
    asyncio.create_task(agente.mensaje_chofer(body.texto, canal="telegram", numero=chat_id, nombre=boton.NOMBRES.get(chat_id)))
    return {"ok": True}


@app.get("/api/boton/estado")
def boton_estado(t: str = ""):
    chat_id = _chofer(t)
    if agente.chofer_tg != chat_id:
        return {"estado": None, "mensajes": []}
    msgs = [{"texto": m["texto"], "audio": m.get("audio"), "ts": m["ts"]} for m in agente.chat_chofer if m["rol"] == "agente"]
    return {"estado": agente.estado, "mensajes": msgs[-5:]}


@app.get("/mis-viajes")
def mis_viajes_pagina():
    return FileResponse(DASH / "viajes.html")


@app.get("/api/boton/viajes")
def mis_viajes(t: str = ""):
    """Viajes del chofer dueño del link: plata ganada, km que no hizo vacío y CO₂ evitado."""
    from app import db
    chat_id = _chofer(t)
    vs = db.viajes_de(chat_id)
    mes = time.strftime("%Y-%m")
    ficha = db.chofer(chat_id) or {}
    return {
        "nombre": ficha.get("nombre") or boton.NOMBRES.get(chat_id), "patente": ficha.get("patente"),
        "total": sum(v["precio_final"] or 0 for v in vs),
        "mes": sum(v["precio_final"] or 0 for v in vs if time.strftime("%Y-%m", time.localtime(v["ts"])) == mes),
        "viajes": len(vs), "km": round(sum(v["km_evitados"] or 0 for v in vs)), "co2": round(sum(v["co2_kg"] or 0 for v in vs)),
        "lista": vs[:50],
    }


@app.get("/ejemplo")
def ejemplo():
    """Cómo se registran cliente y camionero, y cómo se cierra el trato (para la presentación)."""
    return FileResponse(DASH / "ejemplo.html")


@app.get("/registros")
def registros_pagina():
    return FileResponse(DASH / "registros.html")


@app.get("/api/registros", dependencies=[Depends(admin)])
def registros():
    """Choferes y clientes registrados por el bot (con RUT: solo el equipo)."""
    from app import db
    return {"choferes": db.choferes(), "clientes": db.clientes()}


@app.delete("/api/registros/{tipo}/{clave}", dependencies=[Depends(admin)])
def borrar_registro(tipo: str, clave: str):
    """Borra un chofer o cliente: la próxima vez que le escriba al bot, se registra de nuevo."""
    from app import db
    from channels import registro
    if tipo not in ("choferes", "clientes"):
        raise HTTPException(404, "tipo debe ser choferes o clientes")
    if not db.borrar_registro(tipo, clave):
        raise HTTPException(404, "No hay registro con ese id")
    registro._en_curso.pop(str(clave), None)
    if tipo == "choferes" and agente.chofer_tg == str(clave):
        agente._cambiar_chofer()
        agente.chofer_tg = None
    return {"ok": True}


@app.get("/health")
def health():
    return {"ok": True, "estado": agente.estado}


@app.get("/qr.svg")
def qr():
    """QR al bot de Telegram para que el jurado haga de chofer desde su propio celular."""
    import io
    import qrcode
    import qrcode.image.svg
    buf = io.BytesIO()
    qrcode.make(f"https://t.me/{settings.TELEGRAM_BOT_USER}", image_factory=qrcode.image.svg.SvgPathFillImage, box_size=12, border=1).save(buf)
    return Response(buf.getvalue(), media_type="image/svg+xml")


@app.on_event("startup")
async def _arrancar_canales():
    async def al_recibir(chat_id: str, nombre: str, texto: str):
        await agente.mensaje_chofer(texto, canal="telegram", numero=chat_id, nombre=nombre)
    if settings.AUTOPLAY and not agente.modo_real:
        agente.reproductor.iniciar()
    app.state.telegram = asyncio.create_task(
        telegram.escuchar(al_recibir, stt.transcribir if stt.disponible() else None,
                          al_recibir_grupo=agente.mensaje_grupo_telegram))


@app.get("/")
def index():
    return FileResponse(DASH / "index.html")


@app.get("/landing")
def landing():
    """Página de presentación (Three.js): el problema, la solución y cómo probarla."""
    return FileResponse(DASH / "landing.html")


@app.get("/api/estado")
def estado():
    from app.events import _plano
    return _plano(agente.snapshot())


@app.get("/api/eventos")
async def eventos():
    q = bus.subscribe()

    async def stream():
        try:
            yield sse({"seq": 0, "tipo": "snapshot", "data": _snapshot()})
            while True:
                try:
                    ev = await asyncio.wait_for(q.get(), timeout=15)
                    yield sse(ev)
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
        finally:
            bus.unsubscribe(q)

    return StreamingResponse(stream(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


def _snapshot():
    from app.events import _plano
    return _plano(agente.snapshot())


class TextoChofer(BaseModel):
    texto: str


@app.post("/api/chofer/texto", dependencies=[Depends(admin)])
async def chofer_texto(body: TextoChofer):
    if not body.texto.strip():
        raise HTTPException(400, "Texto vacío")
    await agente.mensaje_chofer(body.texto.strip())
    return {"ok": True}


@app.post("/api/chofer/audio", dependencies=[Depends(admin)])
async def chofer_audio(audio: UploadFile = File(...)):
    if not stt.disponible():
        raise HTTPException(503, "Voz en modo mock: usa el texto de ejemplo")
    datos = await audio.read()
    texto = await stt.transcribir(datos, audio.filename or "audio.webm")
    if not texto:
        raise HTTPException(502, "No se pudo transcribir el audio")
    await agente.mensaje_chofer(texto)
    return {"ok": True, "texto": texto}


class MensajeGrupo(BaseModel):
    autor: str = "Jurado"
    texto: str


@app.post("/api/grupo/mensaje", dependencies=[Depends(admin)])
async def grupo_mensaje(body: MensajeGrupo):
    """Inyecta un mensaje al grupo (para que el jurado escriba una carga en vivo)."""
    nuevo_id = 10_000 + len(agente.mensajes)
    await agente.recibir_mensaje(Mensaje(id=nuevo_id, autor=body.autor, texto=body.texto, hora="ahora"))
    return {"ok": True}


class Velocidad(BaseModel):
    intervalo: float


@app.post("/api/simulador/{accion}", dependencies=[Depends(admin)])
async def simulador(accion: str, body: Velocidad | None = None):
    r = agente.reproductor
    if accion == "iniciar":
        r.iniciar()
    elif accion == "pausar":
        r.pausar()
    elif accion == "velocidad" and body:
        r.velocidad(body.intervalo)
    elif accion == "reiniciar":
        agente.reset()
    else:
        raise HTTPException(404, "Acción desconocida")
    return r.estado()


class Modo(BaseModel):
    real: bool


@app.post("/api/modo", dependencies=[Depends(admin)])
def cambiar_modo(body: Modo):
    """Real: solo el grupo de Telegram y negociación real. Simulado: los 80 mensajes de ejemplo."""
    agente.set_modo_real(body.real)
    if not body.real and settings.AUTOPLAY:
        agente.reproductor.iniciar()
    return {"modo_real": agente.modo_real}


@app.get("/api/config")
def config():
    return {"mock_llm": settings.MOCK_LLM, "mock_voice": settings.MOCK_VOICE, "mock_calls": settings.MOCK_CALLS,
            "llm_activo": not settings.MOCK_LLM and bool(settings.LLM_API_KEY),
            "stt_activo": stt.disponible(), "admin_requerido": bool(settings.ADMIN_TOKEN),
            "bot": settings.TELEGRAM_BOT_USER if telegram.disponible() else None}


# ---------- WhatsApp del chofer (Twilio) ----------
TWIML_VACIO = '<?xml version="1.0" encoding="UTF-8"?><Response></Response>'
log = logging.getLogger("webhook")


@app.post("/webhooks/whatsapp")
async def whatsapp_webhook(request: Request):
    """Twilio llama aquí cada vez que el chofer escribe o manda un audio al número del agente."""
    params = {k: v for k, v in (await request.form()).items()}
    url = (settings.PUBLIC_BASE_URL.rstrip("/") + request.url.path) if settings.PUBLIC_BASE_URL else str(request.url)
    if settings.TWILIO_AUTH_TOKEN and not twilio_wa.validar_firma(url, params, request.headers.get("X-Twilio-Signature", "")):
        log.warning("Firma de Twilio inválida para %s (¿PUBLIC_BASE_URL coincide con la URL de ngrok?)", url)
        raise HTTPException(403, "Firma inválida")

    numero = params.get("From", "")
    texto = (params.get("Body") or "").strip()
    n_media = int(params.get("NumMedia") or 0)
    if n_media:
        tipo = params.get("MediaContentType0", "")
        log.info("Media recibida de %s: %s", twilio_wa.enmascarar(numero), tipo)
        if tipo.startswith("audio"):
            if stt.disponible():
                try:
                    datos = await twilio_wa.descargar_media(params["MediaUrl0"])
                    texto = (await stt.transcribir(datos, "nota_de_voz.ogg")) or texto
                except Exception as e:
                    log.warning("No se pudo transcribir el audio: %s", e)
            if not texto:
                await twilio_wa.enviar(numero, "Recibí tu audio, pero todavía no puedo escucharlos. Escríbeme hacia dónde vas, por favor.")
                return Response(TWIML_VACIO, media_type="application/xml")
    if texto:
        asyncio.create_task(agente.mensaje_chofer(texto, canal="whatsapp", numero=numero))
    return Response(TWIML_VACIO, media_type="application/xml")
