"""Semáforo de confianza para que al chofer no lo estafen y el proveedor sepa a quién le entrega su carga.

La validación del RUT (dígito verificador, módulo 11) es real. Las consultas a fuentes públicas (SII, encargo
por robo de vehículos) están simuladas en esta versión y así se indica en el texto.
"""
import re

from bot.modelos import Usuario


def validar_rut(rut: str) -> bool:
    limpio = re.sub(r"[.\-\s]", "", rut or "").upper()
    if not re.fullmatch(r"\d{7,8}[\dK]", limpio):
        return False
    cuerpo, dv = limpio[:-1], limpio[-1]
    suma, factor = 0, 2
    for d in reversed(cuerpo):
        suma += int(d) * factor
        factor = 2 if factor == 7 else factor + 1
    resto = 11 - suma % 11
    esperado = {11: "0", 10: "K"}.get(resto, str(resto))
    return dv == esperado


def formatear_rut(rut: str) -> str:
    limpio = re.sub(r"[.\-\s]", "", rut).upper()
    cuerpo, dv = limpio[:-1], limpio[-1]
    return f"{int(cuerpo):,}".replace(",", ".") + f"-{dv}"


def estrellas(x: float) -> str:
    return f"{x:.1f}".replace(".", ",") + "★"


def ficha_proveedor(u: Usuario) -> dict:
    rut_ok = validar_rut(u.rut)
    if rut_ok and u.viajes >= 5 and u.calificacion >= 4.3:
        nivel, frase = "verde", f"Proveedor verificado: RUT válido, {u.viajes} viajes, {estrellas(u.calificacion)}"
    elif rut_ok:
        nivel, frase = "amarillo", "RUT válido, pero tiene poco historial con nosotros"
    else:
        nivel, frase = "amarillo", "Proveedor nuevo, sin RUT verificado: confirma por teléfono antes de cargar"
    return {"nivel": nivel, "frase": frase, "rut_valido": rut_ok}


def ficha_chofer(u: Usuario) -> dict:
    patente = u.camion.patente if u.camion else ""
    partes = []
    if u.viajes:
        partes.append(f"{u.viajes} viajes, {estrellas(u.calificacion)}")
    if patente:
        partes.append(f"patente {patente} sin encargo por robo (consulta simulada)")
    nivel = "verde" if u.viajes >= 5 and patente else "amarillo"
    return {"nivel": nivel, "frase": "; ".join(partes) or "camionero nuevo, número verificado por WhatsApp"}


def emoji(nivel: str) -> str:
    return {"verde": "🟢", "amarillo": "🟡", "rojo": "🔴"}.get(nivel, "⚪")
