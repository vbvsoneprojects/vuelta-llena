"""Rutas HTTP del bot: webhook de WhatsApp (Twilio), simulador de celulares y plataforma del proveedor."""
import logging
from datetime import date, timedelta
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field

from app.config import ROOT, settings
from app.geo import LUGARES, canonico, km_ruta
from bot import nlu
from bot.confianza import ficha_chofer, validar_rut
from bot.consolidacion import choferes_para_pedido
from bot.modelos import Detalle, Pedido
from bot.motor import kpis, motor
from bot.pagos_flujo import DeudaPendiente, resumen_billetera
from bot.tarifas import cotizar, flete_dedicado
from bot.store import DEMO_CHOFER, DEMO_PROVEEDOR, store
from extraction import llm_client
from voice import stt, tts
from whatsapp import twilio_wa

log = logging.getLogger("bot.api")
router = APIRouter()
DASH = ROOT / "dashboard"
TWIML_VACIO = '<?xml version="1.0" encoding="UTF-8"?><Response></Response>'


# ---------- WhatsApp real (Twilio) ----------
@router.post("/whatsapp/webhook")
async def webhook(request: Request):
    form = dict((await request.form()).items())
    if settings.TWILIO_VALIDAR and settings.PUBLIC_BASE_URL:
        url = settings.PUBLIC_BASE_URL.rstrip("/") + "/whatsapp/webhook"
        if not twilio_wa.firma_valida(url, form, request.headers.get("X-Twilio-Signature", "")):
            log.warning("Firma de Twilio inválida: revisa PUBLIC_BASE_URL (%s)", url)
            raise HTTPException(403, "Firma inválida")
    tel = twilio_wa.tel_de(form.get("From", ""))
    nombre = form.get("ProfileName", "")
    texto = (form.get("Body") or "").strip()
    media = form.get("MediaUrl0") if int(form.get("NumMedia", "0") or 0) else None
    tipo = form.get("MediaContentType0", "")
    if not tel:
        return Response(TWIML_VACIO, media_type="application/xml")

    async def procesar():
        if media and tipo.startswith("audio"):
            datos = await twilio_wa.bajar_media(media)
            transcrito = await stt.transcribir(datos, "nota.ogg", tipo) if datos else None
            if transcrito:
                await motor.recibir(tel, transcrito, nombre, es_audio=True)
            else:
                await motor.audio_no_entendido(tel, nombre)
        elif texto:
            await motor.recibir(tel, texto, nombre)

    # Twilio corta a los 15 s: respondemos al tiro y contestamos por la API cuando termine.
    motor._lanzar(procesar())
    return Response(TWIML_VACIO, media_type="application/xml")


# ---------- simulador (dos celulares en el navegador) ----------
class MensajeSim(BaseModel):
    tel: str
    texto: str
    nombre: str = ""


@router.post("/api/wa/mensaje")
async def wa_mensaje(body: MensajeSim):
    if not body.texto.strip():
        raise HTTPException(400, "Texto vacío")
    await motor.recibir(body.tel, body.texto.strip(), body.nombre)
    return {"ok": True}


@router.post("/api/wa/audio")
async def wa_audio(tel: str = Form(...), nombre: str = Form(""), audio: UploadFile = File(...)):
    if not stt.disponible():
        raise HTTPException(503, "La voz está en modo simulado (MOCK_VOICE=true o sin clave de ElevenLabs). "
                                 "Usa los mensajes de ejemplo o escribe.")
    datos = await audio.read()
    texto = await stt.transcribir(datos, audio.filename or "audio.webm", audio.content_type or "audio/webm")
    if not texto:
        raise HTTPException(502, "No se pudo transcribir el audio")
    await motor.recibir(tel, texto, nombre, es_audio=True)
    return {"ok": True, "texto": texto}


@router.get("/api/wa/estado")
def wa_estado():
    return {**store.snapshot(), "kpis": kpis(), "demo": {"chofer": DEMO_CHOFER, "proveedor": DEMO_PROVEEDOR},
            "modos": {"whatsapp": twilio_wa.disponible(), "stt": stt.disponible(), "tts": tts.disponible(),
                      "llm": llm_client.disponible()}}


@router.post("/api/wa/reiniciar")
def wa_reiniciar():
    motor.reiniciar()
    return {"ok": True}


# ---------- plataforma del proveedor ----------
class NuevoPedido(BaseModel):
    proveedor_tel: str
    texto: str


