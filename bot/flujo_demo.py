"""Demo visual del flujo completo (página /flujo).

1. El camionero dice por dónde va  -> el asistente (Inkling) lo entiende y lo deja anotado.
2. El proveedor dice qué necesita mover -> el asistente aplica filtros y hace el match si le conviene a ambos.
3. El viaje avanza con evidencia, horas, entrega, acuse y pago liberado.

Todo vive en memoria y está separado del bot de WhatsApp: sirve para mostrar cómo piensa el asistente,
no para operar. Los filtros usan las mismas reglas del bot (rutas reales, cotización con diésel y peajes).
"""
import time
from typing import Optional

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.config import ROOT, settings
from app.geo import buscar_lugares, canonico, km_ruta
from bot import nlu
from bot.confianza import estrellas, ficha_chofer
from bot.modelos import Camion, Interpretacion, Pedido, Usuario
from bot.tarifas import cotizar, redondear
from extraction import llm_client

router = APIRouter()

MIN_CALIFICACION = 4.0
PASOS = [
    ("confirmado", "Trato confirmado", "El asistente avisa a las dos partes y reserva el espacio en el camión."),
    ("pago_garantia", "Pago en garantía", "El proveedor deja el pago retenido: el camionero sale sabiendo que está pagado."),
    ("retiro", "Retiro con evidencia", "El camionero sube la foto de la carga cargada y queda la hora de retiro."),
    ("transito", "En tránsito", "El asistente calcula la hora de llegada y avisa al proveedor."),
    ("entrega", "Entrega con evidencia", "Foto de la entrega y confirmación de quien recibe."),
    ("acuse", "Acuse del proveedor", "El proveedor confirma que llegó todo bien (si no responde en 24 h, se da por recibido)."),
    ("pago", "Pago liberado", "La plata retenida pasa al camionero, menos la comisión de la plataforma."),
]

_estado: dict = {}


def _vacio() -> dict:
    return {"camioneros": [], "cargas": [], "trato": None, "eventos": []}


def _semilla() -> list[dict]:
    """Camioneros que ya estaban registrados, para que se vea cómo el asistente descarta a los que no sirven."""
    def cam(tel, nombre, desde, hasta, kg, largo, viajes, cal, patente, tipo="seco"):
        u = Usuario(telefono=tel, nombre=nombre, rol="chofer", ubicacion=desde, destino=hasta, viajes=viajes,
                    calificacion=cal, camion=Camion(tipo=tipo, largo_m=largo, capacidad_kg=kg, patente=patente))
        return _ficha(u, "Registrado antes")
    return [
        cam("+56900000103", "Marcelo Rojas", "Rancagua", "San Antonio", 24000, 12, 18, 4.8, "KLDT-45"),
        cam("+56900000104", "Patricio Soto", "Santiago", "Valparaíso", 6000, 6, 9, 4.5, "HJRT-21"),
        cam("+56900000105", "Camila Vera", "Quilicura", "Rancagua", 24000, 12, 31, 4.9, "PLXC-90"),
        cam("+56900000106", "Hugo Pérez", "Santiago", "San Antonio", 3000, 5, 4, 4.6, "BTWS-18"),
    ]


def reiniciar() -> None:
    _estado.clear()
    _estado.update(_vacio())
    _estado["camioneros"] = _semilla()


def _evento(quien: str, texto: str) -> None:
    _estado["eventos"].append({"ts": time.time(), "quien": quien, "texto": texto})


def _ficha(u: Usuario, origen: str) -> dict:
    cam = u.camion
    return {"tel": u.telefono, "nombre": u.nombre, "desde": u.ubicacion, "hasta": u.destino,
            "kg": cam.capacidad_kg, "m3": cam.volumen(), "tipo": cam.tipo, "patente": cam.patente,
            "viajes": u.viajes, "calificacion": u.calificacion, "origen": origen,
            "confianza": ficha_chofer(u)["frase"], "supuestos": [], "creado": time.time()}


def _usuario(f: dict) -> Usuario:
    return Usuario(telefono=f["tel"], nombre=f["nombre"], rol="chofer", ubicacion=f["desde"], destino=f["hasta"],
                   viajes=f["viajes"], calificacion=f["calificacion"],
                   camion=Camion(tipo=f["tipo"], volumen_m3=f["m3"], capacidad_kg=f["kg"], patente=f["patente"]))


def _pesos(n: int) -> str:
    return "$" + f"{n:,}".replace(",", ".")


# ---------- 1. camionero ----------
class DichoCamionero(BaseModel):
    texto: str
    nombre: str = "Carlos Mendoza"


