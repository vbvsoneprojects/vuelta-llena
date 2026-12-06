"""Geografía aproximada de Chile (zona central con detalle, y las ciudades grandes del norte y del sur). Sin APIs de rutas: haversine x factor de camino."""
import math
import re
import unicodedata
from typing import Optional

FACTOR_RUTA = 1.25  # línea recta -> camino aproximado

# nombre canónico: (lat, lon)
LUGARES: dict[str, tuple[float, float]] = {
    "Santiago": (-33.4489, -70.6693),
    "Quilicura": (-33.3600, -70.7300),
    "Pudahuel": (-33.4400, -70.7600),
    "Maipú": (-33.5100, -70.7570),
    "Lo Espejo": (-33.5200, -70.6900),
    "San Bernardo": (-33.5930, -70.7000),
    "Buin": (-33.7320, -70.7420),
    "Paine": (-33.8070, -70.7400),
    "Lampa": (-33.2850, -70.8760),
    "Colina": (-33.2000, -70.6700),
    "Renca": (-33.4050, -70.7280),
    "Cerrillos": (-33.4950, -70.7150),
    "Estación Central": (-33.4600, -70.6980),
    "Quinta Normal": (-33.4280, -70.6970),
    "Puente Alto": (-33.6110, -70.5750),
    "La Florida": (-33.5220, -70.5980),
    "Talagante": (-33.6650, -70.9280),
    "Peñaflor": (-33.6060, -70.8770),
    "Padre Hurtado": (-33.5700, -70.8000),
    "Melipilla": (-33.6890, -71.2150),
    "Curacaví": (-33.4060, -71.1330),
    "Casablanca": (-33.3190, -71.4100),
    "San Antonio": (-33.5930, -71.6130),
    "Cartagena": (-33.5530, -71.6060),
    "Llolleo": (-33.6170, -71.6100),
    "Santo Domingo": (-33.6360, -71.6290),
    "Valparaíso": (-33.0472, -71.6127),
    "Viña del Mar": (-33.0245, -71.5518),
    "Quilpué": (-33.0480, -71.4420),
    "Quillota": (-32.8800, -71.2490),
    "La Calera": (-32.7870, -71.2040),
    "Los Andes": (-32.8330, -70.5980),
    "San Felipe": (-32.7500, -70.7250),
    "Rancagua": (-34.1700, -70.7400),
    "Machalí": (-34.1800, -70.6500),
    "Graneros": (-34.0650, -70.7270),
    "Rengo": (-34.4020, -70.8580),
    "San Fernando": (-34.5850, -70.9890),
    "Santa Cruz": (-34.6390, -71.3650),
    "Curicó": (-34.9850, -71.2390),
    "Molina": (-35.1140, -71.2820),
    "Talca": (-35.4260, -71.6550),
    "Linares": (-35.8460, -71.5930),
    "Chillán": (-36.6060, -72.1030),
    "Concepción": (-36.8270, -73.0500),
    # Norte (Ruta 5 Norte)
    "Los Vilos": (-31.9110, -71.5100),
    "Illapel": (-31.6340, -71.1650),
    "Ovalle": (-30.6015, -71.1990),
    "Coquimbo": (-29.9533, -71.3436),
    "La Serena": (-29.9027, -71.2519),
    "Vallenar": (-28.5750, -70.7590),
    "Copiapó": (-27.3668, -70.3322),
    "Antofagasta": (-23.6509, -70.3975),
    "Calama": (-22.4560, -68.9290),
    "Iquique": (-20.2141, -70.1524),
    "Arica": (-18.4783, -70.3126),
    # Sur
    "Talcahuano": (-36.7249, -73.1168),
    "Los Ángeles": (-37.4690, -72.3540),
    "Temuco": (-38.7359, -72.5904),
    "Valdivia": (-39.8142, -73.2459),
    "Osorno": (-40.5739, -73.1336),
    "Puerto Montt": (-41.4689, -72.9411),
}

# abreviaciones y formas como se escriben en los grupos (ya normalizadas: minúsculas, sin tildes)
ALIAS_EXTRA: dict[str, str] = {
    "stgo": "Santiago", "sgo": "Santiago", "scl": "Santiago", "santiago centro": "Santiago", "stgo centro": "Santiago",
    "sn antonio": "San Antonio", "s antonio": "San Antonio", "s. antonio": "San Antonio", "sanantonio": "San Antonio",
    "san anto": "San Antonio", "puerto san antonio": "San Antonio", "pto san antonio": "San Antonio",
    "valpo": "Valparaíso", "puerto valpo": "Valparaíso",
    "vina": "Viña del Mar", "vina del mar": "Viña del Mar",
    "rgua": "Rancagua", "rcgua": "Rancagua",
    "sn bernardo": "San Bernardo", "san bdo": "San Bernardo",
    "est central": "Estación Central", "estacion central": "Estación Central",
    "sn felipe": "San Felipe", "sn fernando": "San Fernando",
    "lo espejo": "Lo Espejo", "p alto": "Puente Alto",
    "calera": "La Calera", "chillan": "Chillán", "conce": "Concepción",
    "serena": "La Serena", "la serena": "La Serena", "copiapo": "Copiapó", "antofa": "Antofagasta",
    "pto montt": "Puerto Montt", "p montt": "Puerto Montt", "los angeles": "Los Ángeles",
}


def normalizar(texto: str) -> str:
    t = unicodedata.normalize("NFKD", texto.lower())
    t = "".join(c for c in t if not unicodedata.combining(c))
    t = re.sub(r"[\"“”«»]", "", t)          # la transcripción a veces pone comillas: 24 "pallets"
    return re.sub(r"\s+", " ", t).strip()


ALIASES: dict[str, str] = {normalizar(n): n for n in LUGARES}
ALIASES.update(ALIAS_EXTRA)
_ALIAS_ORDENADOS = sorted(ALIASES, key=len, reverse=True)
_PATRON = re.compile(r"(?<![a-z])(" + "|".join(re.escape(a) for a in _ALIAS_ORDENADOS) + r")(?![a-z])")


def buscar_lugares(texto: str) -> list[tuple[int, str]]:
    """Lugares mencionados en el texto, en orden de aparición: [(posición, nombre canónico)]."""
    t = normalizar(texto)
    return [(m.start(), ALIASES[m.group(1)]) for m in _PATRON.finditer(t)]


def canonico(nombre: Optional[str]) -> Optional[str]:
    if not nombre:
        return None
    if nombre in LUGARES:
        return nombre
    n = normalizar(nombre)
    if n in ALIASES:
        return ALIASES[n]
    encontrados = buscar_lugares(nombre)
    return encontrados[0][1] if encontrados else None


def coords(nombre: str) -> Optional[tuple[float, float]]:
    c = canonico(nombre)
    return LUGARES.get(c) if c else None


def haversine_km(a: tuple[float, float], b: tuple[float, float]) -> float:
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371 * math.asin(math.sqrt(h))


def km_ruta(origen: str, destino: str) -> Optional[float]:
    """Distancia aproximada por camino entre dos lugares conocidos; None si alguno no se conoce."""
    a, b = coords(origen), coords(destino)
    if a is None or b is None:
        return None
    return round(haversine_km(a, b) * FACTOR_RUTA, 1)
