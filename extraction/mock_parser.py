"""Parser por reglas para mensajes de carga y perfiles de chofer.

Es el modo MOCK_LLM y también el respaldo automático si el LLM falla. Determinista y rápido.
"""
import hashlib
import re
from typing import Optional

from app.geo import buscar_lugares, normalizar
from app.models import Carga, ClasificacionMensaje, Mensaje, PerfilViaje

SPAM = ("vendo", "compro", "se vende", "arriendo", "credito", "neumatico", "seguro", "repuesto", "oferta",
        "promocion", "curso", "gana dinero", "inversion", "link", "http")
SALUDOS = ("buenas", "buenos dias", "hola", "saludos", "bendiciones", "gracias", "feliz", "ok ", "dale", "jaja")
SENALES_CARGA = ("necesito", "nesesito", "necesit", "busco", "se necesita", "carga", "flete", "camion", "rampla",
                 "pallet", "pall", "ton", "urgente", "urgte", "pago", "lucas", "reefer", "cama baja")

TIPOS_CARGA = [
    ("cerezas", "cerezas"), ("cereza", "cerezas"), ("arandano", "arándanos"), ("uva", "uva"),
    ("fruta", "fruta"), ("palta", "paltas"), ("manzana", "manzanas"), ("kiwi", "kiwis"),
    ("vino", "vino"), ("cemento", "cemento"), ("abarrote", "abarrotes"), ("madera", "madera"),
    ("celulosa", "celulosa"), ("harina", "harina"), ("bebida", "bebidas"), ("congelado", "congelados"),
    ("carne", "carne"), ("pollo", "pollo"), ("lacteo", "lácteos"), ("leche", "lácteos"),
    ("fierro", "fierro"), ("maquinaria", "maquinaria"), ("excavadora", "maquinaria"), ("contenedor", "contenedor"),
    ("ceramica", "cerámica"), ("fertilizante", "fertilizante"), ("papel", "papel"), ("cajas", "carga general"),
]
FRIO_PALABRAS = ("reefer", "refriger", "frio", "congelad", "termo", "cadena de frio", "temperatura", "-18", "0 grados")
FRIO_POR_TIPO = {"cerezas", "arándanos", "uva", "fruta", "paltas", "carne", "pollo", "congelados", "lácteos", "kiwis",
                 "manzanas"}
CAMA_BAJA = ("cama baja", "camabaja", "cama-baja", "lowboy")
CAMA_BAJA_POR_TIPO = {"maquinaria"}

_RE_PALLETS = re.compile(r"(\d{1,2})\s*(?:pallets?|palets?|pall?s?|plts?|pltas?)\b")
_RE_TON = re.compile(r"(\d{1,3}(?:[.,]\d+)?)\s*(?:toneladas?|tons?|tn|t)\b")
_RE_LUCAS = re.compile(r"(\d{2,4}(?:[.,]\d+)?)\s*(?:lucas?|luks|mil|k)\b")
_RE_PALOS = re.compile(r"(\d(?:[.,]\d+)?)\s*(?:palos?|millon(?:es)?|mm)\b")
_RE_PESOS = re.compile(r"\$\s*(\d{1,3}(?:\.\d{3})+|\d{4,7})|\b(\d{3}\.\d{3})\b")
_RE_HORA = re.compile(r"\b([01]?\d|2[0-3])(?:[:.]([0-5]\d))\s*(?:hrs?|h)?\b|\b([01]?\d|2[0-3])\s*(?:hrs?|h)\b")
_RE_FONO = re.compile(r"\+?56\s?9\s?\d{4}\s?\d{4}|\b9\s?\d{4}\s?\d{4}\b")


def _contiene(t: str, palabras) -> bool:
    return any(p in t for p in palabras)


def _precio(t: str) -> Optional[int]:
    if m := _RE_PALOS.search(t):
        return int(float(m.group(1).replace(",", ".")) * 1_000_000)
    if m := _RE_LUCAS.search(t):
        return int(float(m.group(1).replace(",", ".")) * 1000)
    if m := _RE_PESOS.search(t):
        return int((m.group(1) or m.group(2)).replace(".", ""))
    if m := re.search(r"\b(?:pago|pagamos|pagan|ofrezco|precio)\s*(\d{2,4})\b(?!\s*(?:pall|ton|kg|km))", t):
        return int(m.group(1)) * 1000   # "pago 700" en el grupo = 700 lucas
    return None


