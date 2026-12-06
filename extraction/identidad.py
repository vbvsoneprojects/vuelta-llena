"""Validaciones de identidad: RUT chileno (módulo 11), licencia de conducir profesional y razón social.

Licencias (Ley 18.290 de Tránsito, art. 12): la clase A4 habilita para vehículos simples de carga de más
de 3.500 kg; la clase A5 habilita para todo vehículo de carga, simple o articulado (tracto con rampla o
cama baja). El sistema no puede consultar el Registro Civil: la licencia es declarada por el chofer.
"""
import re
from typing import Optional

RE_RUT = re.compile(r"\b(\d{1,2}(?:\.?\d{3}){2})\s*-\s*([\dkK])\b")
_PALABRA = r"[A-ZÁÉÍÓÚÑ][\wÁÉÍÓÚÑáéíóúñ&.\-]*"
RE_EMPRESA = re.compile(
    rf"((?:{_PALABRA}\s+(?:(?:de|del|la|las|los|y|e)\s+)?){{1,5}}"
    r"(?:SpA|SPA|Spa|Ltda\.?|LTDA\.?|Limitada|S\.A\.?|SA|EIRL|E\.I\.R\.L\.))(?=$|[\s,.;:)])")
LICENCIAS = ("A1", "A2", "A3", "A4", "A5")


def dv(numero: int) -> str:
    """Dígito verificador por módulo 11."""
    s, m = 0, 2
    while numero:
        s += (numero % 10) * m
        numero //= 10
        m = 2 if m == 7 else m + 1
    r = 11 - s % 11
    return "0" if r == 11 else "K" if r == 10 else str(r)


def formatear_rut(numero: int, digito: str) -> str:
    return f"{numero:,}".replace(",", ".") + "-" + digito.upper()


def validar_rut(texto: str) -> Optional[str]:
    """RUT formateado (12.345.678-5) si el texto trae un RUT con dígito verificador correcto."""
    m = RE_RUT.search(texto or "")
    if not m:
        return None
    numero = int(m.group(1).replace(".", ""))
    return formatear_rut(numero, m.group(2)) if dv(numero) == m.group(2).upper() and numero > 1_000_000 else None


def tiene_rut(texto: str) -> bool:
    return bool(RE_RUT.search(texto or ""))


def empresa(texto: str) -> Optional[str]:
    """Razón social escrita en el texto (termina en SpA, Ltda, S.A. o EIRL)."""
    m = RE_EMPRESA.search(texto or "")
    if not m:
        return None
    nombre = re.sub(r"^(?:empresa|razon social|razón social|de|la)\s+", "", m.group(1).strip(), flags=re.I)
    nombre = re.split(r"[,;:]|\brut\b", nombre, flags=re.I)[-1].strip()
    return nombre or None


def licencia(texto: str) -> Optional[str]:
    """Clase de licencia profesional mencionada (A1…A5)."""
    t = (texto or "").upper().replace(" ", "")
    m = re.search(r"A-?([1-5])", t)
    return f"A{m.group(1)}" if m else None


def licencia_sirve(clase: Optional[str], articulado: bool) -> Optional[str]:
    """None si la licencia habilita para el camión; si no, el motivo."""
    if clase not in LICENCIAS:
        return "necesitas licencia profesional clase A4 o A5"
    if articulado and clase != "A5":
        return "un tracto con rampla o cama baja exige licencia A5"
    if clase not in ("A4", "A5"):
        return "un camión de carga de más de 3.500 kg exige licencia A4 o A5"
    return None
