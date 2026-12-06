"""Qué pedidos caben en el camión de un chofer y en su ruta, y qué choferes le sirven a un pedido.

El camión se llena con varios pedidos (consolidación): se descuentan los kg y m³ de lo que ya lleva.
"""
from dataclasses import dataclass
from typing import Optional

from app.config import settings
from app.geo import km_ruta
from bot.modelos import Pedido, Usuario

RADIO_SIN_DESTINO_KM = 80


@dataclass
class Calce:
    pedido: Pedido
    chofer: Usuario
    km_a_cargar: float
    desvio_km: float
    puntaje: float


def asignados(chofer: Usuario, pedidos: list[Pedido]) -> list[Pedido]:
    return [p for p in pedidos if p.estado in ("asignado", "retirado", "en_transito", "incidencia")
            and p.chofer_tel == chofer.telefono]


def ocupacion(chofer: Usuario, pedidos: list[Pedido]) -> dict:
    cam = chofer.camion
    lista = asignados(chofer, pedidos)
    kg = sum(p.peso_kg for p in lista)
    m3 = round(sum(p.volumen_m3 or 0 for p in lista), 1)
    cap_kg = cam.capacidad_kg if cam and cam.capacidad_kg else 0
    cap_m3 = cam.volumen() if cam and cam.volumen() else 0
    if any(p.exclusivo for p in lista):          # un flete exclusivo ocupa el camión entero
        kg, m3 = max(kg, cap_kg), max(m3, cap_m3)
    return {"kg": kg, "m3": m3, "cap_kg": cap_kg, "cap_m3": cap_m3,
            "libre_kg": max(0, cap_kg - kg), "libre_m3": round(max(0.0, cap_m3 - m3), 1),
            "pct": round(100 * max(kg / cap_kg if cap_kg else 0, m3 / cap_m3 if cap_m3 else 0))}


def evaluar(chofer: Usuario, p: Pedido, pedidos: list[Pedido], factor_radio: float = 1.0) -> Optional[Calce]:
    cam = chofer.camion
    if not cam or not cam.completo() or not chofer.ubicacion:
        return None
    if (p.requiere_frio or p.tipo_camion_req == "refrigerado") and cam.tipo != "refrigerado":
        return None
    if p.tipo_camion_req == "cama_baja" and cam.tipo != "cama_baja":
        return None
    if p.exclusivo and asignados(chofer, pedidos):
        return None
    occ = ocupacion(chofer, pedidos)
    if p.peso_kg > occ["libre_kg"] or (p.volumen_m3 or 0) > occ["libre_m3"]:
        return None
    a_cargar = km_ruta(chofer.ubicacion, p.origen)
    cargado = km_ruta(p.origen, p.destino)
    if a_cargar is None or cargado is None:
        return None
    max_desvio = settings.MAX_DESVIO_KM * factor_radio
    if chofer.destino:
        directo = km_ruta(chofer.ubicacion, chofer.destino) or 0
        a_casa = km_ruta(p.destino, chofer.destino)
        if a_casa is None:
            return None
        desvio = max(0.0, round(a_cargar + cargado + a_casa - directo, 1))
        if desvio > max_desvio or a_casa > directo + 5:
            return None
    else:
        desvio = a_cargar
        if a_cargar > RADIO_SIN_DESTINO_KM * factor_radio:
            return None
    precio_km = (p.precio or 0) / max(cargado, 1)
    uso = p.peso_kg / max(occ["cap_kg"], 1)
    puntaje = 100 - desvio * 0.8 + min(precio_km, 2000) / 40 + uso * 20
    return Calce(pedido=p, chofer=chofer, km_a_cargar=round(a_cargar, 1), desvio_km=desvio, puntaje=round(puntaje, 1))


def pedidos_para_chofer(chofer: Usuario, pedidos: list[Pedido]) -> list[Calce]:
    """Pedidos abiertos que caben en el camión y en la ruta, mejores primero. Llena de a poco: cada pedido
    se evalúa contra el espacio libre actual (el chofer elige y se descuenta)."""
    calces = []
    for p in pedidos:
        if not p.abierto() or any(o.chofer_tel == chofer.telefono for o in p.ofertas):
            continue
        if c := evaluar(chofer, p, pedidos):
            calces.append(c)
    return sorted(calces, key=lambda c: -c.puntaje)


def choferes_para_pedido(p: Pedido, choferes: list[Usuario], pedidos: list[Pedido], factor_radio: float = 1.0) -> list[Calce]:
    calces = []
    for ch in choferes:
        if ch.rol != "chofer" or any(o.chofer_tel == ch.telefono for o in p.ofertas):
            continue
        if c := evaluar(ch, p, pedidos, factor_radio):
            calces.append(c)
    return sorted(calces, key=lambda c: (c.desvio_km, -c.puntaje))


def que_cabe_junto(calces: list[Calce], chofer: Usuario, pedidos: list[Pedido]) -> list[Calce]:
    """De una lista de calces, los que caben todos juntos en el camión (de mejor a peor, greedy)."""
    occ = ocupacion(chofer, pedidos)
    kg, m3 = occ["libre_kg"], occ["libre_m3"]
    elegidos = []
    for c in calces:
        if c.pedido.peso_kg <= kg and (c.pedido.volumen_m3 or 0) <= m3:
            elegidos.append(c)
            kg -= c.pedido.peso_kg
            m3 -= c.pedido.volumen_m3 or 0
    return elegidos
