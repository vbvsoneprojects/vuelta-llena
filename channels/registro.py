"""Registro del camionero: una sola vez, por chat (texto o voz).

Guarda nombre, RUT, licencia, patente, camión, capacidad y rendimiento. Después, al pedir una vuelta,
el chofer solo dice dónde queda libre, adónde vuelve y a qué hora: el resto sale de su registro.
"""
import re
from typing import Optional

from app import db
from app.geo import normalizar
from extraction import formatos, identidad
from extraction.mock_parser import _RE_PALLETS, _RE_TON

CAMIONES = {"refrigerado": "refrigerado", "seco": "rampla seca", "cama_baja": "cama baja"}

# chat_id -> {"paso": int, "datos": dict, "pendiente": str | None}
_en_curso: dict[str, dict] = {}


def _camion(texto: str) -> Optional[tuple[str, bool]]:
    t = normalizar(texto)
    if "cama baja" in t or "camabaja" in t:
        tipo = "cama_baja"
    elif any(p in t for p in ("refriger", "frio", "reefer", "termo")):
        tipo = "refrigerado"
    elif any(p in t for p in ("seco", "seca", "rampla", "plano", "furgon", "sider", "carga general")):
        tipo = "seco"
    else:
        return None
    simple = any(p in t for p in ("simple", "camion 3/4", "tres cuartos", "rigido", "sin rampla"))
    return tipo, not simple


def _nombre(t: str):
    t = re.sub(r"^(me llamo|soy|mi nombre es)\s+", "", t.strip(), flags=re.I).strip(" .")
    return (t.title(), None) if len(t) >= 3 and not any(c.isdigit() for c in t) else (None, "dime tu nombre y apellido")


def _rut(t: str):
    r = identidad.validar_rut(t)
    if r:
        return r, None
    return None, ("ese RUT no es válido: revisa el dígito verificador" if identidad.tiene_rut(t)
                  else "dime tu RUT con guion y dígito verificador, por ejemplo 12.345.678-5")


def _licencia(t: str):
    c = identidad.licencia(t)
    return (c, None) if c else (None, "dime la clase de tu licencia profesional, por ejemplo A5")


def _patente(t: str):
    p = formatos.patente(t)
    return (p, None) if p else (None, "dime la patente del camión, por ejemplo HJKL-23")


def _tipo(t: str):
    c = _camion(t)
    return (c, None) if c else (None, "dime si es rampla refrigerada, rampla seca o cama baja (o camión simple)")


def _capacidad(t: str):
    n = normalizar(t)
    pal, ton = _RE_PALLETS.search(n), _RE_TON.search(n)
    if not (pal or ton):
        return None, "dime cuánto te cabe, por ejemplo 24 pallets o 26 toneladas"
    return {"pallets": int(pal.group(1)) if pal else None,
            "toneladas": float(ton.group(1).replace(",", ".")) if ton else None}, None


def _rendimiento(t: str):
    n = normalizar(t)
    if any(p in n for p in ("no se", "nose", "no sé", "ni idea", "omitir", "saltar")):
        return 2.6, None
    m = re.search(r"(\d+(?:[.,]\d+)?)", n)
    if m and 1.0 <= float(m.group(1).replace(",", ".")) <= 6.0:
        return float(m.group(1).replace(",", ".")), None
    return None, "dime cuántos kilómetros por litro rinde cargado (por ejemplo 2,6) o di \"no sé\""


PASOS = [
    ("nombre", "¿Cuál es tu nombre y apellido?", _nombre),
    ("rut", "¿Cuál es tu RUT?", _rut),
    ("licencia", "¿Qué clase de licencia profesional tienes? Por ejemplo A4 o A5.", _licencia),
    ("patente", "¿Cuál es la patente del camión?", _patente),
    ("camion", "¿Qué camión es? Rampla refrigerada, rampla seca, cama baja, o camión simple.", _tipo),
    ("capacidad", "¿Cuánto te cabe? Pallets o toneladas.", _capacidad),
    ("rendimiento", "Última: ¿cuántos kilómetros por litro rinde cargado? Si no sabes, di \"no sé\".", _rendimiento),
]


def registrado(chat_id: str) -> Optional[dict]:
    return db.chofer(chat_id)


def en_curso(chat_id: str) -> bool:
    return str(chat_id) in _en_curso


def iniciar(chat_id: str, pendiente: Optional[str] = None) -> str:
    _en_curso[str(chat_id)] = {"paso": 0, "datos": {}, "pendiente": pendiente}
    return ("Antes de buscarte carga te registro una sola vez, así los clientes saben quién llega. "
            "Son 7 preguntas cortas; puedes responder hablando. " + PASOS[0][1])


def responder(chat_id: str, texto: str) -> tuple[str, Optional[dict], Optional[str]]:
    """Procesa una respuesta. Devuelve (lo que el bot dice, ficha si terminó, viaje pendiente si había)."""
    estado = _en_curso[str(chat_id)]
    clave, _, validar = PASOS[estado["paso"]]
    valor, error = validar(texto)
    if error:
        return f"No te entendí bien: {error}.", None, None
    if clave == "camion":
        estado["datos"]["tipo_camion"], estado["datos"]["articulado"] = valor
    elif clave == "capacidad":
        estado["datos"].update({"capacidad_pallets": valor["pallets"], "capacidad_ton": valor["toneladas"]})
    else:
        estado["datos"][clave] = valor
    estado["paso"] += 1
    if estado["paso"] < len(PASOS):
        return PASOS[estado["paso"]][1], None, None

    d = estado["datos"]
    problema = identidad.licencia_sirve(d["licencia"], d["articulado"])
    d.update({"chat_id": str(chat_id), "licencia_ok": problema is None})
    db.guardar_chofer(chat_id, d)
    _en_curso.pop(str(chat_id), None)
    if problema:
        return (f"Guardé tus datos, pero ojo: {problema} (Ley de Tránsito 18.290). Con tu licencia {d['licencia']} "
                "no puedo ofrecerte a clientes. Si me equivoqué, escribe /registro y lo corregimos."), d, None
    return ("Listo, quedaste registrado: " + resumen(d) + ". Ahora solo dime dónde quedas libre, a qué hora "
            "y adónde vuelves."), d, estado["pendiente"]


def resumen(d: dict) -> str:
    cap = " y ".join(x for x in (f"{d['capacidad_pallets']} pallets" if d.get("capacidad_pallets") else "",
                                 f"{d['capacidad_ton']:g} toneladas" if d.get("capacidad_ton") else "") if x)
    return (f"{d['nombre']}, RUT {d['rut']}, licencia {d['licencia']}, {CAMIONES[d['tipo_camion']]}"
            f"{' simple' if not d.get('articulado') else ''} patente {d['patente']}, {cap}")


def completar(texto: str, d: dict) -> str:
    """Agrega al pedido de viaje los datos del registro, para que el agente no se los pida de nuevo."""
    extra = [CAMIONES[d["tipo_camion"]] if d["tipo_camion"] != "seco" else "rampla seca"]
    if d.get("capacidad_pallets"):
        extra.append(f"{d['capacidad_pallets']} pallets")
    if d.get("capacidad_ton"):
        extra.append(f"{d['capacidad_ton']:g} toneladas")
    extra.append(f"patente {d['patente']}")
    return f"{texto}. " + ", ".join(extra)
