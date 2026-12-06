"""Cuánto cobra cada camionero por una carga, con el desglose a la vista.

Precio = (diésel + peajes + operación) del tramo × parte del camión que ocupa la carga + ganancia del camionero.
La carga viaja en un camión que hace esa ruta igual (su vuelta), así que el proveedor paga solo su espacio.
Los valores de diésel, peajes y operación son de referencia y se cambian en el .env.
"""
import time
from datetime import datetime, timedelta

from app.config import settings
from app.geo import km_ruta
from bot.modelos import Pedido, Tarifa, Usuario

USO_MINIMO = 0.4           # una carga chica igual paga al menos el 40% del tramo
VEL_KMH = 60               # para estimar a qué hora llega a retirar
RENDIMIENTO_DEDICADO = 2.7 # camión completo que va y vuelve vacío


def redondear(n: float, paso: int = 5000) -> int:
    return int(round(n / paso) * paso)


def tarifa_de(chofer: Usuario) -> Tarifa:
    if chofer.tarifa:
        return chofer.tarifa
    cap = chofer.camion.capacidad_kg if chofer.camion and chofer.camion.capacidad_kg else 28000
    if cap <= 6000:
        return Tarifa(rendimiento_km_l=6.0, margen_pct=30, minimo_clp=50000)
    if cap <= 15000:
        return Tarifa(rendimiento_km_l=3.8, margen_pct=27, minimo_clp=70000)
    rend = 2.4 if chofer.camion and chofer.camion.tipo == "refrigerado" else 2.8
    return Tarifa(rendimiento_km_l=rend, margen_pct=25, minimo_clp=90000)


def flete_dedicado(p: Pedido) -> int:
    """Lo que costaría un camión solo para esta carga: va cargado y vuelve vacío."""
    km = (km_ruta(p.origen, p.destino) or 0) * 2
    costo = km * (settings.DIESEL_CLP_LITRO / RENDIMIENTO_DEDICADO + settings.OPERACION_CLP_KM) + km / 2 * settings.PEAJE_CLP_KM
    return redondear(costo * 1.25)


def cotizar(chofer: Usuario, p: Pedido, km_a_cargar: float) -> dict:
    t = tarifa_de(chofer)
    cam = chofer.camion
    km_carga = km_ruta(p.origen, p.destino) or 0
    km = round(km_a_cargar + km_carga, 1)
    litros = km / t.rendimiento_km_l
    diesel = litros * settings.DIESEL_CLP_LITRO
    peajes = km_carga * settings.PEAJE_CLP_KM
    operacion = km * settings.OPERACION_CLP_KM
    costo = diesel + peajes + operacion
    cap_kg = cam.capacidad_kg if cam and cam.capacidad_kg else 28000
    cap_m3 = cam.volumen() if cam and cam.volumen() else 90
    uso_real = max(p.peso_kg / cap_kg, (p.volumen_m3 or 0) / cap_m3)
    parte = 1.0 if p.exclusivo else min(1.0, max(USO_MINIMO, uso_real))
    subtotal = costo * parte
    ganancia = subtotal * t.margen_pct / 100
    precio = max(t.minimo_clp, redondear(subtotal + ganancia))
    dedicado = flete_dedicado(p)
    llega = datetime.now() + timedelta(hours=km_a_cargar / VEL_KMH + 0.25)
    return {
        "precio": precio,
        "km_a_retiro": round(km_a_cargar, 1), "km_con_carga": round(km_carga, 1), "km_total": km,
        "rendimiento_km_l": t.rendimiento_km_l, "litros": round(litros, 1),
        "diesel_clp_litro": settings.DIESEL_CLP_LITRO, "diesel": redondear(diesel, 1000),
        "peajes": redondear(peajes, 1000), "operacion": redondear(operacion, 1000), "costo_tramo": redondear(costo, 1000),
        "uso_pct": round(uso_real * 100), "parte_pct": round(parte * 100),
        "margen_pct": t.margen_pct, "ganancia": redondear(ganancia, 1000), "minimo": t.minimo_clp,
        "por_km": round(precio / km_carga) if km_carga else None,
        "dedicado": dedicado, "ahorro": max(0, dedicado - precio),
        "retira_aprox": llega.strftime("%H:%M"), "ts": time.time(),
    }


def estimar_costo(p: Pedido) -> dict:
    """Estimado del costo real del trayecto para una carga, sin camionero específico.

    Devuelve el desglose de gastos (diésel, peajes, operación) y el precio sugerido.
    Se usa para avisar al proveedor cuando su precio ofrecido está muy por debajo del costo real.
    """
    km = km_ruta(p.origen, p.destino) or 0
    # Estimación con valores de referencia (sin camionero específico)
    litros = km / 2.7                     # rendimiento típico de un camión cargado
    diesel = litros * settings.DIESEL_CLP_LITRO
    peajes = km * settings.PEAJE_CLP_KM
    operacion = km * settings.OPERACION_CLP_KM
    costo = diesel + peajes + operacion
    # El proveedor paga solo su espacio, pero nunca menos que el 40% del tramo
    parte = max(USO_MINIMO, min(1.0, (p.peso_kg or 0) / 28000))
    subtotal = costo * parte
    ganancia = subtotal * 0.25            # margen típico del 25%
    precio = max(80000, redondear(subtotal + ganancia))
    return {
        "km": round(km, 1),
        "litros": round(litros, 1),
        "diesel": redondear(diesel, 1000),
        "peajes": redondear(peajes, 1000),
        "operacion": redondear(operacion, 1000),
        "costo_tramo": redondear(costo, 1000),
        "parte_pct": round(parte * 100),
        "precio_sugerido": precio,
    }


def resumen(d: dict) -> str:
    """Una línea para WhatsApp: '128 km · 46 L de diésel ($48.000) · retira ~15:20'."""
    from negotiation.policy import clp
    return (f"{d['km_total']:.0f} km · {d['litros']:.0f} L de diésel ({clp(d['diesel'])}) · "
            f"usa {d['parte_pct']}% del camión · retira ~{d['retira_aprox']}")
