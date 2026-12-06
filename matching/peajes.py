"""Peajes por ruta: suma las plazas troncales que cruza el viaje, según la autopista.

El viaje se arma sobre una red de caminos entre las comunas que conoce el sistema (app/geo.py). Cada tramo
dice por qué autopista va y qué plazas de peaje cruza. Se elige el camino más corto y se suman sus plazas.

Tarifas 2026 para camión de más de 2 ejes (rampla), horario normal, en CLP. Fuentes: tablas 2026 publicadas
tras el reajuste por IPC (3,4 %) del 1 de enero de 2026, recopiladas por chiletransportistas.com/peajes-camiones,
BioBioChile (5 y 7 de enero de 2026), Logischile (Chillán–Collipulli) y peajeschile.com (Ruta 57).
Ruta 78 (Autopista del Sol): tarifa por km de la tabla oficial 2025 de camión de más de 2 ejes, más el reajuste.
No incluye el TAG urbano de Santiago ni el recargo de horario punta. Las fuentes no siempre coinciden:
confirmar contra el PDF "Peajes tarifas 2026" de cada concesión (concesiones.mop.gob.cl).
"""
import heapq
from typing import Optional

from app.geo import FACTOR_RUTA, LUGARES as COORDS, canonico, haversine_km as haversine

PLAZAS = {   # nombre: (autopista, tarifa camión > 2 ejes)
    "Lo Prado": ("Ruta 68", 8600),
    "Zapata": ("Ruta 68", 8600),
    "Angostura": ("Ruta 5 Sur", 12200),
    "Quinta": ("Ruta 5 Sur", 12200),
    "Río Claro": ("Ruta 5 Sur", 10400),
    "Retiro": ("Ruta 5 Sur", 10400),
    "Lampa": ("Ruta 5 Norte", 2900),
    "Las Vegas": ("Ruta 5 Norte", 9400),
    "Chacabuco": ("Ruta 57", 10600),
    "Panquehue": ("Ruta 60 CH", 7400),
    "Troncal Quillota": ("Ruta 60 CH", 17200),
}
RUTA78_CLP_KM = 125   # 121 $/km (tabla 2025, camión > 2 ejes) + 3,4 %

# (desde, hasta, autopista, plazas que cruza). La autopista "urbano" o "local" no cobra troncal.
TRAMOS = [
    # Santiago y alrededores
    ("Santiago", "Quilicura", "urbano", []), ("Santiago", "Pudahuel", "urbano", []), ("Santiago", "Maipú", "urbano", []),
    ("Santiago", "Lo Espejo", "urbano", []), ("Santiago", "Renca", "urbano", []), ("Santiago", "Cerrillos", "urbano", []),
    ("Santiago", "Estación Central", "urbano", []), ("Santiago", "Quinta Normal", "urbano", []),
    ("Santiago", "Puente Alto", "urbano", []), ("Santiago", "La Florida", "urbano", []),
    ("Lo Espejo", "San Bernardo", "urbano", []), ("Quilicura", "Colina", "urbano", []), ("Quilicura", "Lampa", "urbano", []),
    ("Maipú", "Padre Hurtado", "Ruta 78", []), ("Puente Alto", "San Bernardo", "local", []),
    # Ruta 5 Sur
    ("San Bernardo", "Buin", "Ruta 5 Sur", []), ("Buin", "Paine", "Ruta 5 Sur", []),
    ("Paine", "Graneros", "Ruta 5 Sur", ["Angostura"]), ("Graneros", "Rancagua", "Ruta 5 Sur", []),
    ("Rancagua", "Machalí", "local", []), ("Rancagua", "Rengo", "Ruta 5 Sur", []), ("Rengo", "San Fernando", "Ruta 5 Sur", []),
    ("San Fernando", "Santa Cruz", "local", []), ("San Fernando", "Curicó", "Ruta 5 Sur", ["Quinta"]),
    ("Curicó", "Molina", "Ruta 5 Sur", []), ("Molina", "Talca", "Ruta 5 Sur", ["Río Claro"]),
    ("Talca", "Linares", "Ruta 5 Sur", []), ("Linares", "Chillán", "Ruta 5 Sur", ["Retiro"]),
    ("Chillán", "Concepción", "Ruta 152", []),          # Autopista del Itata: tarifa sin confirmar, no se suma
    # Ruta 78 a San Antonio (se cobra por km) y caminos locales hacia ella
    ("Padre Hurtado", "Peñaflor", "Ruta 78", []), ("Peñaflor", "Talagante", "Ruta 78", []),
    ("Talagante", "Melipilla", "Ruta 78", []), ("Melipilla", "San Antonio", "Ruta 78", []),
    ("Buin", "Talagante", "local", []),
    ("San Antonio", "Cartagena", "local", []), ("San Antonio", "Llolleo", "local", []), ("Llolleo", "Santo Domingo", "local", []),
    # Ruta 68 a Valparaíso y Viña
    ("Pudahuel", "Curacaví", "Ruta 68", ["Lo Prado"]), ("Curacaví", "Casablanca", "Ruta 68", ["Zapata"]),
    ("Casablanca", "Valparaíso", "Ruta 68", []), ("Casablanca", "Viña del Mar", "Ruta 68", []),
    ("Valparaíso", "Viña del Mar", "urbano", []), ("Viña del Mar", "Quilpué", "local", []),
    ("Cartagena", "Casablanca", "local", []),
    # Ruta 5 Norte, Ruta 57 y Ruta 60 CH
    ("Lampa", "La Calera", "Ruta 5 Norte", ["Lampa", "Las Vegas"]),
    ("Colina", "Los Andes", "Ruta 57", ["Chacabuco"]), ("Los Andes", "San Felipe", "Ruta 60 CH", []),
    ("San Felipe", "La Calera", "Ruta 60 CH", ["Panquehue"]), ("La Calera", "Quillota", "local", []),
    ("Quillota", "Viña del Mar", "Ruta 60 CH", ["Troncal Quillota"]), ("Quilpué", "Quillota", "local", []),
]

