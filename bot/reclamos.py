"""Reclamos estructurados entre proveedor y camionero.

Cada reclamo tiene: razón, severidad, evidencia requerida, actor que reclama, actor reclamado, pedido, SLA de respuesta y escalación.
"""
import time
from datetime import datetime, timezone
from typing import Literal, Optional

from pydantic import BaseModel, Field


class Reclamo(BaseModel):
    id: str
    pedido_id: str
    razon: Literal["pago_tarde", "carga_incorrecta", "no_entrega", "atraso", "no_respuesta", "otro"]
    severidad: Literal["baja", "media", "alta"] = "media"
    actor_que_reclama: Literal["camionero", "proveedor"]
    actor_reclamado: Literal["camionero", "proveedor"]
    motivo: str = ""
    evidencia: list[str] = Field(default_factory=list)   # ids de evidencia
    sla_respuesta_s: int = 172800                         # 48 horas por defecto
    escalado: bool = False
    resuelto: bool = False
    resolucion: str = ""
    creado: float = Field(default_factory=time.time)
    actualizado: float = Field(default_factory=time.time)

    def sla_expirado(self) -> bool:
        return (time.time() - self.creado) > self.sla_respuesta_s

    def escalado_por_sla(self) -> bool:
        if not self.escalado and self.sla_expirado() and not self.resuelto:
            self.escalado = True
            self.actualizado = time.time()
            return True
        return False


def crear(pedido_id: str, razon: str, severidad: str, actor_que_reclama: str, actor_reclamado: str,
          motivo: str = "", evidencia: Optional[list[str]] = None) -> Reclamo:
    now = datetime.now(timezone.utc).astimezone()
    rid = f"R-{now.strftime('%Y%m%d%H%M%S')}-{int(time.time() * 1000) % 100000:05d}"
    return Reclamo(
        id=rid,
        pedido_id=pedido_id,
        razon=razon,
        severidad=severidad,
        actor_que_reclama=actor_que_reclama,
        actor_reclamado=actor_reclamado,
        motivo=motivo,
        evidencia=evidencia or [],
        creado=time.time(),
        actualizado=time.time(),
    )
