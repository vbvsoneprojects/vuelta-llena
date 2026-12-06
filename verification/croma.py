"""Verificación del dueño de la carga con Croma (datos del Estado de Chile).

Croma NO tiene consulta de empresas por RUT en el SII; lo que sí ofrece es búsqueda de fallos del
Poder Judicial por texto libre. Usamos eso como "antecedentes": fallos civiles y de cobranza laboral
que mencionan el nombre de la empresa. Es una señal de riesgo, no una prueba.

Docs: https://docs.usecroma.com/es/guides/chile/pjud  (1 crédito por búsqueda)
"""
import logging
import re
from typing import Optional

import httpx

from app.config import settings

log = logging.getLogger("croma")
_cache: dict[str, dict] = {}
# Rutas documentadas en https://docs.usecroma.com (POST, Bearer). 1 crédito por búsqueda.
COLECCIONES = {"civil": "/cl/pjud/civil-court-rulings-search/v1",
               "de cobranza laboral": "/cl/pjud/labor-collection-court-rulings-search/v1",
               "tributario (SII)": "/cl/sii/rulings-search/v1"}
_RE_EMPRESA = re.compile(r"\b(spa|ltda|limitada|s\.?a\.?|eirl|e\.i\.r\.l\.)\b|\d{1,2}\.?\d{3}\.?\d{3}-[\dk]", re.I)

# Resultados simulados para los contactos ficticios del simulador
MOCK = {
    "Despacho viña": {"estado": "verificado", "detalle": "sin fallos de cobranza a su nombre", "causas": 0},
    "Agrícola Los Aromos": {"estado": "verificado", "detalle": "sin fallos de cobranza a su nombre", "causas": 0},
    "Frutícola Sur": {"estado": "con_antecedentes", "detalle": "2 fallos de cobranza laboral en 2026", "causas": 2},
    "Distrib. Maipo": {"estado": "con_antecedentes", "detalle": "1 fallo civil por cobro de facturas", "causas": 1},
}


def disponible() -> bool:
    return not settings.MOCK_CROMA and bool(settings.CROMA_API_KEY)


async def _buscar(cliente: httpx.AsyncClient, coleccion: str, nombre: str) -> list[dict]:
    r = await cliente.post(f"{settings.CROMA_BASE_URL}{coleccion}",
                           json={"query": nombre, "per_page": 10},
                           headers={"Authorization": f"Bearer {settings.CROMA_API_KEY}"})
    r.raise_for_status()
    return r.json().get("results", [])


async def verificar(nombre: Optional[str], rut: Optional[str] = None) -> dict:
    """{'estado': 'verificado'|'con_antecedentes'|'sin_datos', 'detalle': str, 'causas': int, 'fuente': str}"""
    nombre = (nombre or "").strip()
    if not nombre:
        return {"estado": "sin_datos", "detalle": "sin nombre de contacto", "causas": 0, "fuente": "-"}
    if nombre in _cache:
        return {**_cache[nombre], "rut": rut}
    if not disponible():
        res = {**MOCK.get(nombre, {"estado": "sin_datos", "detalle": "contacto sin antecedentes registrados", "causas": 0}),
               "fuente": "simulado"}
    elif not _RE_EMPRESA.search(nombre):
        # Un apodo ("Pato fletes") daría falsos positivos en una búsqueda de texto libre
        res = {"estado": "sin_datos", "detalle": "no es razón social: no se puede verificar", "causas": 0, "fuente": "croma"}
    else:
        try:
            async with httpx.AsyncClient(timeout=12) as c:
                encontrados = {k: await _buscar(c, col, nombre) for k, col in COLECCIONES.items()}
            total = sum(len(v) for v in encontrados.values())
            if total:
                partes = [f"{len(v)} fallo(s) {k}" for k, v in encontrados.items() if v]
                res = {"estado": "con_antecedentes", "detalle": ", ".join(partes) + " que lo mencionan", "causas": total}
            else:
                res = {"estado": "verificado", "detalle": "sin fallos civiles, de cobranza laboral ni tributarios que la mencionen", "causas": 0}
            res["fuente"] = "Poder Judicial y SII vía Croma"
        except Exception as e:
            log.warning("Croma falló: %s", e)
            res = {"estado": "sin_datos", "detalle": "no se pudo consultar", "causas": 0, "fuente": "croma"}
    _cache[nombre] = res
    res = {**res, "rut": rut}
    if rut and res["estado"] != "sin_datos":
        res["detalle"] = f"RUT {rut} válido · " + res["detalle"]
    elif rut:
        res["detalle"] = f"RUT {rut} válido (dígito verificador) · " + res["detalle"]
    return res