class Aceptar(BaseModel):
    chofer_tel: str


class CambioEstado(BaseModel):
    estado: str
    motivo: str = ""


@router.post("/api/pedidos")
async def crear_pedido(body: NuevoPedido):
    try:
        p, falta = await motor.publicar_desde_plataforma(body.proveedor_tel, body.texto)
    except DeudaPendiente as exc:
        raise HTTPException(402, f"{exc}. Págala para volver a publicar cargas.")
    if falta:
        raise HTTPException(422, "Falta: " + ", ".join(falta))
    return p.model_dump() if p else {}


@router.post("/api/pedidos/{pid}/aceptar")
async def aceptar(pid: str, body: Aceptar):
    p = store.pedidos.get(pid)
    if not p:
        raise HTTPException(404, "No existe ese pedido")
    oferta = next((o for o in p.ofertas if o.chofer_tel == body.chofer_tel and o.estado == "pendiente"), None)
    if not oferta:
        raise HTTPException(409, "Esa oferta ya no está disponible")
    if not await motor.asignar(p, oferta):
        raise HTTPException(409, "No se pudo asignar: el camionero ya no tiene espacio")
    return p.model_dump()


@router.post("/api/pedidos/{pid}/buscar-mas")
async def buscar_mas(pid: str):
    p = store.pedidos.get(pid)
    if not p:
        raise HTTPException(404, "No existe ese pedido")
    n = await motor.buscar_mas(p, avisar_si_nada=False)
    return {"avisados": n}


@router.post("/api/pedidos/{pid}/estado")
async def cambiar_estado(pid: str, body: CambioEstado):
    try:
        p = await motor.cambiar_estado(pid, body.estado, body.motivo)
    except ValueError as exc:
        raise HTTPException(409, str(exc))
    return p.model_dump()


@router.post("/api/pedidos/{pid}/evidencia")
async def evidencia(pid: str, tipo: str = Form(...), archivo: UploadFile = File(...)):
    contenido = await archivo.read()
    if not contenido:
        raise HTTPException(400, "La evidencia está vacía")
    if len(contenido) > 15 * 1024 * 1024:
        raise HTTPException(413, "La evidencia supera 15 MB")
    try:
        p = await motor.registrar_evidencia(pid, tipo, contenido, archivo.filename or "evidencia.bin",
                                            archivo.content_type or "application/octet-stream")
    except ValueError as exc:
        raise HTTPException(409, str(exc))
    return p.model_dump()


@router.get("/api/pedidos/{pid}/evidencias")
def listar_evidencias(pid: str):
    p = store.pedidos.get(pid)
    if not p:
        raise HTTPException(404, "No existe ese pedido")
    return [e.model_dump() | {"url": f"/api/pedidos/{pid}/evidencias/{e.id}"} for e in p.evidencias]


@router.get("/api/pedidos/{pid}/evidencias/{eid}")
def descargar_evidencia(pid: str, eid: str):
    p = store.pedidos.get(pid)
    evidencia = next((e for e in p.evidencias if e.id == eid), None) if p else None
    if not evidencia:
        raise HTTPException(404, "No existe esa evidencia")
    ruta = ROOT / evidencia.ruta
    if not ruta.is_file() or ruta.parent.name != pid:
        raise HTTPException(404, "Archivo de evidencia no disponible")
    return FileResponse(ruta, media_type=evidencia.mime, filename=evidencia.nombre)


@router.post("/api/pedidos/{pid}/acuse")
async def acuse(pid: str):
    try:
        p = await motor.registrar_acuse(pid)
    except ValueError as exc:
        raise HTTPException(409, str(exc))
    return p.model_dump()


@router.get("/api/agenda/{tel}")
def agenda(tel: str):
    pedidos = [p.model_dump() for p in store.lista_pedidos() if p.chofer_tel == tel and
               p.estado in ("asignado", "retirado", "en_transito", "incidencia")]
    pedidos.sort(key=lambda p: (p["estado"] == "incidencia", p.get("hora_retiro") or "99:99", p["creado"]))
    return {"chofer_tel": tel, "pedidos": pedidos, "siguiente": pedidos[0] if pedidos else None}


# ---------- pagos en garantía (simulados) ----------
class Cancelacion(BaseModel):
    quien: str                               # "chofer" o "proveedor"


