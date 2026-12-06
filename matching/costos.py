"""Cotización del viaje según lo que le cuesta al chofer: km, petróleo, peajes (TAG), desgaste y tiempo.

El dueño de la carga no pone precio: el agente cotiza con estos costos y nunca baja del mínimo del chofer.
Los parámetros son estimaciones configurables en .env (el chofer o la empresa los ajusta a su camión).
"""
import math

from app.config import settings
from app.geo import canonico, km_ruta
from app.models import Carga, PerfilViaje

VEL_KMH = 50


def _redondear(n: float, paso: int = 5000) -> int:
    return int(math.ceil(n / paso) * paso)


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
    peajes = cargado * s.TAG_CLP_KM
    desgaste = km * s.DESGASTE_CLP_KM
    horas = km / VEL_KMH + s.HORAS_CARGA_DESCARGA
    tiempo = horas * s.HORA_CHOFER_CLP
    costo = petroleo + peajes + desgaste + tiempo
    if perfil.tipo_camion == "refrigerado":
        costo *= s.FACTOR_FRIO                     # el equipo de frío consume petróleo extra
    sugerido = _redondear(costo * (1 + s.MARGEN))
    return {
        "km": round(km), "km_a_cargar": round(a_cargar), "km_cargado": round(cargado),
        "petroleo": round(petroleo), "peajes": round(peajes), "desgaste": round(desgaste), "tiempo": round(tiempo),
        "costo": round(costo), "sugerido": sugerido,
        "minimo_efectivo": max(perfil.precio_minimo or 0, _redondear(costo * 1.05)),
    }


def resumen(c: dict) -> str:
    def k(n): return f"${round(n / 1000)} mil"
    return (f"{c['km']} km · petróleo {k(c['petroleo'])} · peajes {k(c['peajes'])} · "
            f"desgaste {k(c['desgaste'])} · tiempo {k(c['tiempo'])}")
