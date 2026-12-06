"""Registro del camionero: una sola vez, por chat (texto o voz).

Guarda nombre, RUT, licencia, patente, camión, capacidad y rendimiento. Después, al pedir una vuelta,
el chofer solo dice dónde queda libre, adónde vuelve y a qué hora: el resto sale de su registro.
"""
import re
from typing import Optional

from app import db
from app.geo import normalizar
from extraction import formatos, identidad
from extraction.mock_parser import _RE_PALLETS, _RE_TON

CAMIONES = {"refrigerado": "refrigerado", "seco": "rampla seca", "cama_baja": "cama baja"}

# chat_id -> {"paso": int, "datos": dict, "pendiente": str | None}
_en_curso: dict[str, dict] = {}


def _camion(texto: str) -> Optional[tuple[str, bool]]:
    t = normalizar(texto)
    if "cama baja" in t or "camabaja" in t:
        tipo = "cama_baja"
    elif any(p in t for p in ("refriger", "frio", "reefer", "termo")):
        tipo = "refrigerado"
    elif any(p in t for p in ("seco", "seca", "rampla", "plano", "furgon", "sider", "carga general")):
        tipo = "seco"
    else:
        return None
    simple = any(p in t for p in ("simple", "camion 3/4", "tres cuartos", "rigido", "sin rampla"))
    return tipo, not simple


def _nombre(t: str):
    t = re.sub(r"^(me llamo|soy|mi nombre es)\s+", "", t.strip(), flags=re.I).strip(" .")
    return (t.title(), None) if len(t) >= 3 and not any(c.isdigit() for c in t) else (None, "dime tu nombre y apellido")


def _rut(t: str):
    r = identidad.validar_rut(t)
    if r:
        return r, None
    return None, ("ese RUT no es válido: revisa el dígito verificador" if identidad.tiene_rut(t)
                  else "dime tu RUT con guion y dígito verificador, por ejemplo 12.345.678-5")


def telefono(t: str) -> Optional[str]:
    """Celular chileno: +56 9 XXXX XXXX. Acepta 9 1234 5678, +56912345678 o 12345678."""
    d = re.sub(r"\D", "", t)
    if d.startswith("56"):
        d = d[2:]
    if len(d) == 8:
        d = "9" + d
    if len(d) == 9 and d.startswith("9"):
        return f"+56 9 {d[1:5]} {d[5:]}"
    return None


def _telefono(t: str):
    n = telefono(t)
    return (n, None) if n else (None, "dime tu celular, por ejemplo 9 1234 5678")


