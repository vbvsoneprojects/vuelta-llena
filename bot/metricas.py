"""Métricas del camionero por ventana temporal (hoy, 7 días, 30 días).

Calcula entregas, ganancias, horas trabajadas, tasa a tiempo y tiempos de respuesta.
"""
import time
from typing import Optional

from app.geo import km_ruta
from bot.modelos import Pedido, Usuario

VENTANAS = {
    "hoy": 86400,           # 24 horas
    "7d": 7 * 86400,        # 7 días
    "30d": 30 * 86400,      # 30 días
}


def metricas(chofer: Usuario, pedidos: list[Pedido], ventana: str = "hoy") -> dict:
    """Calcula métricas del camionero en la ventana solicitada."""
    ventana_s = VENTANAS.get(ventana, VENTANAS["hoy"])
    ahora = time.time()
    limite = ahora - ventana_s

    mios = [p for p in pedidos if p.chofer_tel == chofer.telefono]
    entregados = [p for p in mios if p.estado in ("entregado", "acuse_recibido") and p.actualizado >= limite]
    en_agenda = [p for p in mios if p.estado in ("asignado", "retirado", "en_transito", "incidencia")]
    incidencias = [p for p in mios if p.estado == "incidencia"]

    # Ganancias brutas
    ganancias = sum(p.precio_final or 0 for p in entregados)

    # Horas trabajadas (estimación: desde aceptación hasta entrega)
    horas_trabajadas = 0.0
    for p in entregados:
        if p.creado and p.actualizado:
            horas_trabajadas += max(0, (p.actualizado - p.creado) / 3600)

    # Tasa a tiempo
    a_tiempo = 0
    for p in entregados:
        if p.hora_entrega and p.hora_retiro:
            try:
                hora_entrega = p.hora_entrega.split(":")
                hora_retiro = p.hora_retiro.split(":")
                if int(hora_entrega[0]) * 60 + int(hora_entrega[1]) <= int(hora_retiro[0]) * 60 + int(hora_retiro[1]) + 120:
                    a_tiempo += 1
            except (ValueError, IndexError):
                pass

    # Tiempos de respuesta
    tiempos_aceptacion = []
    tiempos_entrega = []
    for p in entregados:
        if p.creado and p.actualizado:
            tiempos_aceptacion.append((p.actualizado - p.creado) / 3600)
            if p.hora_entrega:
                tiempos_entrega.append((p.actualizado - p.creado) / 3600)

    return {
        "ventana": ventana,
        "entregas": len(entregados),
        "ganancias_clp": ganancias,
        "horas_trabajadas": round(horas_trabajadas, 1),
        "tasa_a_tiempo_pct": round(100 * a_tiempo / max(len(entregados), 1)),
        "tiempo_promedio_aceptacion_h": round(sum(tiempos_aceptacion) / max(len(tiempos_aceptacion), 1), 1) if tiempos_aceptacion else None,
        "tiempo_promedio_entrega_h": round(sum(tiempos_entrega) / max(len(tiempos_entrega), 1), 1) if tiempos_entrega else None,
        "pendientes": len(en_agenda),
        "incidencias": len(incidencias),
        "km_evitados": round(sum(p.km_evitados_estimados or 0 for p in entregados), 1),
        "evidencias": sum(len(p.evidencias) for p in entregados),
    }