@router.post("/api/flujo/camionero")
async def camionero(d: DichoCamionero):
    texto = d.texto.strip()
    if not texto:
        raise HTTPException(422, "Dime por dónde vas")
    i, via = await _entender(texto, "chofer")
    desde, hasta = canonico(i.ubicacion), canonico(i.destino)
    falta = [x for x, v in (("desde dónde sales", desde), ("hacia dónde vas", hasta)) if not v]
    entendido = {"desde": desde, "hasta": hasta, "camion": i.camion.model_dump() if i.camion else None,
                 "intencion": i.intencion, "via": via}
    if falta:
        _evento("asistente", "Me falta saber " + " y ".join(falta))
        return {"ok": False, "falta": falta, "entendido": entendido,
                "respuesta": "Casi. Me falta saber " + " y ".join(falta) + ". ¿Me lo repites?"}
    supuestos = []
    cam = i.camion or Camion()
    if not cam.capacidad_kg:
        cam.capacidad_kg = 24000
        supuestos.append("capacidad 24 toneladas")
    if not cam.volumen():
        cam.largo_m = cam.largo_m or 12
        supuestos.append("rampla de 12 m")
    if not cam.patente:
        cam.patente = "DEMO-" + str(len(_estado["camioneros"]) + 1).zfill(2)
    u = Usuario(telefono=f"+5690000{900 + len(_estado['camioneros'])}", nombre=d.nombre, rol="chofer",
                ubicacion=desde, destino=hasta, viajes=0, calificacion=0.0, camion=cam)
    f = _ficha(u, "Recién dicho")
    f["supuestos"] = supuestos
    f["texto"] = texto
    # si el mismo camionero repite su viaje, queda anotado el último, no dos veces
    _estado["camioneros"] = [c for c in _estado["camioneros"] if not (c["origen"] == "Recién dicho" and c["nombre"] == d.nombre)]
    _estado["camioneros"].append(f)
    _evento("camionero", texto)
    _evento("asistente", f"Anotado: {d.nombre} va de {desde} a {hasta} y le caben {cam.capacidad_kg // 1000} t.")
    resp = (f"Listo, anotado: vas de {desde} a {hasta}"
            f"{' con ' + str(cam.capacidad_kg // 1000) + ' toneladas de capacidad' if cam.capacidad_kg else ''}. "
            "Te aviso apenas haya una carga que te sirva en la ruta.")
    return {"ok": True, "registro": f, "entendido": entendido, "respuesta": resp}


async def _entender(texto: str, rol: str):
    """Lo entiende Inkling; si no responde, las reglas del bot. Devuelve también quién lo entendió, sin disimular."""
    reglas = nlu.interpretar_reglas(texto, rol)
    if llm_client.disponible():
        llm = await llm_client.completar_json(nlu.SYSTEM_LLM.format(rol=rol), texto, Interpretacion)
        if llm is not None:
            for campo in ("ubicacion", "destino", "origen"):       # los lugares los confirma el diccionario de geo
                valor = getattr(llm, campo)
                setattr(llm, campo, canonico(valor) if valor else getattr(reglas, campo))
            if llm.camion and llm.camion.tipo == "cama_baja" and "cama" not in texto.lower():
                llm.camion.tipo = "seco"                          # "rampla" no es cama baja
            return llm, "Inkling 2 Mini"
    if rol == "chofer":                                          # "voy de X a Y": el primer lugar es la salida
        lugares = [n for _, n in buscar_lugares(texto)]
        if len(lugares) >= 2 and not (reglas.ubicacion and reglas.destino and reglas.ubicacion != reglas.destino):
            reglas.ubicacion, reglas.destino = lugares[0], lugares[-1]
    return reglas, "reglas (sin IA conectada)"


def _motor() -> str:
    return "Inkling 2 Mini" if llm_client.disponible() else "reglas (sin IA conectada)"


# ---------- 2. proveedor y match ----------
class DichoProveedor(BaseModel):
    texto: str
    empresa: str = "Tu empresa"


