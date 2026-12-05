"""Orquestador: la máquina de estados del despachador.

idle -> escuchando -> leyendo -> matching -> llamando -> negociando -> esperando_confirmacion -> confirmado
                                         └-> esperando_cargas (si nada calza todavía)
"""
import asyncio
import logging
import time
from typing import Optional

from app import db
from app.config import settings
from app.events import bus
from app.geo import coords, km_ruta, normalizar
from app.models import Carga, Match, Mensaje, PerfilViaje, ResultadoNegociacion
from extraction import cargas as ext_cargas
from extraction import perfil as ext_perfil
from matching.engine import rankear
from negotiation import mock as neg_mock
from negotiation.policy import clp
from simulator.player import Reproductor
from voice import tts

log = logging.getLogger("agente")

SI = ("si", "sii", "dale", "confirma", "confirmo", "ya", "ok", "bueno", "de una", "listo", "hagale", "vamos", "acepto")
NO = ("no", "nop", "otra", "paso", "rechaz", "busca otra")


def _es_si(texto: str) -> Optional[bool]:
    t = " " + normalizar(texto).replace(",", " ").replace(".", " ").replace("!", " ") + " "
    if any(f" {p} " in t or t.strip().startswith(p) for p in NO):
        return False
    if any(f" {p} " in t for p in SI):
        return True
    return None