class Disputa(BaseModel):
    a_favor: str                             # "chofer" o "proveedor"


class FalloTarjeta(BaseModel):
    falla: bool = True


async def _pago(coro):
    try:
        return (await coro).model_dump()
    except ValueError as exc:
        raise HTTPException(409, str(exc))


@router.post("/api/pedidos/{pid}/pagar")
async def pagar_garantia(pid: str):
    return await _pago(motor.pagar_garantia(pid))


@router.post("/api/pedidos/{pid}/cerrar-demo")
async def cerrar_demo(pid: str):
    """Atajo de la demo: retiro + entrega + acuse, para ver cómo se libera el pago."""
    return await _pago(motor.cerrar_viaje_demo(pid))


@router.post("/api/pedidos/{pid}/cancelar")
async def cancelar(pid: str, body: Cancelacion):
    return await _pago(motor.cancelar(pid, body.quien))


@router.post("/api/pedidos/{pid}/disputa")
async def resolver_disputa(pid: str, body: Disputa):
    return await _pago(motor.resolver_disputa(pid, body.a_favor))


@router.post("/api/pagos/liberar-vencidos")
async def liberar_vencidos():
    return {"liberados": await motor.liberar_vencidos()}


@router.get("/api/billetera/{tel}")
def billetera(tel: str):
    u = store.usuarios.get(tel)
    if not u:
        raise HTTPException(404, "No existe ese usuario")
    return resumen_billetera(u)


@router.post("/api/proveedores/{tel}/pagar-deuda")
async def pagar_deuda(tel: str):
    try:
        return {"pagado": await motor.pagar_deuda(tel)}
    except ValueError as exc:
        raise HTTPException(409, str(exc))


@router.post("/api/demo/tarjeta/{tel}")
def demo_tarjeta(tel: str, body: FalloTarjeta):
    """Solo demo: hace que el próximo cobro a la tarjeta de ese proveedor sea rechazado (genera deuda)."""
    u = store.usuarios.get(tel)
    if not u:
        raise HTTPException(404, "No existe ese usuario")
    u.tarjeta_falla = body.falla
    store.persistir()
    motor.publicar_estado()
    return {"tarjeta_falla": u.tarjeta_falla}


# ---------- solicitud de transporte profesional (formulario) ----------
class Solicitud(BaseModel):
    proveedor_tel: str
    origen: str
    destino: str
    peso_kg: int = Field(gt=0)
    volumen_m3: Optional[float] = None
    pallets: Optional[int] = None
    descripcion: str = "carga general"
    precio: Optional[int] = None
    tipo_camion_req: str = ""               # "", seco, refrigerado, cama_baja
    exclusivo: bool = False
    requiere_frio: bool = False
    detalle: Detalle = Field(default_factory=Detalle)
    chofer_tel: Optional[str] = None        # reservar directo con este camionero


def _fecha_txt(iso: str) -> str:
    if not iso:
        return "hoy"
    try:
        d = date.fromisoformat(iso)
    except ValueError:
        return iso
    hoy = date.today()
    return "hoy" if d == hoy else "mañana" if d == hoy + timedelta(days=1) else d.strftime("%d-%m")


def _pedido_desde(s: Solicitud, pid: str = "COT") -> tuple[Pedido, list[str]]:
    errores = []
    origen, destino = canonico(s.origen), canonico(s.destino)
    if not origen:
        errores.append(f"no conozco el origen '{s.origen}'")
    if not destino:
        errores.append(f"no conozco el destino '{s.destino}'")
    if s.detalle.rut and not validar_rut(s.detalle.rut):
        errores.append("el RUT no es válido (revisa el dígito verificador)")
    vol = s.volumen_m3 or (round(s.pallets * 1.5, 1) if s.pallets else round(s.peso_kg / 400, 1))
    req = s.tipo_camion_req if s.tipo_camion_req in ("seco", "refrigerado", "cama_baja") else None
    p = Pedido(id=pid, proveedor_tel=s.proveedor_tel, proveedor_nombre=s.detalle.empresa or s.proveedor_tel,
               descripcion=s.descripcion or "carga general", origen=origen or s.origen, destino=destino or s.destino,
               peso_kg=s.peso_kg, volumen_m3=vol, pallets=s.pallets, precio=s.precio,
               requiere_frio=s.requiere_frio or req == "refrigerado", fecha=_fecha_txt(s.detalle.fecha_retiro),
               tipo_camion_req=req, exclusivo=s.exclusivo, detalle=s.detalle, fuente="Plataforma")
    return p, errores


