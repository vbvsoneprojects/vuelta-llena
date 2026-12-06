"""Entender lo que escribe o dice (nota de voz ya transcrita) un camionero o un proveedor.

Reglas deterministas en español chileno. Si hay LLM configurado, se usa primero y las reglas quedan de respaldo.
"""
import re
from typing import Optional

from app.geo import buscar_lugares, normalizar
from bot.modelos import Camion, Interpretacion
from extraction import llm_client
from extraction.mock_parser import FRIO_PALABRAS, TIPOS_CARGA, _fecha, _precio, _ruta

NUM = r"(\d+(?:[.,]\d+)?)"
PALABRAS_NUM = {"un": 1, "una": 1, "uno": 1, "dos": 2, "tres": 3, "cuatro": 4, "cinco": 5, "seis": 6, "siete": 7,
                "ocho": 8, "nueve": 9, "diez": 10, "once": 11, "doce": 12, "trece": 13, "catorce": 14,
                "quince": 15, "veinte": 20, "treinta": 30}
ORDINALES = {"primer": 1, "primera": 1, "primero": 1, "segunda": 2, "segundo": 2, "tercera": 3, "tercero": 3,
             "cuarta": 4, "cuarto": 4, "quinta": 5, "quinto": 5}
M3_POR_PALLET = 1.5

SI = ("si", "sii", "dale", "confirma", "confirmo", "ya", "ok", "bueno", "de una", "listo", "hagale", "vamos",
      "acepto", "obvio", "claro", "perfecto", "me sirve", "la tomo", "lo tomo", "tomala", "sigue", "busca")
NO = ("no", "nop", "nopo", "paso", "rechazo", "rechaza", "no gracias", "despues", "ahora no")


def _f(x: str) -> float:
    return float(x.replace(",", "."))


def _con_numeros(t: str) -> str:
    """'doce metros' -> '12 metros' (las transcripciones a veces traen números en palabras)."""
    return re.sub(r"\b(" + "|".join(PALABRAS_NUM) + r")\b(?=\s+(?:metros?|mts?|m|toneladas?|tons?|kilos?|kg|pallets?|cubos?))",
                  lambda m: str(PALABRAS_NUM[m.group(1)]), t)


def afirmacion(texto: str) -> Optional[bool]:
    t = " " + re.sub(r"[,.!¿?]", " ", normalizar(texto)) + " "
    t = re.sub(r"\s+", " ", t)
    if any(f" {p} " in t for p in NO) or t.strip().startswith("no "):
        return False
    if any(f" {p} " in t for p in SI):
        return True
    return None


def elecciones(texto: str) -> list[int]:
    """'la 1' -> [1]; 'la 1 y la 3' -> [1, 3]; 'todas' -> [0]; 'la segunda' -> [2]."""
    t = normalizar(texto)
    if re.search(r"\b(todas?|todos|las tres|las dos|todo lo que quepa|llename|lléname|llenalo)\b", t):
        return [0]
    nums = [int(n) for n in re.findall(r"(?<![\d.,$])\b(\d{1,2})\b(?!\s*(?:lucas|mil|kg|kilos|ton|m|metros|pallets|%))", t)]
    nums += [v for k, v in ORDINALES.items() if re.search(rf"\b{k}\b", t)]
    nums += [v for k, v in PALABRAS_NUM.items() if v <= 9 and re.search(rf"\b(?:la|el|opcion|numero)\s+{k}\b", t)]
    vistos = []
    for n in nums:
        if 1 <= n <= 9 and n not in vistos:
            vistos.append(n)
    return vistos