class Agente:
    def __init__(self) -> None:
        self.reproductor = Reproductor(self.recibir_mensaje)
        self._flujo: Optional[asyncio.Task] = None
        self._pendientes: set[asyncio.Task] = set()
        self.reset(publicar=False)

    # ---------- estado ----------
    def reset(self, publicar: bool = True) -> None:
        if getattr(self, "_flujo", None) and not self._flujo.done():
            self._flujo.cancel()
        for t in list(getattr(self, "_pendientes", ())):
            t.cancel()
        self._pendientes = set()
        self.estado = "idle"
        self.perfil: Optional[PerfilViaje] = None
        self.mensajes: list[dict] = []           # {mensaje, tipo, carga_id, duplicada}
        self.cargas: dict[str, Carga] = {}
        self.ranking: list[Match] = []
        self.intentadas: set[str] = set()
        self.negociacion: dict = {}               # {carga_id, contacto, transcript, resultado}
        self.propuesta: Optional[ResultadoNegociacion] = None
        self.chat_chofer: list[dict] = []
        self.contadores = {"km_evitados": 0.0, "plata": 0, "co2_kg": 0.0, "viajes": 0}
        self.reproductor.reiniciar()
        if publicar:
            bus.publish("snapshot", self.snapshot())

    def snapshot(self) -> dict:
        return {
            "estado": self.estado, "perfil": self.perfil, "mensajes": self.mensajes,
            "cargas": list(self.cargas.values()), "ranking": self.ranking, "negociacion": self.negociacion,
            "propuesta": self.propuesta, "chat_chofer": self.chat_chofer, "contadores": self.contadores,
            "reproductor": self.reproductor.estado(), "coords": self._coords(),
            "modos": {"llm": not settings.MOCK_LLM, "voz": not settings.MOCK_VOICE, "llamadas": not settings.MOCK_CALLS},
        }

    def _coords(self) -> dict:
        nombres = set()
        if self.perfil:
            nombres |= {self.perfil.origen, self.perfil.destino}
        for c in self.cargas.values():
            nombres |= {c.origen, c.destino}
        return {n: coords(n) for n in nombres if n and coords(n)}

    def _set_estado(self, estado: str, detalle: str = "") -> None:
        self.estado = estado
        bus.publish("estado", {"estado": estado, "detalle": detalle})

    async def _decir_al_chofer(self, texto: str) -> None:
        audio = await tts.sintetizar(texto)
        item = {"rol": "agente", "texto": texto, "audio": audio, "ts": time.time()}
        self.chat_chofer.append(item)
        bus.publish("chat_chofer", item)

    # ---------- grupo de cargas ----------
    async def recibir_mensaje(self, msg: Mensaje) -> None:
        item = {"mensaje": msg.model_dump(), "tipo": "pendiente", "carga_id": None, "duplicada": False}
        self.mensajes.append(item)
        bus.publish("mensaje", item)
        t = asyncio.create_task(self._clasificar(item, msg))
        self._pendientes.add(t)
        t.add_done_callback(self._pendientes.discard)

    async def _clasificar(self, item: dict, msg: Mensaje) -> None:
        clasif, fuente = await ext_cargas.extraer(msg)
        item["tipo"], item["fuente"] = clasif.tipo, fuente
        carga = clasif.carga
        if carga:
            if carga.id in self.cargas:
                carga.duplicada_de = carga.id
                item["duplicada"] = True
            else:
                self.cargas[carga.id] = carga
                db.guardar_carga(carga)
            item["carga_id"] = carga.id
        db.guardar_mensaje(msg, clasif.tipo, fuente)
        bus.publish("clasificacion", {**item, "carga": carga, "coords": self._coords() if carga else None})
        if carga and not carga.duplicada_de and self.perfil and self.estado in ("matching", "esperando_cargas"):
            self._rankear()
            if self.estado == "esperando_cargas" and self._mejor():
                self._lanzar(self._negociar_siguiente())

    def _rankear(self) -> None:
        if self.perfil:
            self.ranking = rankear(self.perfil, list(self.cargas.values()))
            bus.publish("ranking", self.ranking)

    def _mejor(self) -> Optional[Match]:
        return next((m for m in self.ranking if not m.descartada and m.carga.id not in self.intentadas), None)

    def _lanzar(self, coro) -> None:
        if self._flujo and not self._flujo.done():
            self._flujo.cancel()
        self._flujo = asyncio.create_task(coro)

    # ---------- chofer ----------
    async def mensaje_chofer(self, texto: str, audio: Optional[str] = None) -> None:
        item = {"rol": "chofer", "texto": texto, "audio": audio, "ts": time.time()}
        self.chat_chofer.append(item)
        bus.publish("chat_chofer", item)

        if self.estado == "esperando_confirmacion":
            resp = _es_si(texto)
            if resp is True:
                await self._confirmar()
            elif resp is False:
                await self._decir_al_chofer("Ok, la dejo pasar. Busco la siguiente.")
                self._lanzar(self._negociar_siguiente())
            else:
                await self._decir_al_chofer("No te entendí. ¿Confirmo la carga? Dime sí o no.")
            return
        self._lanzar(self._flujo_completo(texto))

    async def _flujo_completo(self, texto: str) -> None:
        try:
            self._set_estado("escuchando", "Entendiendo al chofer")
            self.perfil, fuente = await ext_perfil.extraer(texto)
            self.intentadas, self.propuesta, self.negociacion = set(), None, {}
            bus.publish("perfil", {"perfil": self.perfil, "fuente": fuente, "coords": self._coords()})
            p = self.perfil
            await self._decir_al_chofer(
                f"Anotado: quedas libre en {p.origen} a las {p.hora_disponible} y vuelves a {p.destino}, "
                f"mínimo {clp(p.precio_minimo)}. Reviso el grupo de cargas.")

            self._set_estado("leyendo", "Leyendo el grupo de cargas")
            if self.reproductor.pos < len(self.reproductor.mensajes):
                self.reproductor.acelerar()
                try:
                    await asyncio.wait_for(self.reproductor.terminado.wait(), timeout=25)
                except asyncio.TimeoutError:
                    pass
            if self._pendientes:
                await asyncio.wait(list(self._pendientes), timeout=20)

            self._set_estado("matching", "Comparando cargas con tu viaje")
            self._rankear()
            await asyncio.sleep(2.5)
            await self._negociar_siguiente()
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("Fallo en el flujo")
            self._set_estado("error", "Algo falló; revisa la consola")

    async def _negociar_siguiente(self) -> None:
        mejor = self._mejor()
        if not mejor:
            self._set_estado("esperando_cargas", "Ninguna carga calza todavía")
            await self._decir_al_chofer("Por ahora no hay cargas que calcen con tu vuelta. Sigo atento al grupo.")
            return
        carga = mejor.carga
        self.intentadas.add(carga.id)
        self.negociacion = {"carga_id": carga.id, "contacto": carga.contacto, "match": mejor, "transcript": [], "resultado": None}
        self._set_estado("llamando", f"Llamando a {carga.contacto}")
        bus.publish("negociacion_inicio", self.negociacion)
        await asyncio.sleep(settings.NEGOTIATION_STEP_S)
        self._set_estado("negociando", f"Negociando con {carga.contacto}")

        resultado: Optional[ResultadoNegociacion] = None
        async for paso in neg_mock.negociar(self.perfil, carga):
            if isinstance(paso, ResultadoNegociacion):
                resultado = paso
                break
            self.negociacion["transcript"].append(paso.model_dump())
            bus.publish("transcript", paso)
            await asyncio.sleep(settings.NEGOTIATION_STEP_S)

        self.negociacion["resultado"] = resultado
        bus.publish("negociacion_fin", resultado)
        if resultado and resultado.acuerdo:
            self.propuesta = resultado
            self._set_estado("esperando_confirmacion", "Esperando el sí del chofer")
            vol = f"{carga.pallets} pallets de " if carga.pallets else ""
            await self._decir_al_chofer(
                f"Te conseguí {vol}{carga.tipo_carga} a {carga.destino} por {clp(resultado.precio_final)}, "
                f"carga a las {resultado.hora_carga} en {carga.origen}. ¿Confirmo?")
        else:
            await self._negociar_siguiente()

    async def _confirmar(self) -> None:
        r, p = self.propuesta, self.perfil
        carga = self.cargas.get(r.carga_id)
        km = km_ruta(p.origen, p.destino) or 0
        co2 = round(km * settings.CO2_KG_POR_KM, 1)
        self.contadores["km_evitados"] = round(self.contadores["km_evitados"] + km, 1)
        self.contadores["plata"] += r.precio_final or 0
        self.contadores["co2_kg"] = round(self.contadores["co2_kg"] + co2, 1)
        self.contadores["viajes"] += 1
        db.guardar_viaje(p, carga, r, km, co2)
        self._set_estado("confirmado", "Carga confirmada")
        bus.publish("confirmado", {"resultado": r, "carga": carga, "contadores": self.contadores})
        await self._decir_al_chofer(
            f"Listo, confirmado. Te espera {r.direccion} a las {r.hora_carga}. ¡Buen viaje de vuelta!")


agente = Agente()