def _chofer_publico(ch) -> dict:
    """Lo que el proveedor ve del camionero antes de reservar (el teléfono se comparte al confirmar)."""
    cam = ch.camion
    return {"tel": ch.telefono, "nombre": ch.nombre, "tipo": cam.tipo if cam else "", "patente": cam.patente if cam else "",
            "capacidad_kg": cam.capacidad_kg if cam else 0, "volumen_m3": cam.volumen() if cam else 0,
            "ubicacion": ch.ubicacion, "destino": ch.destino, "viajes": ch.viajes, "calificacion": ch.calificacion,
            "ficha": ficha_chofer(ch), "real": not ch.simulado}


@router.get("/api/lugares")
def lugares():
    return sorted(LUGARES)


class Texto(BaseModel):
    texto: str


@router.post("/api/interpretar")
def interpretar(body: Texto):
    """Texto libre ('5 toneladas de fertilizante de Rancagua a San Antonio...') -> campos del formulario."""
    return nlu.pedido(body.texto)


@router.post("/api/cotizar")
def cotizar_solicitud(s: Solicitud):
    p, errores = _pedido_desde(s)
    if errores:
        raise HTTPException(422, "; ".join(errores))
    pedidos = store.lista_pedidos()
    cerca = {c.chofer.telefono for c in choferes_para_pedido(p, store.choferes(), pedidos)}
    resultado = []
    for c in choferes_para_pedido(p, store.choferes(), pedidos, factor_radio=3.0):
        cot = cotizar(c.chofer, p, c.km_a_cargar)
        resultado.append({"chofer": _chofer_publico(c.chofer), "cotizacion": cot, "en_ruta": c.chofer.telefono in cerca,
                          "desvio_km": c.desvio_km})
    resultado.sort(key=lambda r: (not r["en_ruta"], r["cotizacion"]["precio"]))
    return {"km": km_ruta(p.origen, p.destino), "volumen_m3": p.volumen_m3, "dedicado": flete_dedicado(p),
            "recomendados": resultado,
            "referencias": {"diesel_clp_litro": settings.DIESEL_CLP_LITRO, "peaje_clp_km": settings.PEAJE_CLP_KM,
                            "operacion_clp_km": settings.OPERACION_CLP_KM}}


@router.post("/api/solicitudes")
async def crear_solicitud(s: Solicitud):
    p, errores = _pedido_desde(s)
    if errores:
        raise HTTPException(422, "; ".join(errores))
    try:
        pedido, estado = await motor.publicar_solicitud(p, s.chofer_tel)
    except DeudaPendiente as exc:
        raise HTTPException(402, f"{exc}. Págala para volver a publicar cargas.")
    return {"pedido": pedido.model_dump(), "estado": estado}


# ---------- reclamos y métricas ----------
class ReclamoIn(BaseModel):
    razon: str
    severidad: str = "media"
    actor_que_reclama: str = "camionero"
    actor_reclamado: str = "proveedor"
    motivo: str = ""
    evidencia: Optional[list[str]] = None


@router.post("/api/pedidos/{pid}/reclamos")
async def crear_reclamo(pid: str, body: ReclamoIn):
    p = await motor.registrar_reclamo(pid, body.razon, body.severidad, body.actor_que_reclama,
                                      body.actor_reclamado, body.motivo, body.evidencia)
    reclamos = store.reclamos_de(pid)
    return {"pedido": p.model_dump(), "reclamos": [r.model_dump() for r in reclamos]}


@router.get("/api/pedidos/{pid}/reclamos")
def listar_reclamos(pid: str):
    return {"reclamos": [r.model_dump() for r in store.reclamos_de(pid)]}


@router.get("/api/metricas/{tel}")
async def metricas_camionero(tel: str, ventana: str = "hoy"):
    if ventana not in ("hoy", "7d", "30d"):
        raise HTTPException(422, "ventana debe ser hoy, 7d o 30d")
    return await motor.metricas_camionero(tel, ventana)


# ---------- páginas ----------
@router.get("/whatsapp")
def pagina_whatsapp():
    return FileResponse(DASH / "whatsapp.html")


@router.get("/proveedor")
def pagina_proveedor():
    return FileResponse(DASH / "proveedor.html")