def _filtros(ch: Usuario, p: Pedido) -> dict:
    """Los cinco filtros que mira el asistente. Cada uno dice si pasa y por qué, en palabras simples."""
    fs = []
    cam = ch.camion
    # 1. ruta
    a_cargar = km_ruta(ch.ubicacion, p.origen)
    cargado = km_ruta(p.origen, p.destino)
    directo = km_ruta(ch.ubicacion, ch.destino)
    a_casa = km_ruta(p.destino, ch.destino)
    desvio, ok_ruta, det = None, False, "no puedo calcular la ruta"
    if None not in (a_cargar, cargado, directo, a_casa):
        desvio = max(0.0, round(a_cargar + cargado + a_casa - directo, 1))
        ok_ruta = desvio <= settings.MAX_DESVIO_KM and a_casa <= directo + 5
        det = (f"desvío de {desvio:.0f} km sobre su ruta (máximo {settings.MAX_DESVIO_KM:.0f})" if ok_ruta else
               f"la carga va hacia {p.destino}, que lo aleja de {ch.destino}" if a_casa > directo + 5 else
               f"se desvía {desvio:.0f} km, más del máximo ({settings.MAX_DESVIO_KM:.0f})")
    fs.append({"clave": "ruta", "titulo": "Va en la misma dirección", "ok": ok_ruta, "detalle": det})
    # 2. capacidad
    cap_m3 = cam.volumen() or 0
    ok_cap = p.peso_kg <= cam.capacidad_kg and (p.volumen_m3 or 0) <= cap_m3
    fs.append({"clave": "capacidad", "titulo": "La carga cabe", "ok": ok_cap,
               "detalle": (f"{p.peso_kg / 1000:g} t de {cam.capacidad_kg / 1000:g} t libres" if ok_cap else
                           f"pesa {p.peso_kg / 1000:g} t y solo le caben {cam.capacidad_kg / 1000:g} t"
                           if p.peso_kg > cam.capacidad_kg else "no cabe por volumen")})
    # 3. tipo de camión
    ok_tipo = not (p.requiere_frio and cam.tipo != "refrigerado")
    fs.append({"clave": "tipo", "titulo": "Camión adecuado", "ok": ok_tipo,
               "detalle": "necesita frío y el camión lo tiene" if p.requiere_frio and ok_tipo else
               "la carga necesita frío y su camión no es refrigerado" if not ok_tipo else "no requiere un camión especial"})
    # 4. precio: cuenta para los dos
    cot = cotizar(ch, p, a_cargar or 0) if a_cargar is not None and cargado is not None else None
    acuerdo, ok_precio, det = None, False, "sin datos"
    if cot:
        piso = redondear(cot["costo_tramo"] * cot["parte_pct"] / 100 * 1.05, 1000)
        pedido = p.precio
        if pedido is None or pedido >= cot["precio"]:
            acuerdo, ok_precio = cot["precio"], True
            det = f"cobra {_pesos(acuerdo)}" + (f" y el proveedor ofrece {_pesos(pedido)}" if pedido else "")
        elif pedido >= piso:
            acuerdo, ok_precio = min(pedido, redondear((pedido + cot["precio"]) / 2, 5000)), True
            det = f"él pide {_pesos(cot['precio'])}, el proveedor ofrece {_pesos(pedido)}: se cierra en {_pesos(acuerdo)}"
        else:
            det = f"el proveedor ofrece {_pesos(pedido)} y el viaje le cuesta al camionero al menos {_pesos(piso)}"
    fs.append({"clave": "precio", "titulo": "Conviene a los dos", "ok": ok_precio, "detalle": det})
    # 5. confianza del camionero
    ok_conf = ch.viajes == 0 or ch.calificacion >= MIN_CALIFICACION
    fs.append({"clave": "confianza", "titulo": "Camionero confiable", "ok": ok_conf,
               "detalle": ficha_chofer(ch)["frase"] if ch.viajes else "camionero nuevo: número y patente verificados"})
    return {"filtros": fs, "ok": all(f["ok"] for f in fs), "cot": cot, "acuerdo": acuerdo,
            "desvio": desvio, "km_a_cargar": a_cargar}