def camion(texto: str) -> Optional[Camion]:
    """Medidas, peso y tipo del camión. None si el mensaje no habla del camión."""
    t = _con_numeros(normalizar(texto))
    c = Camion()
    hay = False
    if m := re.search(NUM + r"\s*(?:m|mts|metros)?\s*(?:x|por)\s*" + NUM + r"\s*(?:m|mts|metros)?\s*(?:x|por)\s*" + NUM, t):
        # orden posicional: largo x ancho x alto (no reordenar; 2,5x2,6 ≠ 2,6x2,5)
        largo, ancho, alto = _f(m.group(1)), _f(m.group(2)), _f(m.group(3))
        c.largo_m, c.ancho_m, c.alto_m = largo, ancho, alto
        hay = True
    for campo, palabra in (("largo_m", "largo"), ("ancho_m", "ancho"), ("alto_m", "alto")):
        m = re.search(NUM + r"\s*(?:m|mts|metros)?\s*(?:de\s+)?" + palabra, t) or \
            re.search(palabra + r"\s*(?:de\s+)?" + NUM, t)
        if m:
            setattr(c, campo, _f(m.group(1)))
            hay = True
    if not c.largo_m and (m := re.search(r"(?:camion|rampla|carro|semi)\w*\s+de\s+" + NUM + r"\s*(?:m|mts|metros)\b(?!\s*cub)", t)):
        c.largo_m = _f(m.group(1))
        hay = True
    if m := re.search(NUM + r"\s*(?:m3|m³|metros cubicos|metro cubico|cubos|mt3)", t):
        c.volumen_m3 = _f(m.group(1))
        hay = True
    if m := re.search(NUM + r"\s*(?:toneladas?|tons?|tn|t)\b", t):
        c.capacidad_kg = int(_f(m.group(1)) * 1000)
        hay = True
    elif m := re.search(r"(\d{1,3}(?:\.\d{3})+|\d{3,6})\s*(?:kilos?|kg|kgs|kilogramos)\b", t):
        c.capacidad_kg = int(m.group(1).replace(".", ""))
        hay = True
    if re.search(r"\b(3/4|tres cuartos)\b", t):
        c.capacidad_kg = c.capacidad_kg or 5000
        c.largo_m, c.ancho_m, c.alto_m = c.largo_m or 4.5, c.ancho_m or 2.1, c.alto_m or 2.1
        hay = True
    if "cama baja" in t:
        c.tipo, hay = "cama_baja", True
    elif any(p in t for p in FRIO_PALABRAS) or "refri" in t:
        c.tipo, hay = "refrigerado", True
    habla_de_camion = re.search(r"\b(mi camion|camion|rampla|semirremolque|carro|furgon|tolva|medidas|capacidad)\b", t)
    return c if hay and (habla_de_camion or c.largo_m or c.volumen_m3) else None


def lugares_chofer(texto: str) -> tuple[Optional[str], Optional[str]]:
    """'Estoy en Chillán y vuelvo a Santiago' -> ('Chillán', 'Santiago')."""
    t = normalizar(texto)
    ubic = dest = None
    for pos, nombre in buscar_lugares(texto):
        antes = t[max(0, pos - 32):pos]
        if re.search(r"\b(vuelvo|volver|vuelta|regreso|regresar|retorno|voy|vamos|para|pa|hacia|hasta|destino|subo|bajo)\b[^,.]*$", antes) \
                and not re.search(r"\b(estoy|ando|quede|quedo|descargo|descargue|desde|en)\s*$", antes):
            dest = dest or nombre
        else:
            ubic = ubic or nombre
    return ubic, dest


def pedido(texto: str) -> dict:
    """Datos de una carga que quiere mover un proveedor."""
    t = _con_numeros(normalizar(texto))
    origen, destino = _ruta(texto)
    d: dict = {"origen": origen, "destino": destino}
    if m := re.search(NUM + r"\s*(?:toneladas?|tons?|tn|t)\b", t):
        d["peso_kg"] = int(_f(m.group(1)) * 1000)
    elif m := re.search(r"(\d{1,3}(?:\.\d{3})+|\d{2,6})\s*(?:kilos?|kg|kgs|kilogramos)\b", t):
        d["peso_kg"] = int(m.group(1).replace(".", ""))
    if m := re.search(NUM + r"\s*(?:m3|m³|metros cubicos|metro cubico|cubos|mt3)", t):
        d["volumen_m3"] = _f(m.group(1))
    if m := re.search(r"(\d{1,2})\s*(?:pallets?|palets?|pallet|plts?)\b", t):
        d["pallets"] = int(m.group(1))
        d.setdefault("volumen_m3", round(d["pallets"] * M3_POR_PALLET, 1))
    d["precio"] = _precio(t)
    d["fecha"] = _fecha(t)
    d["descripcion"] = next((nombre for clave, nombre in TIPOS_CARGA if clave in t), None)
    d["requiere_frio"] = any(p in t for p in FRIO_PALABRAS)
    return {k: v for k, v in d.items() if v not in (None, False)}


def rut(texto: str) -> Optional[str]:
    if m := re.search(r"\b(\d{1,2}\.?\d{3}\.?\d{3}-?[\dkK])\b", texto):
        return m.group(1)
    return None


