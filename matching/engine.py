"""Motor de matching: Python puro, determinista y explicable.

1) Filtros duros (descartan con motivo): tipo de camión, capacidad, ruta, desvío, horario, precio.
2) Puntaje 0-100 = desvío (40) + precio (35) + horario (15) + uso de capacidad (10).
Cada componente deja una frase en la explicación.
"""
from typing import Optional

from app.config import settings
from app.geo import canonico, km_ruta
from app.models import Carga, Match, PerfilViaje
from matching import costos

VEL_PROMEDIO_KMH = 50          # para estimar cuánto demora en llegar a cargar
VENTANA_HORAS = 5              # acepta cargas que partan hasta 5 h después de quedar libre
TOLERANCIA_PRECIO = 0.92       # bajo el 92% del mínimo ni siquiera vale la pena negociar
TON_POR_PALLET = 1.1
CAPACIDAD_DEFECTO = {"refrigerado": (24, 26.0), "seco": (26, 28.0), "cama_baja": (None, 30.0)}


def _min(hhmm: Optional[str]) -> Optional[int]:
    if not hhmm:
        return None
    h, m = hhmm.split(":")
    return int(h) * 60 + int(m)


def _fmt_clp(n: int) -> str:
    return "$" + f"{n:,}".replace(",", ".")


def _redondear(n: float, paso: int = 5000) -> int:
    return int(round(n / paso) * paso)


def precio_objetivo(perfil: PerfilViaje, carga: Carga) -> int:
    """Precio al que el agente apunta al negociar: la cotización por costos (o lo publicado + 10%).
    Nunca bajo el mínimo del chofer."""
    cot = costos.cotizar(perfil, carga)
    piso = cot["minimo_efectivo"] if cot else perfil.precio_minimo
    if carga.precio:
        return max(piso, _redondear(carga.precio * 1.10))
    return max(piso, cot["sugerido"] if cot else perfil.precio_minimo)


