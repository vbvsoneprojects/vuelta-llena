"""Reglas del pago en garantía (todo simulado: no se mueve plata real).

Idea: el camionero nunca sale sin saber que ya está pagado, y el proveedor solo suelta la plata cuando la carga
llega. Cuánto se paga por adelantado depende de la confianza que se ganó el proveedor:

  prepago  nuevo, sin historial          100% al reservar, en garantía
  mitad    algo de historial             50% al reservar y 50% al entregar
  credito  buen historial + tarjeta      tarjeta preautorizada, se cobra al entregar

Si un cobro falla, el camionero cobra igual (la plataforma asume el riesgo con quien tiene crédito) y el
proveedor queda con deuda: no puede publicar otra carga hasta pagarla, como en Uber.
"""
from app.config import settings
from bot.confianza import validar_rut
from bot.modelos import NivelPago, Pago, Usuario

PLAN_TXT = {
    "prepago": "pago 100% por adelantado, queda en garantía",
    "mitad": "50% al reservar y 50% al entregar",
    "credito": "tarjeta preautorizada, se cobra al entregar",
}


def nivel_proveedor(u: Usuario) -> NivelPago:
    if validar_rut(u.rut) and u.tarjeta and u.viajes >= 10 and u.calificacion >= 4.5:
        return "credito"
    if u.viajes >= 3 and (u.tarjeta or validar_rut(u.rut)):
        return "mitad"
    return "prepago"


def comision(total: int) -> int:
    return int(round(total * settings.COMISION_PCT / 100))


def multa(total: int) -> int:
    return int(round(total * settings.MULTA_CANCELACION_PCT / 100))


def plan(u: Usuario, total: int, nivel: NivelPago | None = None) -> Pago:
    nivel = nivel or nivel_proveedor(u)
    adelanto = {"prepago": total, "mitad": total // 2, "credito": 0}[nivel]
    return Pago(nivel=nivel, total=total, comision=comision(total), adelanto=adelanto, saldo=total - adelanto)