@router.post("/api/flujo/proveedor")
async def proveedor(d: DichoProveedor):
    texto = d.texto.strip()
    if not texto:
        raise HTTPException(422, "Cuéntame qué necesitas mover")
    i, via = await _entender(texto, "proveedor")
    origen, destino = canonico(i.origen), canonico(i.destino)
    falta = [x for x, v in (("de dónde sale", origen), ("adónde va", destino), ("cuánto pesa", i.peso_kg)) if not v]
    entendido = {"origen": origen, "destino": destino, "peso_kg": i.peso_kg, "volumen_m3": i.volumen_m3,
                 "descripcion": i.descripcion, "precio": i.precio, "frio": i.requiere_frio, "fecha": i.fecha or "hoy",
                 "via": via}
    _evento("proveedor", texto)
    if falta:
        _evento("asistente", "Me falta saber " + ", ".join(falta))
        return {"ok": False, "falta": falta, "entendido": entendido,
                "respuesta": "Para buscarte camionero me falta saber " + ", ".join(falta) + "."}
    p = Pedido(id=f"C-{len(_estado['cargas']) + 1:03d}", proveedor_tel="+56900000999", proveedor_nombre=d.empresa,
               descripcion=i.descripcion or "carga general", origen=origen, destino=destino, peso_kg=i.peso_kg,
               volumen_m3=i.volumen_m3, requiere_frio=i.requiere_frio, precio=i.precio, fecha=i.fecha or "hoy")
    analisis = []
    for f in _estado["camioneros"]:
        r = _filtros(_usuario(f), p)
        analisis.append({"camionero": f, "filtros": r["filtros"], "ok": r["ok"], "acuerdo": r["acuerdo"],
                         "desvio": r["desvio"], "cot": r["cot"], "km_a_cargar": r["km_a_cargar"]})
    buenos = sorted((a for a in analisis if a["ok"]), key=lambda a: (a["desvio"], a["acuerdo"]))
    carga = {"id": p.id, "pedido": p.model_dump(include={"id", "descripcion", "origen", "destino", "peso_kg",
                                                         "volumen_m3", "requiere_frio", "precio", "fecha"}),
             "empresa": d.empresa, "texto": texto}
    _estado["cargas"].append(carga)
    if not buenos:
        _evento("asistente", f"Revisé {len(analisis)} camioneros y ninguno calza con {origen} → {destino}.")
        return {"ok": True, "match": None, "entendido": entendido, "carga": carga, "analisis": analisis,
                "respuesta": f"Revisé {len(analisis)} camioneros y por ahora ninguno calza. Sigo buscando y te aviso."}
    mejor = buenos[0]
    _estado["trato"] = _crear_trato(p, mejor)
    ch = mejor["camionero"]
    _evento("asistente", f"Match: {ch['nombre']} lleva la carga {p.id} por {_pesos(mejor['acuerdo'])}.")
    resp = (f"Encontré a {ch['nombre']} ({estrellas(ch['calificacion']) if ch['viajes'] else 'nuevo'}), "
            f"que ya va hacia {ch['hasta']}. Lleva tu carga por {_pesos(mejor['acuerdo'])}, "
            f"con un desvío de solo {mejor['desvio']:.0f} km. ¿Cerramos?")
    return {"ok": True, "match": _publico(mejor), "entendido": entendido, "carga": carga, "analisis": analisis,
            "trato": _estado["trato"], "respuesta": resp}


def _publico(a: dict) -> dict:
    return {"camionero": a["camionero"], "acuerdo": a["acuerdo"], "desvio": a["desvio"], "cot": a["cot"]}


def _crear_trato(p: Pedido, a: dict) -> dict:
    cot = a["cot"]
    total = a["acuerdo"]
    comision = int(round(total * settings.COMISION_PCT / 100))
    dedicado = cot["dedicado"] if cot else None
    return {"id": "T-" + p.id[2:], "carga": p.id, "camionero": a["camionero"]["nombre"], "tel": a["camionero"]["tel"],
            "origen": p.origen, "destino": p.destino, "descripcion": p.descripcion, "total": total,
            "comision": comision, "neto": total - comision, "ahorro": max(0, (dedicado or 0) - total),
            "km": cot["km_con_carga"] if cot else None, "km_a_retiro": a["km_a_cargar"],
            "pasos": [], "paso": 0, "creado": time.time()}


# ---------- 3. el viaje ----------
@router.post("/api/flujo/avanzar")
async def avanzar():
    t = _estado.get("trato")
    if not t:
        raise HTTPException(409, "Todavía no hay un trato: primero haz el match")
    if t["paso"] >= len(PASOS):
        raise HTTPException(409, "El viaje ya terminó")
    clave, titulo, desc = PASOS[t["paso"]]
    ahora = time.time()
    km = t.get("km") or 100
    extra = {
        "confirmado": f"{t['camionero']} confirma. Viaje {t['id']}: {t['origen']} → {t['destino']}.",
        "pago_garantia": f"{_pesos(t['total'])} retenidos en garantía (comisión {settings.COMISION_PCT:g}% = {_pesos(t['comision'])}).",
        "retiro": f"Evidencia: foto_retiro_{t['id']}.jpg · hora real de retiro registrada.",
        "transito": f"{km:.0f} km · llegada estimada en {max(1, round(km / 60 * 60))} min.",
        "entrega": f"Evidencia: foto_entrega_{t['id']}.jpg · recibió: encargado de bodega.",
        "acuse": "El proveedor confirma: carga completa y sin daños.",
        "pago": f"{t['camionero']} recibe {_pesos(t['neto'])}.",
    }[clave]
    t["pasos"].append({"clave": clave, "titulo": titulo, "descripcion": desc, "detalle": extra, "ts": ahora,
                       "evidencia": clave in ("retiro", "entrega")})
    t["paso"] += 1
    _evento("asistente", f"{titulo}: {extra}")
    return t


@router.get("/api/flujo/estado")
def estado():
    if not _estado:
        reiniciar()
    return {**_estado, "pasos_totales": [{"clave": c, "titulo": t, "descripcion": d} for c, t, d in PASOS],
            "ia": _motor()}


@router.post("/api/flujo/reiniciar")
def reiniciar_demo():
    reiniciar()
    return {"ok": True}


@router.get("/flujo")
def pagina():
    return FileResponse(ROOT / "dashboard" / "flujo.html")


reiniciar()