def correo(t: str) -> Optional[str]:
    """Correo escrito o dictado ("juan arroba gmail punto com")."""
    x = t.strip().lower()
    x = re.sub(r"\s*\barroba\b\s*", "@", x)
    x = re.sub(r"\s*\bpunto\b\s*", ".", x)
    x = re.sub(r"\s*\bguion bajo\b\s*", "_", x)
    x = re.sub(r"\s*\bguion\b\s*", "-", x)
    m = re.search(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", x.replace(" ", ""))
    return m.group(0) if m else None


def _correo(t: str):
    if re.fullmatch(r"\s*(no|no tengo|nop|ninguno|omitir|saltar|despues|después)[.!]?\s*", t.lower()):
        return "", None
    c = correo(t)
    return (c, None) if c else (None, "escríbeme tu correo, por ejemplo juan@gmail.com, o di \"no\"")


def _licencia(t: str):
    c = identidad.licencia(t)
    return (c, None) if c else (None, "dime la clase de tu licencia profesional, por ejemplo A5")


def _patente(t: str):
    p = formatos.patente(t)
    return (p, None) if p else (None, "dime la patente del camión, por ejemplo HJKL-23")


def _tipo(t: str):
    c = _camion(t)
    return (c, None) if c else (None, "dime si es rampla refrigerada, rampla seca o cama baja (o camión simple)")


def _capacidad(t: str):
    n = normalizar(t)
    pal, ton = _RE_PALLETS.search(n), _RE_TON.search(n)
    if not (pal or ton):
        return None, "dime cuánto te cabe, por ejemplo 24 pallets o 26 toneladas"
    return {"pallets": int(pal.group(1)) if pal else None,
            "toneladas": float(ton.group(1).replace(",", ".")) if ton else None}, None


def _rendimiento(t: str):
    n = normalizar(t)
    if any(p in n for p in ("no se", "nose", "no sé", "ni idea", "omitir", "saltar")):
        return 2.6, None
    m = re.search(r"(\d+(?:[.,]\d+)?)", n)
    if m and 1.0 <= float(m.group(1).replace(",", ".")) <= 6.0:
        return float(m.group(1).replace(",", ".")), None
    return None, "dime cuántos kilómetros por litro rinde cargado (por ejemplo 2,6) o di \"no sé\""


PASOS = [
    ("nombre", "¿Cuál es tu nombre y apellido?", _nombre),
    ("telefono", "¿A qué celular te llama el cliente cuando llegues?", _telefono),
    ("correo", "¿A qué correo te mando la confirmación de cada viaje? Escríbelo, o di \"no\".", _correo),
    ("rut", "¿Cuál es tu RUT?", _rut),
    ("licencia", "¿Qué clase de licencia profesional tienes? Por ejemplo A4 o A5.", _licencia),
    ("patente", "¿Cuál es la patente del camión?", _patente),
    ("camion", "¿Qué camión es? Rampla refrigerada, rampla seca, cama baja, o camión simple.", _tipo),
    ("capacidad", "¿Cuánto te cabe? Pallets o toneladas.", _capacidad),
    ("rendimiento", "Última: ¿cuántos kilómetros por litro rinde cargado? Si no sabes, di \"no sé\".", _rendimiento),
]


def _empresa(t: str):
    e = identidad.empresa(t) or identidad.empresa_libre(t)
    return (e, None) if e else (None, "dime la razón social de tu empresa, por ejemplo Frutícola Demo SpA")


def _tipo_cliente(t: str):
    n = normalizar(t)
    if re.search(r"natural|persona|particular|yo mismo|a mi nombre|independiente", n):
        return "natural", None
    if re.search(r"empresa|sociedad|spa|ltda|limitada|pyme|compania|negocio|juridica", n):
        return "empresa", None
    return None, "dime \"persona natural\" o \"empresa\""


PASOS_CLIENTE = [
    ("nombre", "¿Cuál es tu nombre y apellido?", _nombre),
    ("telefono", "¿A qué celular te llama el chofer cuando llegue a cargar?", _telefono),
    ("correo", "¿A qué correo te mando la confirmación de cada trato? Escríbelo, o di \"no\".", _correo),
    ("tipo", "¿Mandas la carga como persona natural o como empresa?", _tipo_cliente),
]
PASOS_EMPRESA = [
    ("empresa", "¿Cuál es la razón social de la empresa? Por ejemplo, Frutícola Demo SpA.", _empresa),
    ("rut", "¿Cuál es el RUT de la empresa?", _rut),
]
PASOS_NATURAL = [
    ("rut", "Última: ¿cuál es tu RUT?", _rut),
]


def _pasos_cliente(datos: dict) -> list:
    extra = {"empresa": PASOS_EMPRESA, "natural": PASOS_NATURAL}.get(datos.get("tipo"), [])
    return PASOS_CLIENTE + extra


def registrado(chat_id: str) -> Optional[dict]:
    """Ficha del chofer registrado con ese chat."""
    return db.chofer(chat_id)


def cliente(user_id: str) -> Optional[dict]:
    return db.cliente(user_id)


def en_curso(chat_id: str) -> bool:
    return str(chat_id) in _en_curso


def iniciar(chat_id: str, pendiente: Optional[str] = None, rol: Optional[str] = None) -> str:
    _en_curso[str(chat_id)] = {"paso": 0, "datos": {}, "pendiente": pendiente, "rol": rol}
    if rol == "chofer":
        return ("Antes de buscarte carga te registro una sola vez, así los clientes saben quién llega. "
                "Son 9 preguntas cortas; puedes responder hablando. " + PASOS[0][1])
    return "Bienvenido a Vuelta Llena. ¿Eres camionero o cliente que necesita mover carga?"


def _rol(texto: str) -> Optional[str]:
    t = normalizar(texto)
    if re.search(r"camion|chofer|conductor|transportista|manejo|camionero", t):
        return "chofer"
    if re.search(r"cliente|carga|empresa|dueno|duena|exporta|necesito|envio|despacho", t):
        return "cliente"
    return None


def responder(chat_id: str, texto: str) -> tuple[str, Optional[dict], Optional[str]]:
    """Procesa una respuesta. Devuelve (lo que el bot dice, ficha si terminó, viaje pendiente si había)."""
    estado = _en_curso[str(chat_id)]
    if estado["rol"] is None:
        rol = _rol(texto)
        if not rol:
            return "No te entendí: ¿eres camionero o cliente?", None, None
        estado["rol"] = rol
        if rol == "chofer":
            return iniciar(chat_id, estado["pendiente"], "chofer"), None, None
        return "Te registro como cliente, son preguntas cortas. " + PASOS_CLIENTE[0][1], None, None
    if estado["rol"] == "cliente":
        return _responder_cliente(chat_id, estado, texto)
    clave, _, validar = PASOS[estado["paso"]]
    valor, error = validar(texto)
    if error:
        return f"No te entendí bien: {error}.", None, None
    if clave == "camion":
        estado["datos"]["tipo_camion"], estado["datos"]["articulado"] = valor
    elif clave == "capacidad":
        estado["datos"].update({"capacidad_pallets": valor["pallets"], "capacidad_ton": valor["toneladas"]})
    else:
        estado["datos"][clave] = valor
    estado["paso"] += 1
    if estado["paso"] < len(PASOS):
        return PASOS[estado["paso"]][1], None, None

    d = estado["datos"]
    problema = identidad.licencia_sirve(d["licencia"], d["articulado"])
    d.update({"chat_id": str(chat_id), "licencia_ok": problema is None, "rol": "chofer"})
    db.guardar_chofer(chat_id, d)
    _en_curso.pop(str(chat_id), None)
    if problema:
        return (f"Guardé tus datos, pero ojo: {problema} (Ley de Tránsito 18.290). Con tu licencia {d['licencia']} "
                "no puedo ofrecerte a clientes. Si me equivoqué, escribe /registro y lo corregimos."), d, None
    return ("Listo, quedaste registrado: " + resumen(d) + ". Ahora solo dime dónde quedas libre, a qué hora "
            "y adónde vuelves."), d, estado["pendiente"]


def _responder_cliente(chat_id: str, estado: dict, texto: str):
    pasos = _pasos_cliente(estado["datos"])
    clave, _, validar = pasos[estado["paso"]]
    valor, error = validar(texto)
    if error:
        return f"No te entendí bien: {error}.", None, None
    estado["datos"][clave] = valor
    estado["paso"] += 1
    pasos = _pasos_cliente(estado["datos"])          # tras elegir natural o empresa cambian las preguntas
    if estado["paso"] < len(pasos):
        return pasos[estado["paso"]][1], None, None
    d = {**estado["datos"], "user_id": str(chat_id), "rol": "cliente"}
    _en_curso.pop(str(chat_id), None)
    if d["tipo"] == "natural":
        d["empresa"] = d["nombre"]                    # factura a su nombre: no se pide razón social
        return f"Listo, {d['nombre']}: quedaste registrado como persona natural, RUT {d['rut']}, celular {d['telefono']}.", d, None
    return f"Listo, {d['nombre']}: registré a {d['empresa']}, RUT {d['rut']}, celular {d['telefono']}.", d, None


async def turno(chat_id: str, texto: str, decir, enviar) -> Optional[str]:
    """Una respuesta dentro del registro. Al terminar: al chofer le entrega su botón; al cliente lo verifica.
    Devuelve el pedido de viaje que el chofer había dejado pendiente, si lo había."""
    respuesta, ficha, pendiente = responder(chat_id, texto)
    if not ficha:
        await decir(respuesta)
        return None
    from channels import telegram
    ficha["usuario_telegram"] = telegram.USUARIOS.get(str(chat_id))
    if ficha["rol"] == "chofer":
        db.guardar_chofer(chat_id, ficha)
    if ficha["rol"] == "cliente":
        from verification import croma
        v = await croma.verificar(ficha["empresa"], ficha["rut"])
        ficha["verificacion"] = v
        db.guardar_cliente(chat_id, ficha)
        await decir(respuesta + f" Verificación: {v['detalle']}. Ahora publica tus cargas en el grupo de cargas: "
                    "ya no necesitas poner tu RUT.")
        return None
    await decir(respuesta)
    if ficha.get("licencia_ok"):
        from channels import boton
        boton.NOMBRES[str(chat_id)] = ficha["nombre"]
        await enviar("🎙️ Tu botón para trabajar sin escribir:\n" + boton.link(chat_id) +
                     "\n\nÁbrelo y agrégalo a tu pantalla de inicio (menú del navegador → \"Agregar a pantalla "
                     "de inicio\"). Desde ahí tocas el botón y me hablas.")
        return pendiente
    return None


def resumen(d: dict) -> str:
    cap = " y ".join(x for x in (f"{d['capacidad_pallets']} pallets" if d.get("capacidad_pallets") else "",
                                 f"{d['capacidad_ton']:g} toneladas" if d.get("capacidad_ton") else "") if x)
    return (f"{d['nombre']}, celular {d.get('telefono', '—')}, RUT {d['rut']}, licencia {d['licencia']}, {CAMIONES[d['tipo_camion']]}"
            f"{' simple' if not d.get('articulado') else ''} patente {d['patente']}, {cap}")


def completar(texto: str, d: dict) -> str:
    """Agrega al pedido de viaje los datos del registro, para que el agente no se los pida de nuevo."""
    extra = [CAMIONES[d["tipo_camion"]] if d["tipo_camion"] != "seco" else "rampla seca"]
    if d.get("capacidad_pallets"):
        extra.append(f"{d['capacidad_pallets']} pallets")
    if d.get("capacidad_ton"):
        extra.append(f"{d['capacidad_ton']:g} toneladas")
    extra.append(f"patente {d['patente']}")
    return f"{texto}. " + ", ".join(extra)