def interpretar_reglas(texto: str, rol: Optional[str]) -> Interpretacion:
    t = normalizar(texto)
    r = Interpretacion(afirmacion=afirmacion(texto), elecciones=elecciones(texto))
    if re.search(r"\b(soy camionero|soy chofer|soy transportista|tengo (un )?camion|mi camion|camionero)\b", t):
        r.rol = "chofer"
    elif re.search(r"\b(necesito (mandar|enviar|mover|trasladar|transportar|un camion|camion|flete)|tengo una carga|"
                   r"busco (un )?camion|proveedor|empresa|quiero (mandar|enviar)|mandar una carga|flete para|"
                   r"quien (me )?(puede|podria) llevar|me (pueden|puede) llevar|cotizar|cotizacion)\b", t):
        r.rol = "proveedor"

    if rut_txt := rut(texto):
        r.rut, r.intencion = rut_txt, "rut"
        return r

    if rol != "proveedor" and (cam := camion(texto)):
        r.camion, r.intencion = cam, "camion"
        r.ubicacion, r.destino = lugares_chofer(texto)
        return r
    if re.search(r"\b(pedidos?|mis (viajes|cargas|entregas)|que (tengo|llevo)|cuantos (tengo|llevo)|como voy|estado)\b", t):
        r.intencion = "mis_pedidos"
        return r
    if re.search(r"\b(busca(r|me)? (mas|otros?)|mas (postores|camioneros|camiones|ofertas|opciones)|otros (postores|camioneros))\b", t):
        r.intencion = "buscar_mas"
        return r

    if rol == "proveedor" or (rol is None and r.rol == "proveedor"):
        datos = pedido(texto)
        if datos.get("origen") or datos.get("destino") or datos.get("peso_kg") or datos.get("pallets"):
            r.intencion = "publicar"
            for k, v in datos.items():
                setattr(r, k, v)
            return r
    else:
        ubic, dest = lugares_chofer(texto)
        if ubic or dest:
            r.ubicacion, r.destino, r.intencion = ubic, dest, "ubicacion"
            return r
        if re.search(r"\b(viajes?|cargas?|opciones|busca(r|me)?|buscame|hay algo|que hay|trabajo|pega|ofertas?)\b", t):
            r.intencion = "buscar"
            return r

    if r.elecciones:
        r.intencion = "elegir"
    elif r.afirmacion is True:
        r.intencion = "afirmar"
    elif r.afirmacion is False:
        r.intencion = "negar"
    elif re.search(r"\b(hola|buenas|buenos dias|buenas tardes|buenas noches|alo|wena|hey)\b", t):
        r.intencion = "saludo"
    elif r.rol:
        r.intencion = "rol"
    elif re.search(r"\b(ayuda|como funciona|que haces|menu)\b", t):
        r.intencion = "ayuda"
    return r


SYSTEM_LLM = """Eres el asistente de WhatsApp de Vuelta Llena, que conecta camioneros chilenos con proveedores de carga.
El rol del usuario es: {rol}. Interpreta su mensaje (puede ser una nota de voz transcrita, con jerga chilena:
"lucas" = miles de pesos, "stgo" = Santiago, "sn antonio" = San Antonio).
Intenciones: saludo; rol (dice si es camionero o proveedor); camion (describe su camión: medidas, peso, tipo);
ubicacion (dónde está el camionero y adónde va); buscar (el camionero pide viajes o cargas disponibles);
mis_pedidos (pregunta qué pedidos o cargas tiene); elegir (elige opciones por número: elecciones = [1, 3], o [0] si dice "todas");
afirmar; negar; buscar_mas (pide más postores o camioneros); publicar (el proveedor describe una carga que quiere mover);
rut; ayuda; otro.
Pesos siempre en kg (5 toneladas = 5000). Precios en pesos enteros. No inventes datos: deja en null lo que no dice."""


async def interpretar(texto: str, rol: Optional[str]) -> Interpretacion:
    reglas = interpretar_reglas(texto, rol)
    if not llm_client.disponible():
        return reglas
    llm = await llm_client.completar_json(SYSTEM_LLM.format(rol=rol or "desconocido"), texto, Interpretacion)
    if llm is None:
        return reglas
    # Las reglas son más confiables para lugares (usan el diccionario de geo) y números de opciones.
    from app.geo import canonico
    for campo in ("ubicacion", "destino", "origen"):
        valor = getattr(llm, campo)
        setattr(llm, campo, canonico(valor) if valor else getattr(reglas, campo))
    if not llm.elecciones:
        llm.elecciones = reglas.elecciones
    return llm
