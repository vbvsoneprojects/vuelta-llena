"""Reproductor: publica los mensajes semilla uno por uno, como si llegaran en vivo al grupo."""
import asyncio
import json
from pathlib import Path
from typing import Awaitable, Callable, Optional

from app.config import settings
from app.events import bus
from app.models import Mensaje

SEED = Path(__file__).with_name("seed_messages.json")
TURBO_S = 0.07


def cargar_semilla() -> list[Mensaje]:
    datos = json.loads(SEED.read_text(encoding="utf-8"))
    return [Mensaje(**d) for d in datos]


class Reproductor:
    def __init__(self, on_mensaje: Callable[[Mensaje], Awaitable[None]]):
        self.on_mensaje = on_mensaje
        self.mensajes = cargar_semilla()
        self.pos = 0
        self.intervalo = settings.PLAYER_INTERVAL_S
        self.turbo = False
        self.corriendo = False
        self._task: Optional[asyncio.Task] = None
        self.terminado = asyncio.Event()

    def estado(self) -> dict:
        return {"pos": self.pos, "total": len(self.mensajes), "corriendo": self.corriendo,
                "intervalo": self.intervalo, "turbo": self.turbo}

    def _publicar_estado(self) -> None:
        bus.publish("reproductor", self.estado())

    def iniciar(self) -> None:
        if self._task and not self._task.done():
            self.corriendo = True
        else:
            self.corriendo = True
            self._task = asyncio.create_task(self._loop())
        self._publicar_estado()

    def pausar(self) -> None:
        self.corriendo = False
        self._publicar_estado()

    def velocidad(self, intervalo: float) -> None:
        self.intervalo = max(0.1, min(10.0, intervalo))
        self._publicar_estado()

    def acelerar(self) -> None:
        """El agente 'lee de corrido' lo que queda del grupo."""
        self.turbo = True
        self.iniciar()

    def reiniciar(self) -> None:
        if self._task:
            self._task.cancel()
        self._task = None
        self.pos, self.corriendo, self.turbo = 0, False, False
        self.terminado = asyncio.Event()
        self._publicar_estado()

    async def _loop(self) -> None:
        while self.pos < len(self.mensajes):
            if not self.corriendo:
                await asyncio.sleep(0.1)
                continue
            msg = self.mensajes[self.pos]
            self.pos += 1
            await self.on_mensaje(msg)
            self._publicar_estado()
            await asyncio.sleep(TURBO_S if self.turbo else self.intervalo)
        self.corriendo = False
        self.terminado.set()
        self._publicar_estado()
