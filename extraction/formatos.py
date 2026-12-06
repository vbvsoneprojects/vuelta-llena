"""Formatos guía para que el chofer y el dueño de la carga den los datos que el matching necesita.

Si a alguno le falta algo, el agente se lo pide con un ejemplo concreto en vez de adivinar.
Así los mensajes "sueltos" se convierten en datos comparables y las coincidencias aparecen.
"""
import re

from app.geo import buscar_lugares, normalizar
from app.models import Carga
from extraction import identidad
from extraction.mock_parser import CAMA_BAJA, FRIO_PALABRAS, _RE_PALLETS, _RE_TON, _precio

FORMATO_CHOFER = (
    "Para buscarte la mejor carga de vuelta, mándame estos datos:\n"
    "📍 Dónde quedas libre\n"
    "🏁 Adónde vuelves\n"
    "🕒 A qué hora quedas libre\n"
    "🚛 Tu camión: refrigerado, rampla seca o cama baja\n"
    "📦 Cuánto te cabe: pallets o toneladas\n"
    "🔖 Tu patente (para que el cliente sepa quién llega)\n"
    "💰 Opcional: lo mínimo que aceptas. Si no lo dices, cotizo con tus km, petróleo y peajes.\n\n"
    "Ejemplo: \"Quedo libre en Santiago a las 15:00, vuelvo a San Antonio, "
    "refrigerado 24 pallets, patente HJKL-23\""
)

FORMATO_CLIENTE = (
    "📦 ¿Necesitas camión? Publica tu carga así y Vuelta Llena te consigue chofer en minutos:\n"
    "📍 Desde: comuna de retiro\n"
    "🏁 Hasta: comuna de destino\n"
    "📦 Qué y cuánto: producto + pallets o toneladas\n"
    "🚛 Camión: refrigerado, rampla seca o cama baja\n"
    "🕒 Cuándo: hoy/mañana + hora de carga\n"
    "🏢 Empresa y RUT: para verificarla antes de mandarte un chofer\n\n"
    "No pongas precio: Vuelta Llena te cotiza según la ruta.\n"
    "Ejemplo: \"Buin a San Antonio, 20 pallets de cerezas, refrigerado, hoy 17:00, Frutícola Demo SpA, RUT 11.111.111-1\""
)

_CAMION_PALABRAS = FRIO_PALABRAS + CAMA_BAJA + ("seco", "seca", "rampla", "plano", "plana", "furgon", "sider", "tolva", "batea")
_PEDIDO = re.compile(r"necesit|busco|se requiere|requiero|flete|camion|carga|pallet|toneladas|reefer|rampla|traslad", re.I)


def faltan_chofer(texto: str) -> list[str]:
    """Qué datos le faltan al chofer para poder hacer un buen match."""
    t = normalizar(texto)
    lugares = {n for _, n in buscar_lugares(texto)}
    faltan = []
    if len(lugares) < 2:
        faltan.append("dónde quedas libre y adónde vuelves" if not lugares else "el otro punto (desde dónde o hacia dónde)")
    if not any(p in t for p in _CAMION_PALABRAS):
        faltan.append("tipo de camión (refrigerado, rampla seca o cama baja)")
    if not (_RE_PALLETS.search(t) or _RE_TON.search(t)):
        faltan.append("cuánto te cabe (pallets o toneladas)")
    return faltan


def faltan_carga(c: Carga, texto: str = "") -> list[str]:
    """Qué le falta a un aviso de carga para poder ofrecérselo a un chofer."""
    faltan = []
    if not c.origen or not c.destino:
        faltan.append("desde dónde y hasta dónde")
    if not (c.pallets or c.toneladas):
        faltan.append("cuánto es (pallets o toneladas)")
    if not (c.hora or c.fecha):
        faltan.append("cuándo se carga (hoy/mañana y hora)")
    if not c.rut:
        faltan.append("el RUT de la empresa no es válido, revisa el dígito verificador" if identidad.tiene_rut(texto)
                      else "nombre de la empresa y su RUT (para verificarla)")
    elif not c.empresa:
        faltan.append("la razón social de la empresa (ej: Frutícola Demo SpA)")
    return faltan


def parece_pedido(texto: str) -> bool:
    """Mensaje que habla de mover carga aunque no se haya podido leer como aviso completo."""
    return bool(_PEDIDO.search(normalizar(texto)))


_RE_PATENTE = re.compile(r"\b([A-Z]{4})[\s-]?(\d{2})\b|\b([A-Z]{2})[\s-]?(\d{4})\b")


def patente(texto: str) -> str | None:
    """Patente chilena (BBBB-12 o AB-1234) si el chofer la dijo."""
    m = _RE_PATENTE.search((texto or "").upper())
    if not m:
        return None
    letras, nums = (m.group(1), m.group(2)) if m.group(1) else (m.group(3), m.group(4))
    return f"{letras}-{nums}"


def limpiar_direccion(texto: str) -> str:
    """'Si bodega 5 buin a las 17 horas' -> 'Bodega 5 buin'."""
    t = re.sub(r"^\s*(s[ií]|ok|okey|dale|ya|listo|claro)\b[\s,.:]*", "", texto or "", flags=re.I)
    t = re.sub(r"[\s,]*(a las|a la|tipo|como a las|hora[s]?:?)\s*\d{1,2}([:.]\d{2})?\s*(hrs?|horas?|am|pm)?\.?\s*$", "", t, flags=re.I)
    t = t.strip(" ,.")
    return t[:1].upper() + t[1:] if t else texto
