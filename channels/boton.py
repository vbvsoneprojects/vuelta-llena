"""Botón de voz del chofer: una página que se agrega a la pantalla de inicio del celular.

El chofer toca el ícono "Vuelta Llena", toca el botón gigante y habla. El audio llega al mismo agente que
atiende su chat de Telegram, y la respuesta vuelve con voz al botón y al chat.
Cada chofer tiene un link personal (/boton?t=...) firmado con el token del bot: no hay usuarios ni contraseñas.

También hay un asistente directo (/asistente?t=...): escucha «Oye Vuelta Llena» de forma continua en el
navegador y, al detectar la palabra, captura el pedido y lo pasa al mismo agente.
"""
import hashlib
import hmac
import os
import re
import struct
import zlib
from typing import Optional

from app.config import settings

NOMBRES: dict[str, str] = {}   # chat_id -> nombre del chofer (para la ficha que ve el cliente)

# La palabra de activación: «Oye Vuelta Llena» (con o sin "oye", con o sin puntuación)
_WAKE_RE = re.compile(r"^\s*(?:oye|oiga|hey|hola|ehi|ok|bien|genial)?\s*vuelta[\s\-]*llena[,.\s:]*", re.I)


def quitar_wake(texto: str) -> str:
    """Quita la palabra de activación del texto; deja solo el pedido.

    "Oye Vuelta Llena, quiero una carga a San Antonio" -> "quiero una carga a San Antonio"
    "Oye Vuelta Llena" -> "" (solo la palabra de activación)
    "Quiero una carga" -> "Quiero una carga" (sin palabra de activación, intacto)
    """
    return _WAKE_RE.sub("", (texto or "").strip(), count=1).strip()


def _firma(chat_id: str) -> str:
    return hmac.new(settings.TELEGRAM_BOT_TOKEN.encode(), str(chat_id).encode(), hashlib.sha256).hexdigest()[:16]


def token(chat_id: str) -> str:
    return f"{chat_id}.{_firma(chat_id)}"


def chat_de(tok: str) -> Optional[str]:
    """chat_id del chofer si el token es válido."""
    if not tok or "." not in tok or not settings.TELEGRAM_BOT_TOKEN:
        return None
    chat_id, firma = tok.rsplit(".", 1)
    return chat_id if hmac.compare_digest(firma, _firma(chat_id)) else None


def base_url() -> str:
    if settings.PUBLIC_BASE_URL:
        return settings.PUBLIC_BASE_URL.rstrip("/")
    dominio = os.getenv("RAILWAY_PUBLIC_DOMAIN", "")      # Railway la define sola
    return f"https://{dominio}" if dominio else "http://localhost:8000"


def link(chat_id: str) -> str:
    return f"{base_url()}/boton?t={token(chat_id)}"


def asistente_link(chat_id: str) -> str:
    return f"{base_url()}/asistente?t={token(chat_id)}"


def icono_png(tam: int = 192) -> bytes:
    """Ícono simple (círculo blanco sobre verde) generado sin dependencias."""
    verde, blanco = (11, 110, 79), (255, 255, 255)
    c, r = tam / 2, tam * 0.30
    filas = []
    for y in range(tam):
        fila = bytearray([0])
        for x in range(tam):
            fila += bytes(blanco if (x - c) ** 2 + (y - c) ** 2 <= r * r else verde)
        filas.append(bytes(fila))

    def bloque(tipo, datos):
        return struct.pack(">I", len(datos)) + tipo + datos + struct.pack(">I", zlib.crc32(tipo + datos) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + bloque(b"IHDR", struct.pack(">IIBBBBB", tam, tam, 8, 2, 0, 0, 0))
            + bloque(b"IDAT", zlib.compress(b"".join(filas), 9)) + bloque(b"IEND", b""))
