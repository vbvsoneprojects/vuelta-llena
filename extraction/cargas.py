"""Mensajes del grupo -> cargas estructuradas. LLM si está disponible; si no (o si falla), parser por reglas."""
from typing import Literal, Optional

from pydantic import BaseModel

from app.geo import canonico
from app.models import Carga, ClasificacionMensaje, Mensaje
from extraction import llm_client, mock_parser

SYSTEM = """Eres un despachador de transporte de carga en Chile. Lees mensajes de grupos de WhatsApp de
camioneros, con faltas de ortografía y jerga chilena:
- "lucas" o "mil" = miles de pesos (400 lucas = 400000). "palo" = millón.
- "stgo" = Santiago, "sn antonio" = San Antonio, "valpo" = Valparaíso, "rgua" = Rancagua.
- "reefer", "termo", "refrigerado" = requiere frío. Las cerezas, la fruta fresca y los congelados requieren frío.
- "cama baja" se usa para maquinaria y cargas sobredimensionadas.
- "urgte"/"urgente"/"hoy" = fecha hoy.
Clasifica el mensaje como "carga" (alguien ofrece una carga y busca camión), "spam" (ventas, publicidad),
"saludo" o "otro". Si es carga, extrae los campos; deja en null lo que el mensaje no dice. No inventes datos.
Si dice "carga en X" o "retiro en X", X es el origen. Precio siempre en pesos enteros.
Horas en formato HH:MM de 24 horas."""


class _CargaLLM(BaseModel):
    origen: Optional[str] = None
    destino: Optional[str] = None
    fecha: Optional[str] = None
    hora: Optional[str] = None
    tipo_carga: Optional[str] = None
    pallets: Optional[int] = None
    toneladas: Optional[float] = None
    requiere_frio: bool = False
    requiere_cama_baja: bool = False
    precio: Optional[int] = None
    contacto: Optional[str] = None


class _RespuestaLLM(BaseModel):
    tipo: Literal["carga", "spam", "saludo", "otro"]
    carga: Optional[_CargaLLM] = None


async def extraer(msg: Mensaje) -> tuple[ClasificacionMensaje, str]:
    """Devuelve (clasificación, fuente) donde fuente es 'llm' o 'reglas'."""
    r = await llm_client.completar_json(SYSTEM, f"Autor: {msg.autor}\nMensaje: {msg.texto}", _RespuestaLLM)
    if r is None:
        return mock_parser.extraer_carga(msg), "reglas"
    if r.tipo != "carga" or r.carga is None:
        return ClasificacionMensaje(tipo=r.tipo), "llm"
    d = r.carga.model_dump()
    d["origen"], d["destino"] = canonico(d["origen"]) or d["origen"], canonico(d["destino"]) or d["destino"]
    d["contacto"] = d["contacto"] or msg.autor
    carga = Carga(**d, mensaje_id=msg.id, texto_original=msg.texto, confianza=0.9)
    carga.id = mock_parser.id_carga(carga)
    return ClasificacionMensaje(tipo="carga", carga=carga), "llm"