def _hora(t: str) -> Optional[str]:
    t = _RE_PALLETS.sub(" ", t)
    t = _RE_TON.sub(" ", t)
    if m := _RE_HORA.search(t):
        h = int(m.group(3) or m.group(1))
        mins = m.group(2) or "00"
        despues = t[m.end():m.end() + 16]
        if h < 12 and (re.match(r"\s*p\.?\s?m\b", despues) or "de la tarde" in despues
                       or (1 <= h <= 7 and not re.match(r"\s*a\.?\s?m\b", despues) and "manana" not in despues)):
            h += 12                                        # "3:00 p.m." / "a las 3" de un chofer = 15:00
        return f"{h:02d}:{mins}"
    if m := re.search(r"\ba las (\d{1,2})\b", t):
        h = int(m.group(1))
        return f"{h + 12 if 1 <= h <= 7 else h:02d}:00"   # "a las 3" = 15:00
    if "medio dia" in t or "mediodia" in t:
        return "12:00"
    return None


def _ahora() -> str:
    """Hora actual. En la demo se fija con DEMO_HORA para que calce con las cargas del simulador."""
    import datetime
    from app.config import settings
    return settings.DEMO_HORA or datetime.datetime.now().strftime("%H:%M")


def _fecha(t: str) -> Optional[str]:
    if "pasado manana" in t:
        return "pasado mañana"
    if "manana" in t and "en la manana" not in t and "por la manana" not in t:
        return "mañana"
    if "hoy" in t or "urg" in t or "ahora" in t or "altiro" in t:
        return "hoy"
    return None


def _ruta(texto: str) -> tuple[Optional[str], Optional[str]]:
    lugares = [n for _, n in buscar_lugares(texto)]
    sin_rep = []
    for n in lugares:
        if not sin_rep or sin_rep[-1] != n:
            sin_rep.append(n)
    if len(sin_rep) >= 2:
        origen, destino = sin_rep[0], sin_rep[1]
        # "stgo-sn antonio ... carga quilicura": el lugar de retiro manda como origen
        t = normalizar(texto)
        for pos, nombre in buscar_lugares(texto):
            if nombre != destino and re.search(r"\b(carga|cargar|cargamos|carguio|retiro|retira|bodega en|sale de|desde)\s*(en\s*)?$", t[max(0, pos - 14):pos]):
                origen = nombre
        return origen, destino
    if len(sin_rep) == 1:
        t = normalizar(texto)
        pos = t.find(normalizar(sin_rep[0]).split()[0])
        antes = t[max(0, pos - 8):pos]
        if re.search(r"\b(a|pa|para|hacia|hasta|destino)\s*$", antes):
            return None, sin_rep[0]
        return sin_rep[0], None
    return None, None


def id_carga(c: Carga) -> str:
    clave = f"{c.origen}|{c.destino}|{c.tipo_carga}|{c.pallets}|{c.toneladas}|{c.precio}"
    return hashlib.sha1(clave.encode()).hexdigest()[:8]


def extraer_carga(msg: Mensaje) -> ClasificacionMensaje:
    t = normalizar(msg.texto)
    origen, destino = _ruta(msg.texto)
    tiene_ruta = bool(origen or destino)
    pallets = int(m.group(1)) if (m := _RE_PALLETS.search(t)) else None
    ton = float(m.group(1).replace(",", ".")) if (m := _RE_TON.search(t)) else None
    precio = _precio(t)
    tipo = next((nombre for clave, nombre in TIPOS_CARGA if clave in t), None)

    if _contiene(t, SPAM) and not (pallets or ton or tipo):
        return ClasificacionMensaje(tipo="spam")
    senales = sum([tiene_ruta, bool(pallets or ton), bool(tipo), bool(precio), _contiene(t, SENALES_CARGA)])
    if senales < 3 or not (origen and destino):
        if _contiene(t, SPAM):
            return ClasificacionMensaje(tipo="spam")
        if _contiene(t, SALUDOS) or len(t) < 25:
            return ClasificacionMensaje(tipo="saludo")
        return ClasificacionMensaje(tipo="otro")

    fono = _RE_FONO.search(msg.texto)
    empresa = re.search(r"([A-ZÁÉÍÓÚÑ][\wÁÉÍÓÚÑáéíóúñ&.\- ]{2,40}?\s(?:SpA|Ltda\.?|S\.A\.|EIRL))\b", msg.texto)
    carga = Carga(
        mensaje_id=msg.id,
        origen=origen,
        destino=destino,
        fecha=_fecha(t),
        hora=_hora(t),
        tipo_carga=tipo or "carga general",
        pallets=pallets,
        toneladas=ton,
        requiere_frio=_contiene(t, FRIO_PALABRAS) or tipo in FRIO_POR_TIPO,
        requiere_cama_baja=_contiene(t, CAMA_BAJA) or tipo in CAMA_BAJA_POR_TIPO,
        precio=precio,
        contacto=fono.group(0) if fono else empresa.group(1).strip() if empresa else msg.autor,
        texto_original=msg.texto,
        confianza=round(min(1.0, 0.3 + 0.12 * senales + (0.1 if origen and destino else 0)), 2),
    )
    carga.id = id_carga(carga)
    return ClasificacionMensaje(tipo="carga", carga=carga)


