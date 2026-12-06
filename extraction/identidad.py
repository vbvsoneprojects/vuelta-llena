"""Validaciones de identidad: RUT chileno (módulo 11), licencia de conducir profesional y razón social.

Licencias (Ley 18.290 de Tránsito, art. 12): la clase A4 habilita para vehículos simples de carga de más
de 3.500 kg; la clase A5 habilita para todo vehículo de carga, simple o articulado (tracto con rampla o
cama baja). El sistema no puede consultar el Registro Civil: la licencia es declarada por el chofer.
"""
import re
from typing import Optional

RE_RUT = re.compile(r"\b(\d{1,2}(?:\.?\d{3}){2})\s*-\s*([\dkK])\b")
RE_RUT_APROX = re.compile(r"\b\d[\d.]{5,11}\s*-\s*[\dkK]\b")      # algo que parece RUT, válido o no
_L = r"A-Za-zÁÉÍÓÚÑÜáéíóúñü&"
# Nombre de hasta 4 palabras + tipo de sociedad. "spa" y "ltda" pueden venir pegados ("Constructoraspa").
RE_EMPRESA = re.compile(
    rf"((?:[{_L}][{_L}0-9\-]*\s+){{0,4}}[{_L}][{_L}0-9\-]*?)"
    rf"(?:\s?(spa|ltda\.?)|\s(limitada|s\.\s?a\.?|sa|eirl|e\.i\.r\.l\.))(?=$|[\s,;:)!])", re.I)
_TIPOS = {"spa": "SpA", "ltda": "Ltda.", "limitada": "Limitada", "sa": "S.A.", "eirl": "EIRL"}
_NO_NOMBRE = {"hoy", "manana", "mañana", "refrigerado", "refrigerada", "pallets", "pallet", "toneladas", "de", "a",
              "empresa", "razon", "razón", "social", "la", "el", "mi", "es", "soy", "rut", "y", "con", "para",
              "nombre", "somos", "desde", "hasta", "seco", "seca", "rampla", "cama", "baja", "la empresa"}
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
    return bool(RE_RUT_APROX.search(texto or ""))


def sin_rut(texto: str) -> str:
    return re.sub(r"\brut\b\s*:?", " ", RE_RUT_APROX.sub(" ", texto or ""), flags=re.I)


def _bonito(nombre: str) -> str:
    return " ".join(p if any(c.isupper() for c in p) else p.capitalize() for p in nombre.split())


def empresa(texto: str) -> Optional[str]:
    """Razón social escrita en el texto (termina en SpA, Ltda, S.A., Limitada o EIRL), en cualquier formato."""
    for m in RE_EMPRESA.finditer(sin_rut(texto)):
        palabras = m.group(1).split()
        while palabras and palabras[0].lower() in _NO_NOMBRE:
            palabras.pop(0)
        if not palabras:
            continue
        tipo = (m.group(2) or m.group(3)).lower().replace(" ", "").replace(".", "")
        return f"{_bonito(' '.join(palabras))} {_TIPOS.get(tipo, tipo.upper())}"
    return None


def empresa_libre(texto: str) -> Optional[str]:
    """Si el cliente respondió solo un nombre (sin SpA/Ltda), se toma tal cual: mejor que preguntar de nuevo."""
    t = re.sub(r"\s+", " ", re.sub(r"[^\w&\- ]", " ", sin_rut(texto))).strip()
    if 3 <= len(t) <= 60 and re.search(r"[A-Za-zÁÉÍÓÚÑáéíóúñ]{3}", t) and not re.search(r"\d", t):
        return _bonito(t)
    return None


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
