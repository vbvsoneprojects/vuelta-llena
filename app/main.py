"""FastAPI: API, SSE y archivos del dashboard."""
import asyncio
import logging

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from app.agent import agente
from app.config import ROOT, settings
from app.events import bus, sse
from app.models import Mensaje
from bot.api import router as bot_router
from voice import stt

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
app = FastAPI(title="Vuelta Llena")
DASH = ROOT / "dashboard"
AUDIO = ROOT / "data" / "audio"
AUDIO.mkdir(parents=True, exist_ok=True)
app.mount("/static", StaticFiles(directory=DASH), name="static")
app.mount("/audio", StaticFiles(directory=AUDIO), name="audio")
app.include_router(bot_router)


@app.get("/")
def index():
    return FileResponse(DASH / "index.html")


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


@app.post("/api/chofer/texto")
async def chofer_texto(body: TextoChofer):
    if not body.texto.strip():
        raise HTTPException(400, "Texto vacío")
    await agente.mensaje_chofer(body.texto.strip())
    return {"ok": True}


@app.post("/api/chofer/audio")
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


@app.post("/api/grupo/mensaje")
async def grupo_mensaje(body: MensajeGrupo):
    """Inyecta un mensaje al grupo (para que el jurado escriba una carga en vivo)."""
    nuevo_id = 10_000 + len(agente.mensajes)
    await agente.recibir_mensaje(Mensaje(id=nuevo_id, autor=body.autor, texto=body.texto, hora="ahora"))
    return {"ok": True}


class Velocidad(BaseModel):
    intervalo: float


@app.post("/api/simulador/{accion}")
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


@app.get("/api/config")
def config():
    return {"mock_llm": settings.MOCK_LLM, "mock_voice": settings.MOCK_VOICE, "mock_calls": settings.MOCK_CALLS,
            "llm_activo": not settings.MOCK_LLM and bool(settings.LLM_API_KEY),
            "stt_activo": stt.disponible()}