_RED: dict[str, list[tuple[str, float, str, list[str]]]] = {}
for a, b, autopista, plazas in TRAMOS:
    km = haversine(COORDS[a], COORDS[b]) * FACTOR_RUTA
    _RED.setdefault(a, []).append((b, km, autopista, plazas))
    _RED.setdefault(b, []).append((a, km, autopista, plazas))


def ruta(desde: str, hasta: str) -> Optional[list[tuple[str, str, float, str, list[str]]]]:
    """Camino más corto por la red: [(desde, hasta, km, autopista, plazas)]. None si no hay camino."""
    a, b = canonico(desde), canonico(hasta)
    if not a or not b or a not in _RED or b not in _RED:
        return None
    dist, prev, cola = {a: 0.0}, {}, [(0.0, a)]
    while cola:
        d, n = heapq.heappop(cola)
        if n == b:
            break
        if d > dist.get(n, 1e18):
            continue
        for m, km, autopista, plazas in _RED[n]:
            if d + km < dist.get(m, 1e18):
                dist[m], prev[m] = d + km, (n, km, autopista, plazas)
                heapq.heappush(cola, (d + km, m))
    if b not in dist:
        return None
    tramos, n = [], b
    while n != a:
        p, km, autopista, plazas = prev[n]
        tramos.append((p, n, km, autopista, plazas))
        n = p
    return list(reversed(tramos))


def calcular(*paradas: str) -> Optional[dict]:
    """Peajes del viaje que pasa por estas paradas en orden. None si algún tramo no se conoce."""
    total, detalle, km78 = 0, [], 0.0
    for desde, hasta in zip(paradas, paradas[1:]):
        if canonico(desde) == canonico(hasta):
            continue
        tramos = ruta(desde, hasta)
        if tramos is None:
            return None
        for _, _, km, autopista, plazas in tramos:
            for p in plazas:
                total += PLAZAS[p][1]
                detalle.append(f"{p} ({PLAZAS[p][0]}) ${PLAZAS[p][1]:,}".replace(",", "."))
            if autopista == "Ruta 78":
                km78 += km
    if km78:
        monto = round(km78 * RUTA78_CLP_KM)
        total += monto
        detalle.append(f"Ruta 78, {round(km78)} km " + f"${monto:,}".replace(",", "."))
    return {"total": total, "detalle": detalle}
