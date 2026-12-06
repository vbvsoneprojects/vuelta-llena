"""Contratos compartidos entre módulos. Si cambias algo aquí, avisa al resto."""
from typing import Literal, Optional

from pydantic import BaseModel, Field

TipoCamion = Literal["refrigerado", "seco", "cama_baja"]


class Mensaje(BaseModel):
    id: int
    autor: str
    texto: str
    hora: str = ""                      # "14:52", hora de llegada al grupo
    es_audio: bool = False              # audio ya transcrito
    fuente: str = "grupo"              # "grupo" (WhatsApp) o "web" (scraping)
    url: Optional[str] = None
    ref: Optional[str] = None           # "tg:<chat_id>:<message_id>:<user_id>" si vino de un grupo real de Telegram


class PerfilViaje(BaseModel):
    origen: str                         # ciudad/comuna donde queda libre
    destino: str                        # adónde quiere volver
    hora_disponible: str = "15:00"      # HH:MM
    tipo_camion: TipoCamion = "seco"
    capacidad_pallets: Optional[int] = None
    capacidad_ton: Optional[float] = None
    precio_minimo: int = 0              # CLP
    rendimiento_km_l: Optional[float] = None   # del registro del chofer
    texto_original: str = ""


class Carga(BaseModel):
    id: str = ""
    mensaje_id: int = 0
    origen: Optional[str] = None
    destino: Optional[str] = None
    fecha: Optional[str] = None         # "hoy", "mañana" o None
    hora: Optional[str] = None          # HH:MM
    tipo_carga: Optional[str] = None
    pallets: Optional[int] = None
    toneladas: Optional[float] = None
    requiere_frio: bool = False
    requiere_cama_baja: bool = False
    precio: Optional[int] = None        # CLP
    contacto: str = ""
    empresa: Optional[str] = None       # razón social declarada por el cliente
    rut: Optional[str] = None           # RUT de la empresa, validado
    texto_original: str = ""
    confianza: float = Field(0.5, ge=0, le=1)
    duplicada_de: Optional[str] = None
    fuente: str = "grupo"              # de dónde salió: "grupo" o "web"
    url: Optional[str] = None
    ref: Optional[str] = None


class ClasificacionMensaje(BaseModel):
    """Resultado de leer un mensaje del grupo."""
    tipo: Literal["carga", "spam", "saludo", "otro"]
    carga: Optional[Carga] = None


class Match(BaseModel):
    carga: Carga
    puntaje: int = 0                    # 0-100
    desvio_km: float = 0
    km_cargado: float = 0
    descartada: bool = False
    motivo: Optional[str] = None        # por qué se descartó
    explicacion: list[str] = []         # frases cortas, en orden de importancia
    precio_objetivo: Optional[int] = None
    verificacion: Optional[dict] = None   # resultado de verification/croma.py
    cotizacion: Optional[dict] = None     # costos del viaje y precio sugerido (matching/costos.py)


class LineaConversacion(BaseModel):
    rol: Literal["agente", "contraparte"]
    texto: str


class ResultadoNegociacion(BaseModel):
    carga_id: str
    acuerdo: bool
    precio_final: Optional[int] = None
    hora_carga: Optional[str] = None
    direccion: Optional[str] = None
    transcript: list[LineaConversacion] = []
    modo: Literal["mock", "navegador", "telefono", "telegram"] = "mock"