def evaluar(perfil: PerfilViaje, carga: Carga, max_desvio_km: Optional[float] = None) -> Match:
    max_desvio = max_desvio_km if max_desvio_km is not None else settings.MAX_DESVIO_KM
    m = Match(carga=carga)

    def descartar(motivo: str) -> Match:
        m.descartada, m.motivo, m.puntaje = True, motivo, 0
        return m

    # --- tipo de camión ---
    if carga.requiere_cama_baja and perfil.tipo_camion != "cama_baja":
        return descartar("requiere cama baja")
    if carga.requiere_frio and perfil.tipo_camion != "refrigerado":
        return descartar("requiere camión refrigerado")
    if perfil.tipo_camion == "cama_baja" and not carga.requiere_cama_baja:
        pass  # una cama baja puede llevar carga general

    # --- capacidad ---
    cap_pal, cap_ton = CAPACIDAD_DEFECTO[perfil.tipo_camion]
    cap_pal = perfil.capacidad_pallets or cap_pal
    cap_ton = perfil.capacidad_ton or cap_ton
    if carga.pallets and cap_pal and carga.pallets > cap_pal:
        return descartar(f"son {carga.pallets} pallets y caben {cap_pal}")
    if carga.toneladas and carga.toneladas > cap_ton:
        return descartar(f"son {carga.toneladas:g} ton y el camión lleva {cap_ton:g}")

    # --- ruta ---
    origen, destino = canonico(carga.origen), canonico(carga.destino)
    if not origen or not destino:
        return descartar("no se entiende la ruta")
    directo = km_ruta(perfil.origen, perfil.destino) or 0
    a_cargar = km_ruta(perfil.origen, origen)
    cargado = km_ruta(origen, destino)
    a_casa = km_ruta(destino, perfil.destino)
    if None in (a_cargar, cargado, a_casa):
        return descartar("lugar desconocido")
    desvio = round(a_cargar + cargado + a_casa - directo, 1)
    m.desvio_km, m.km_cargado = max(0.0, desvio), cargado
    if a_casa > directo:
        return descartar(f"va en dirección contraria (te deja a {a_casa:.0f} km de casa)")
    if desvio > max_desvio:
        return descartar(f"desvío de {desvio:.0f} km (máximo {max_desvio:.0f})")

    # --- horario ---
    libre = _min(perfil.hora_disponible) or 0
    llega_a_cargar = libre + int(a_cargar / VEL_PROMEDIO_KMH * 60)
    hora_carga = _min(carga.hora)
    if carga.fecha in ("mañana", "pasado mañana"):
        return descartar(f"es para {carga.fecha}")
    if hora_carga is not None:
        if hora_carga < llega_a_cargar - 15:
            return descartar(f"carga a las {carga.hora} y no alcanzas a llegar")
        if hora_carga > libre + VENTANA_HORAS * 60:
            return descartar(f"carga a las {carga.hora}, demasiado tarde")

    # --- precio ---
    minimo = perfil.precio_minimo
    if carga.precio is not None and minimo and carga.precio < minimo * TOLERANCIA_PRECIO:
        return descartar(f"paga {_fmt_clp(carga.precio)}, muy bajo tu mínimo")

    # --- puntaje ---
    exp: list[str] = []
    p_desvio = 40 * (1 - m.desvio_km / max_desvio) if max_desvio else 40
    if m.desvio_km <= 5:
        exp.append("calza ruta, sin desvío")
    else:
        exp.append(f"calza ruta, desvío {m.desvio_km:.0f} km")

    if carga.precio is None:
        cot = costos.cotizar(perfil, carga)
        p_precio = 25
        if cot:
            exp.append(f"cotizo {_fmt_clp(precio_objetivo(perfil, carga))} ({costos.resumen(cot)})")
    elif minimo and carga.precio < minimo:
        p_precio = 5
        exp.append(f"paga {_fmt_clp(carga.precio)}, bajo tu mínimo: se negocia")
    else:
        sobre = (carga.precio - minimo) / minimo if minimo else 0.3
        p_precio = 35 * min(1.0, 0.4 + sobre / 0.3 * 0.6)
        exp.append(f"precio {sobre:.0%} sobre tu mínimo" if minimo else f"paga {_fmt_clp(carga.precio)}")

    if hora_carga is None:
        p_hora = 8
        exp.append("hora por confirmar")
    else:
        espera = max(0, hora_carga - llega_a_cargar)
        p_hora = 15 * max(0.0, 1 - espera / (VENTANA_HORAS * 60))
        exp.append(f"carga a las {carga.hora}" + (f", esperas {espera} min" if espera >= 60 else ""))

    if carga.pallets and cap_pal:
        uso = carga.pallets / cap_pal
        exp.append(f"{carga.pallets} de {cap_pal} pallets")
    elif carga.toneladas:
        uso = carga.toneladas / cap_ton
        exp.append(f"{carga.toneladas:g} de {cap_ton:g} ton")
    else:
        uso = 0.5
    p_cap = 10 * min(1.0, uso)
    if carga.requiere_frio:
        exp.append("usa tu equipo de frío")

    m.puntaje = int(round(max(0, min(100, p_desvio + p_precio + p_hora + p_cap))))
    m.explicacion = exp
    m.precio_objetivo = precio_objetivo(perfil, carga)
    m.cotizacion = costos.cotizar(perfil, carga)
    return m


def rankear(perfil: PerfilViaje, cargas: list[Carga], max_desvio_km: Optional[float] = None) -> list[Match]:
    """Devuelve todas las cargas evaluadas: primero las válidas por puntaje, después las descartadas."""
    unicas = [c for c in cargas if not c.duplicada_de]
    evaluadas = [evaluar(perfil, c, max_desvio_km) for c in unicas]
    validas = sorted((m for m in evaluadas if not m.descartada), key=lambda m: (-m.puntaje, m.desvio_km))
    descartadas = [m for m in evaluadas if m.descartada]
    return validas + descartadas
