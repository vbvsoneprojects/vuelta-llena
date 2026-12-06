"""Cotización del viaje según lo que le cuesta al chofer: km, petróleo, peajes (TAG), desgaste y tiempo.

El dueño de la carga no pone precio: el agente cotiza con estos costos y nunca baja del mínimo del chofer.
Los parámetros son estimaciones configurables en .env (el chofer o la empresa los ajusta a su camión).
"""
import math

from app.config import settings
from app.geo import canonico, km_ruta
from app.models import Carga, PerfilViaje
from matching import peajes as tarifas_peaje

VEL_KMH = 50


def _redondear(n: float, paso: int = 5000) -> int:
    return int(math.ceil(n / paso) * paso)


def _ocupacion(perfil: PerfilViaje, carga: Carga) -> float | None:
    """Qué parte del camión usa la carga (0 a 1). None si no se sabe."""
    if carga.pallets and perfil.capacidad_pallets:
        return min(1.0, carga.pallets / perfil.capacidad_pallets)
    if carga.toneladas and perfil.capacidad_ton:
        return min(1.0, carga.toneladas / perfil.capacidad_ton)
    return None


def cotizar(perfil: PerfilViaje, carga: Carga) -> dict | None:
    """Costo de hacer este flete con el camión del chofer y precio sugerido. None si no se conoce la ruta."""
    origen, destino = canonico(carga.origen), canonico(carga.destino)
    a_cargar = km_ruta(perfil.origen, origen) if origen else None
    cargado = km_ruta(origen, destino) if origen and destino else None
    if a_cargar is None or cargado is None:
        return None
    km = a_cargar + cargado
    s = settings
    petroleo = km / (perfil.rendimiento_km_l or s.RENDIMIENTO_KM_L) * s.DIESEL_CLP_L
    pj = tarifas_peaje.calcular(perfil.origen, origen, destino)   # plazas que cruza todo el viaje, según la autopista
    peajes = pj["total"] if pj else cargado * s.TAG_CLP_KM       # ruta fuera de la red: promedio por km
    desgaste = km * s.DESGASTE_CLP_KM
    horas = km / VEL_KMH + s.HORAS_CARGA_DESCARGA
    tiempo = horas * s.HORA_CHOFER_CLP
    costo = petroleo + peajes + desgaste + tiempo
    if perfil.tipo_camion == "refrigerado":
        costo *= s.FACTOR_FRIO                     # el equipo de frío consume petróleo extra
    # Carga parcial: el chofer vuelve igual, así que bajo media carga se cobra proporcional al espacio que usa
    # (con un piso del 25 %). Desde media carga se cobra el viaje completo.
    ocupacion = _ocupacion(perfil, carga)
    factor = min(1.0, max(0.25, ocupacion * 2)) if ocupacion is not None else 1.0
    costo_viaje = costo
    costo *= factor
    sugerido = _redondear(costo * (1 + s.MARGEN))
    return {
        "km": round(km), "km_a_cargar": round(a_cargar), "km_cargado": round(cargado),
        "petroleo": round(petroleo), "peajes": round(peajes), "desgaste": round(desgaste), "tiempo": round(tiempo),
        "costo": round(costo), "sugerido": sugerido, "costo_viaje": round(costo_viaje), "factor_carga": round(factor, 2),
        "peajes_detalle": pj["detalle"] if pj else [f"promedio {s.TAG_CLP_KM:g} $/km"],
        "minimo_efectivo": max(perfil.precio_minimo or 0, _redondear(costo * 1.05)),
    }


def resumen(c: dict) -> str:
    def k(n): return f"${round(n / 1000)} mil"
    plazas = ", ".join(c.get("peajes_detalle") or []) or "sin plazas troncales"
    parcial = (f" · carga parcial: cobro el {round(c['factor_carga'] * 100)} % del viaje"
               if c.get("factor_carga", 1) < 1 else "")
    return (f"{c['km']} km · petróleo {k(c['petroleo'])} · peajes {k(c['peajes'])} ({plazas}) · "
            f"desgaste {k(c['desgaste'])} · tiempo {k(c['tiempo'])}" + parcial)