_VUELTA = r"\b(traer|traerme|traigo|traermela|devolverme|devuelvo|devolver|de vuelta|de regreso|volverme|vuelvo|volver|regreso|regresar|retorno)\b"


def libre_y_vuelta(texto: str) -> tuple[str, str] | None:
    """Dónde queda libre el chofer y adónde vuelve, cuando lo cuenta como viaje de ida.

    "Voy de Santiago a San Antonio y puedo traerme carga" -> (San Antonio, Santiago)
    "Voy a La Serena, me devuelvo a Santiago"           -> (La Serena, Santiago)
    "Quedo libre en Coquimbo, vuelvo a Santiago"         -> (Coquimbo, Santiago)
    None si no se puede saber con seguridad.
    """
    t = normalizar(texto)
    lugares = buscar_lugares(texto)
    if len({n for _, n in lugares}) < 2:
        return None

    def antes(pos, n=14):
        return t[max(0, pos - n):pos]
    # 1) Lo dice explícito: "quedo libre en X", "descargo en X"
    libre = next((n for p, n in lugares if re.search(r"\b(libre en|descargo en|descargando en|dejo la carga en)\s*$", antes(p, 22))), None)
    # adónde vuelve: el lugar que sigue a "vuelvo a", "devolverme a", "traerme carga a"...
    vuelta = next((n for p, n in lugares if n != libre and re.search(_VUELTA + r"[^,.;]{0,25}\b(a|pa|para|hacia|hasta)\s*$", antes(p, 40))), None)
    if libre:
        return (libre, vuelta or next((n for _, n in lugares if n != libre), None))
    # 2) Viaje de ida + ganas de volver: "voy de A a B ... traerme carga" -> libre en B, vuelve a A
    if not re.search(_VUELTA, t):
        return None
    m = re.search(r"\b(voy|vamos|llevo|llevando|viajo|salgo|saliendo|ando)\b", t)
    if not m:
        return None
    despues = [(p, n) for p, n in lugares if p > m.start()]
    if len(despues) >= 2 and re.search(r"\b(de|desde)\s*$", antes(despues[0][0], 8)) \
            and re.search(r"\b(a|pa|para|hacia|hasta)\s*$", antes(despues[1][0], 8)):
        return (despues[1][1], vuelta if vuelta and vuelta != despues[1][1] else despues[0][1])
    if despues and re.search(r"\b(a|pa|para|hacia|hasta)\s*$", antes(despues[0][0], 8)):
        destino_ida = despues[0][1]
        otro = vuelta if vuelta and vuelta != destino_ida else next((n for _, n in lugares if n != destino_ida), None)
        return (destino_ida, otro) if otro else None
    return None


def extraer_perfil(texto: str) -> PerfilViaje:
    t = normalizar(texto)
    lugares = buscar_lugares(texto)
    origen = destino = None
    for pos, nombre in lugares:
        antes = t[max(0, pos - 30):pos]
        if re.search(r"\b(saliendo|salgo|voy|vamos|rumbo|camino|devuelvo|regreso)\s+(a|pa|para|hacia)\s*$", antes) \
                or re.search(r"(volver|vuelta|regreso|regresar|retorno|pa|para|hacia|hasta|casa en|vivo en)\b[^,.]*$", antes):
            destino = destino or nombre
        else:
            origen = origen or nombre
    if origen and not destino:
        resto = [n for _, n in lugares if n != origen]
        destino = resto[0] if resto else None
    if destino and not origen:
        resto = [n for _, n in lugares if n != destino]
        origen = resto[0] if resto else None
    if lv := libre_y_vuelta(texto):
        origen, destino = lv

    if _contiene(t, CAMA_BAJA):
        tipo = "cama_baja"
    elif _contiene(t, FRIO_PALABRAS):
        tipo = "refrigerado"
    else:
        tipo = "seco"
    pallets = int(m.group(1)) if (m := _RE_PALLETS.search(t)) else None
    ton = float(m.group(1).replace(",", ".")) if (m := _RE_TON.search(t)) else None

    minimo = None
    if m := re.search(r"(?:minimo|min|no menos de|piso)\D{0,12}(.{0,25})", t):
        minimo = _precio(m.group(1))
    minimo = minimo or _precio(t) or 0

    return PerfilViaje(
        origen=origen or "Santiago",
        destino=destino or "San Antonio",
        hora_disponible=_hora(t) or (_ahora() if _contiene(t, ("saliendo", "salgo", "ahora", "altiro")) else "15:00"),
        tipo_camion=tipo,
        capacidad_pallets=pallets,
        capacidad_ton=ton,
        precio_minimo=minimo,
        texto_original=texto,
    )
