"""Almacenamiento local de evidencia con hash y hora del sistema."""
import hashlib
import re
from datetime import datetime, timezone
from pathlib import Path

from app.config import ROOT
from bot.modelos import Evidencia


def guardar(pedido_id: str, tipo: str, contenido: bytes, nombre: str, mime: str) -> Evidencia:
    if tipo not in ("recepcion", "entrega"):
        raise ValueError("tipo de evidencia inválido")
    ahora = datetime.now(timezone.utc).astimezone()
    digest = hashlib.sha256(contenido).hexdigest()
    ext = Path(nombre or "evidencia.bin").suffix.lower()
    if not re.fullmatch(r"\.[a-z0-9]{1,8}", ext):
        ext = ".bin"
    evidencia_id = f"E-{ahora.strftime('%Y%m%d%H%M%S')}-{digest[:10]}"
    carpeta = ROOT / "data" / "evidencia" / pedido_id
    carpeta.mkdir(parents=True, exist_ok=True)
    destino = carpeta / f"{evidencia_id}{ext}"
    destino.write_bytes(contenido)
    return Evidencia(id=evidencia_id, pedido_id=pedido_id, tipo=tipo, creada_en=ahora.isoformat(),
                     nombre=nombre or destino.name, ruta=str(destino.relative_to(ROOT)),
                     mime=mime or "application/octet-stream", tamano=len(contenido), sha256=digest)
