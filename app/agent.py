"""Orquestador: la máquina de estados del despachador.

idle -> escuchando -> leyendo -> matching -> llamando -> negociando -> esperando_confirmacion -> confirmado
                                         └-> esperando_cargas (si nada calza todavía)
"""
import asyncio
import re
import logging
import time
from typing import Optional

from app import db
from app.config import settings
from app.events import bus
from app.geo import buscar_lugares, coords, km_ruta, normalizar
from app.models import Carga, Match, Mensaje, PerfilViaje, ResultadoNegociacion
from extraction import identidad, cargas as ext_cargas
from extraction import perfil as ext_perfil
from matching.engine import rankear
from negotiation import mock as neg_mock
from negotiation.policy import clp
from simulator.player import Reproductor
from sources import web
from verification import croma
from voice import tts
from whatsapp import twilio_wa
from channels import registro, telegram
from negotiation import telegram_neg
from extraction import formatos
from collections import Counter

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
        self.comprobante: Optional[dict] = None
        self.chofer_wa: Optional[str] = getattr(self, "chofer_wa", None)   # se mantiene entre reinicios
        self.chofer_tg: Optional[str] = getattr(self, "chofer_tg", None)
        self.canal_label: Optional[str] = getattr(self, "canal_label", None)
        # Modo real: sin grupo simulado; las cargas llegan de un grupo real de Telegram y se negocia ahí mismo
        self.modo_real: bool = getattr(self, "modo_real", settings.MODO_REAL)
        self.tomadas: set[str] = getattr(self, "tomadas", set())
        self.chofer_nombre: Optional[str] = getattr(self, "chofer_nombre", None)
        self.chofer_patente: Optional[str] = getattr(self, "chofer_patente", None)
        self.ficha: Optional[dict] = getattr(self, "ficha", None)   # registro del chofer actual
        self._cliente_cerrado: Optional[tuple] = getattr(self, "_cliente_cerrado", None)   # (chat, user, ts) del último cierre        # cargas ya cerradas: nadie más las negocia
        self._borrador_chofer: Optional[str] = None                       # datos del chofer mientras completa el formato
        self._borradores_grupo: dict = getattr(self, "_borradores_grupo", {})   # (chat, user) -> (texto, ts)
        self._ultimo_grupo: dict = getattr(self, "_ultimo_grupo", {})           # (chat, user) -> último texto
        self._intentos_grupo: dict = getattr(self, "_intentos_grupo", {})       # (chat, user) -> veces que pedí la empresa
        self.contadores = {"km_evitados": 0.0, "plata": 0, "co2_kg": 0.0, "viajes": 0}
        self.reproductor.reiniciar()
        if publicar:
            bus.publish("snapshot", self.snapshot())

    def snapshot(self) -> dict:
        return {
            "estado": self.estado, "perfil": self.perfil, "mensajes": self.mensajes,
            "cargas": list(self.cargas.values()), "ranking": self.ranking, "negociacion": self.negociacion,
            "propuesta": self.propuesta, "chat_chofer": self.chat_chofer, "contadores": self.contadores,
            "reproductor": self.reproductor.estado(), "coords": self._coords(), "comprobante": self.comprobante,
            "whatsapp": self.canal_label, "modo_real": self.modo_real,
            "modos": {"llm": not settings.MOCK_LLM, "voz": not settings.MOCK_VOICE, "llamadas": not settings.MOCK_CALLS,
                      "whatsapp": twilio_wa.disponible(), "telegram": telegram.disponible(), "croma": croma.disponible(),
                      "web": web.disponible()},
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
        if self.chofer_wa:
            await twilio_wa.enviar(self.chofer_wa, texto, audio if audio and audio.startswith("http") else None)
        if self.chofer_tg:
            if audio:
                await telegram.enviar_voz(self.chofer_tg, tts.ruta(audio))
            await telegram.enviar(self.chofer_tg, texto)

    # ---------- grupo de cargas ----------
    async def recibir_mensaje(self, msg: Mensaje) -> None:
        item = {"mensaje": msg.model_dump(), "tipo": "pendiente", "carga_id": None, "duplicada": False}
        self.mensajes.append(item)
        bus.publish("mensaje", item)
        t = asyncio.create_task(self._clasificar(item, msg))
        self._pendientes.add(t)
        t.add_done_callback(self._pendientes.discard)

    async def mensaje_grupo_telegram(self, d: dict) -> None:
        """Un mensaje real escrito en el grupo de Telegram donde está el bot."""
        clave = (d["chat_id"], d["user_id"])
        texto = d["texto"]
        cc = self._cliente_cerrado
        if cc and (cc[0], cc[1]) == clave and time.time() - cc[2] < 3600 and (
                "?" in texto or re.search(r"chofer|qui[eé]n|patente|nombre|tel[eé]fono|cami[oó]n|llega", texto, re.I)):
            await telegram.enviar(d["chat_id"], f"{d['autor']}, " + self._ficha_chofer() +
                                  " Cualquier cambio, escríbame aquí y se lo paso al chofer.",
                                  responder_a=d.get("message_id"))
            return
        self._ultimo_grupo[clave] = texto            # lo último que escribió, sin juntar con el borrador
        if clave in self._borradores_grupo:
            previo, ts = self._borradores_grupo.pop(clave)
            if time.time() - ts < 900:
                texto = f"{previo}. {texto}"
        msg = Mensaje(id=30_000 + len(self.mensajes), autor=d["autor"], texto=texto, hora=time.strftime("%H:%M"),
                      fuente="grupo", ref=f"tg:{d['chat_id']}:{d['message_id']}:{d['user_id']}")
        await self.recibir_mensaje(msg)

    def _ficha_chofer(self) -> str:
        p = self.perfil
        camion = {"refrigerado": "rampla refrigerada", "seco": "rampla seca", "cama_baja": "cama baja"}[p.tipo_camion] if p else "camión"
        cap = f" de {p.capacidad_pallets} pallets" if p and p.capacidad_pallets else ""
        partes = [f"🚛 Chofer: {self.chofer_nombre or 'chofer de Vuelta Llena'}", f"{camion}{cap}"]
        if self.chofer_patente:
            partes.append(f"patente {self.chofer_patente}")
        if self.ficha:
            partes.append(f"RUT {self.ficha['rut']}, licencia {self.ficha['licencia']} (registrado en Vuelta Llena)")
            if self.ficha.get("telefono"):
                partes.append(f"celular {self.ficha['telefono']}")
        return " · ".join(partes) + "."

    async def _pedir_datos_grupo(self, msg: Mensaje, faltan: list[str]) -> None:
        _, chat_id, msg_id, user_id = msg.ref.split(":", 3)
        self._borradores_grupo[(chat_id, user_id)] = (msg.texto, time.time())
        solo_empresa = all("RUT" in f or "razón social" in f for f in faltan)
        ejemplo = ("Frutícola Demo SpA, RUT 11.111.111-1" if solo_empresa
                   else "Buin a San Antonio, 20 pallets, hoy 17:00, Frutícola Demo SpA, RUT 11.111.111-1")
        await telegram.enviar(chat_id, f"{msg.autor}, para conseguirte camión me falta: " + "; ".join(faltan) +
                              f". Respóndeme con eso (ej: \"{ejemplo}\").", responder_a=int(msg_id))

    def set_modo_real(self, real: bool) -> None:
        self.modo_real = real
        self.reset()

    async def _clasificar(self, item: dict, msg: Mensaje) -> None:
        # El RUT se saca antes de leer el aviso: "11.111.111-1" no debe confundirse con una hora o un precio
        sin_rut = identidad.RE_RUT.sub(" ", msg.texto)
        clasif, fuente = await ext_cargas.extraer(msg.model_copy(update={"texto": sin_rut}) if sin_rut != msg.texto else msg)
        item["tipo"], item["fuente"] = clasif.tipo, fuente
        carga = clasif.carga
        if msg.ref:
            _, g_chat, _, g_user = msg.ref.split(":", 3)
            clave = (g_chat, g_user)
            intentos = self._intentos_grupo.get(clave, 0)
            if carga:
                carga.empresa, carga.rut, carga.precio = identidad.empresa(msg.texto), identidad.validar_rut(msg.texto), None
                cli = registro.cliente(g_user)               # cliente registrado: su empresa y RUT ya los tenemos
                if cli and not carga.rut:
                    carga.empresa, carga.rut = cli["empresa"], cli["rut"]
                if not carga.empresa and (carga.rut or intentos):   # respondió solo el nombre: se toma tal cual
                    carga.empresa = identidad.empresa_libre(self._ultimo_grupo.get(clave, ""))
            faltan = formatos.faltan_carga(carga, msg.texto) if carga else (
                ["desde dónde, hasta dónde, qué carga y cuándo"] if formatos.parece_pedido(msg.texto) else None)
            if faltan and intentos >= 2:    # no insistir más de 2 veces por la empresa: sigue sin verificar
                faltan = [f for f in faltan if "RUT" not in f and "razón social" not in f]
            if faltan and any("RUT" in f or "razón social" in f for f in faltan):
                self._intentos_grupo[clave] = intentos + 1
            elif not faltan:
                self._intentos_grupo.pop(clave, None)
            if faltan:
                await self._pedir_datos_grupo(msg, faltan)
                item["tipo"] = "incompleta"
                db.guardar_mensaje(msg, "incompleta", fuente)
                bus.publish("clasificacion", {**item, "carga": None, "coords": None})
                return
        if carga:
            carga.fuente, carga.url, carga.ref = msg.fuente, msg.url, msg.ref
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
            await self._rankear()
            if self.estado == "esperando_cargas" and self._mejor():
                self._lanzar(self._negociar_siguiente())

    async def _rankear(self) -> None:
        if not self.perfil:
            return
        ranking = rankear(self.perfil, list(self.cargas.values()))
        validas = [m for m in ranking if not m.descartada]
        # Verifica a los dueños de las 5 mejores cargas (Croma / Poder Judicial) y castiga antecedentes de cobro
        top = validas[:5]
        for m, v in zip(top, await asyncio.gather(*(croma.verificar(m.carga.empresa or m.carga.contacto, m.carga.rut) for m in top))):
            m.verificacion = v
            if v["estado"] == "con_antecedentes":
                m.puntaje = max(0, m.puntaje - 15)
                m.explicacion.append("ojo: " + v["detalle"])
            elif v["estado"] == "verificado":
                m.explicacion.append("dueño " + v["detalle"])
        validas.sort(key=lambda m: (-m.puntaje, m.desvio_km))
        self.ranking = validas + [m for m in ranking if m.descartada]
        bus.publish("ranking", self.ranking)

    def _mejor(self) -> Optional[Match]:
        return next((m for m in self.ranking if not m.descartada and m.carga.id not in self.intentadas
                     and (m.carga.ref or m.carga.id) not in self.tomadas
                     and (not self.modo_real or telegram_neg.es_de_telegram(m.carga))), None)

    def _lanzar(self, coro) -> None:
        if self._flujo and not self._flujo.done():
            self._flujo.cancel()
        self._flujo = asyncio.create_task(coro)

    # ---------- chofer ----------
    def _cambiar_chofer(self) -> None:
        """Otro chofer toma el agente: se olvida el viaje del anterior, pero no las cargas del grupo."""
        if getattr(self, "_flujo", None) and not self._flujo.done():
            self._flujo.cancel()
        self.estado, self.perfil, self.ranking, self.intentadas = "idle", None, [], set()
        self.negociacion, self.propuesta, self.comprobante = {}, None, None
        self.chat_chofer, self.ficha, self._borrador_chofer = [], None, None
        self.chofer_nombre = self.chofer_patente = None

    async def mensaje_chofer(self, texto: str, audio: Optional[str] = None, canal: str = "dashboard",
                             numero: Optional[str] = None, nombre: Optional[str] = None) -> None:
        if canal == "whatsapp" and numero and numero != self.chofer_wa:
            self.chofer_wa, self.chofer_tg = numero, None
            self.canal_label = "WhatsApp conectado: " + twilio_wa.enmascarar(numero)
            bus.publish("whatsapp", {"numero": self.canal_label})
        # Solo bloquea mientras negocia o espera un "sí": si el otro chofer solo espera cargas, se le cede el agente
        ocupado = self.estado not in ("idle", "confirmado", "sin_match", "esperando_cargas", "error")
        if canal == "telegram" and numero and self.chofer_tg and numero != self.chofer_tg and ocupado:
            await telegram.hablar(numero, "Estoy cerrando un viaje con otro chofer. Escríbeme de nuevo en un minuto y te ayudo.")
            return
        if canal == "telegram" and numero and numero != self.chofer_tg:
            if self.chofer_tg:
                self._cambiar_chofer()
            self.chofer_tg, self.chofer_wa = numero, None
            self.canal_label = f"Telegram conectado: {nombre or 'chofer'}"
        if nombre:
            self.chofer_nombre = nombre
            bus.publish("whatsapp", {"numero": self.canal_label})
        item = {"rol": "chofer", "texto": texto, "audio": audio, "ts": time.time(), "canal": canal}
        self.chat_chofer.append(item)
        bus.publish("chat_chofer", item)

        # ---- registro del camionero (una sola vez; por Telegram lo atiende channels/telegram.py antes) ----
        if canal == "telegram" and numero:
            async def decir(t):
                await self._decir_al_chofer(t)

            async def enviar(t):
                await telegram.enviar(numero, t)
            if texto.strip().lower().startswith("/registro"):
                await decir(registro.iniciar(numero, rol="chofer"))
                return
            if registro.en_curso(numero):
                pendiente = await registro.turno(numero, texto, decir, enviar)
                if not pendiente:
                    return
                texto = pendiente
            elif not registro.registrado(numero):
                await decir(registro.iniciar(numero, pendiente=texto if buscar_lugares(texto) else None, rol="chofer"))
                return
            self.ficha = registro.registrado(numero)
            if not self.ficha.get("licencia_ok"):
                await decir("Tu licencia registrada no habilita para tu camión, así que no puedo "
                            "ofrecerte a clientes. Escribe /registro para corregir tus datos.")
                return
            self.chofer_nombre, self.chofer_patente = self.ficha["nombre"], self.ficha["patente"]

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
        if self.estado == "confirmado" and self.comprobante and "nuevo viaje" not in texto.lower():
            c = self.comprobante
            await self._decir_al_chofer(
                f"Ya tienes un viaje cerrado ({c['folio']}: {c['carga']}, {c['ruta']}, retiro {c['retiro']}). "
                "No sigo buscando para no comprometerte dos veces. Si quieres otro, escribe \"nuevo viaje\" con los datos.")
            return
        if self.estado in ("llamando", "negociando", "confirmando_cliente"):
            await self._decir_al_chofer("Estoy negociando una carga para ti; te aviso en un momento.")
            return
        completo = f"{self._borrador_chofer}. {texto}" if self._borrador_chofer else texto
        if canal == "telegram" and self.ficha:
            completo = registro.completar(completo, self.ficha)
        faltan = formatos.faltan_chofer(completo)
        if faltan:
            if not buscar_lugares(completo) and not self._borrador_chofer:
                await self._decir_al_chofer("Hola, soy Vuelta Llena, tu despachador. " + formatos.FORMATO_CHOFER)
            else:
                self._borrador_chofer = completo
                await self._decir_al_chofer("Para que la carga calce bien me falta: " + "; ".join(faltan) +
                                            ". Respóndeme solo con eso.")
            return
        self._borrador_chofer = None
        self.chofer_patente = formatos.patente(completo) or self.chofer_patente
        self._lanzar(self._flujo_completo(completo))

    async def _flujo_completo(self, texto: str) -> None:
        try:
            self._set_estado("escuchando", "Entendiendo al chofer")
            self.perfil, fuente = await ext_perfil.extraer(texto)
            if self.ficha and self.chofer_tg == self.ficha.get("chat_id"):   # el registro manda sobre lo dicho
                self.perfil.tipo_camion = self.ficha["tipo_camion"]
                self.perfil.capacidad_pallets = self.ficha.get("capacidad_pallets") or self.perfil.capacidad_pallets
                self.perfil.capacidad_ton = self.ficha.get("capacidad_ton") or self.perfil.capacidad_ton
                self.perfil.rendimiento_km_l = self.ficha.get("rendimiento")
            self.intentadas, self.propuesta, self.negociacion, self.comprobante = set(), None, {}, None
            bus.publish("perfil", {"perfil": self.perfil, "fuente": fuente, "coords": self._coords()})
            p = self.perfil
            await self._decir_al_chofer(
                f"Anotado: quedas libre en {p.origen} a las {p.hora_disponible} y vuelves a {p.destino}. "
                + (f"Mínimo {clp(p.precio_minimo)}. " if p.precio_minimo else "Cotizo según tus km, petróleo y peajes. ")
                + "Reviso el grupo de cargas.")

            self._set_estado("leyendo", "Leyendo el grupo de cargas")
            if not self.modo_real and self.reproductor.pos < len(self.reproductor.mensajes):
                self.reproductor.acelerar()
                try:
                    await asyncio.wait_for(self.reproductor.terminado.wait(), timeout=25)
                except asyncio.TimeoutError:
                    pass
            if self._pendientes:
                await asyncio.wait(list(self._pendientes), timeout=20)

            # Fuente 2: avisos públicos en la web (Firecrawl), por el mismo extractor
            self._set_estado("buscando_web", "Buscando avisos de carga en la web")
            try:   # tope de tiempo: el chofer no puede esperar a que internet responda
                avisos = await asyncio.wait_for(web.buscar(self.perfil, desde_id=20_000 + len(self.mensajes)),
                                                timeout=settings.WEB_TIMEOUT_S)
            except asyncio.TimeoutError:
                log.info("Búsqueda web cortada a los %ss", settings.WEB_TIMEOUT_S)
                avisos = []
            except Exception:
                log.exception("Búsqueda web falló")
                avisos = []
            for aviso in avisos:
                await self.recibir_mensaje(aviso)
                await asyncio.sleep(0.25)
            if self._pendientes:
                await asyncio.wait(list(self._pendientes), timeout=30)
            n_web = sum(1 for c in self.cargas.values() if c.fuente == "web")
            bus.publish("web", {**web.ultimo, "cargas": n_web})

            self._set_estado("matching", "Comparando cargas con tu viaje")
            await self._rankear()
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
            motivos = Counter(m.motivo for m in self.ranking if m.descartada and m.motivo)
            detalle = ""
            if motivos:
                detalle = (f" Revisé {len(self.ranking)} cargas; las descarté por: " +
                           ", ".join(f"{n} {mot}" for mot, n in motivos.most_common(3)) + ".")
            await self._decir_al_chofer("Por ahora no hay cargas que calcen con tu vuelta." + detalle +
                                        " Sigo atento y te aviso apenas aparezca una.")
            return
        carga = mejor.carga
        self.intentadas.add(carga.id)
        self.negociacion = {"carga_id": carga.id, "contacto": carga.contacto, "match": mejor, "transcript": [], "resultado": None}
        real = telegram_neg.es_de_telegram(carga)
        self.negociacion["canal"] = "telegram" if real else "simulada"
        self._set_estado("llamando", f"Escribiendo a {carga.contacto} en el grupo" if real else f"Llamando a {carga.contacto}")
        bus.publish("negociacion_inicio", self.negociacion)
        if not real:
            await asyncio.sleep(settings.NEGOTIATION_STEP_S)
        self._set_estado("negociando", f"Negociando con {carga.contacto}" + (" por Telegram" if real else ""))

        resultado: Optional[ResultadoNegociacion] = None
        pasos = telegram_neg.negociar(self.perfil, carga) if real else neg_mock.negociar(self.perfil, carga)
        async for paso in pasos:
            if isinstance(paso, ResultadoNegociacion):
                resultado = paso
                break
            self.negociacion["transcript"].append(paso.model_dump())
            bus.publish("transcript", paso)
            if not real:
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
        self.tomadas.add(carga.ref or carga.id)   # ese aviso ya se cerró; si el cliente publica otro igual, es otra carga
        # Paso 7: el agente le confirma al dueño de la carga y deja la tarifa pactada por escrito
        self._set_estado("confirmando_cliente", f"Confirmando con {carga.contacto}")
        real = telegram_neg.es_de_telegram(carga)
        confirmacion = (f"Le confirmo: el camión llega a las {r.hora_carga} a {r.direccion}. Tarifa pactada "
                        f"{clp(r.precio_final)}, pago a 30 días desde la factura.")
        if real:
            chat_id, msg_id, user_id = telegram_neg._ref(carga)
            self._cliente_cerrado = (chat_id, user_id, time.time())
            await telegram.enviar(chat_id, f"{carga.contacto}: {confirmacion}\n{self._ficha_chofer()}\n"
                                           "El comprobante va enseguida.", responder_a=msg_id)
        lineas = [("agente", confirmacion)] if real else [
            ("agente", confirmacion + " Le mando el comprobante por WhatsApp."),
            ("contraparte", "Perfecto, lo esperamos. Gracias."),
        ]
        for rol, texto in lineas:
            linea = {"rol": rol, "texto": texto}
            self.negociacion.setdefault("transcript", []).append(linea)
            bus.publish("transcript", linea)
            await asyncio.sleep(settings.NEGOTIATION_STEP_S / 2)
        self.comprobante = {
            "folio": f"VL-{int(time.time()) % 100000:05d}", "emitido": time.strftime("%d-%m-%Y %H:%M"),
            "chofer_camion": {"refrigerado": "Rampla refrigerada", "seco": "Rampla seca", "cama_baja": "Cama baja"}[p.tipo_camion],
            "dueno_carga": carga.contacto, "carga": f"{carga.pallets or ''} {'pallets de ' if carga.pallets else ''}{carga.tipo_carga}".strip(),
            "ruta": f"{carga.origen} → {carga.destino}", "retiro": f"{r.hora_carga}, {r.direccion}",
            "tarifa_pactada": r.precio_final, "plazo_pago": "30 días desde la recepción de la factura",
            "espera_incluida": "60 min; después se registra como tiempo de espera",
        }
        bus.publish("comprobante", self.comprobante)
        if real:
            c = self.comprobante
            await telegram.enviar(chat_id, f"Comprobante {c['folio']} · {c['carga']} · {c['ruta']} · retiro {c['retiro']} · "
                                           f"tarifa pactada {clp(c['tarifa_pactada'])} · pago {c['plazo_pago']} · "
                                           f"espera incluida {c['espera_incluida']}.")
        self._set_estado("confirmado", "Carga confirmada")
        bus.publish("confirmado", {"resultado": r, "carga": carga, "contadores": self.contadores})
        c = self.comprobante
        cliente = carga.contacto + (f", de {carga.empresa}" if carga.empresa else "") + (f" (RUT {carga.rut})" if carga.rut else "")
        link_cliente = telegram.contacto(user_id) if real else ""
        cli = registro.cliente(user_id) if real else None
        tel_cliente = (cli or {}).get("telefono")
        tel_chofer = (self.ficha or {}).get("telefono")
        db.guardar_viaje(p, carga, r, km, co2, chofer=self.chofer_tg or self.chofer_wa, detalle={
            "folio": c["folio"], "emitido": c["emitido"], "ruta": c["ruta"], "retiro": c["retiro"], "carga_txt": c["carga"],
            "cliente": carga.contacto, "empresa": carga.empresa, "tel_cliente": tel_cliente,
            "link_cliente": link_cliente or None})
        link_chofer = telegram.contacto(self.chofer_tg) if self.chofer_tg else ""
        mail_chofer, mail_cliente = await self._correo_confirmacion(c, carga, cli, tel_cliente, tel_chofer)
        if real:
            nombre_chofer = self.chofer_nombre or "el chofer"
            aviso = [f"🤝 Trato cerrado. Ponte en contacto con {nombre_chofer} para coordinar el retiro y recibir su factura."]
            if tel_chofer:
                aviso.append(f"📞 Su celular: {tel_chofer}. Te llamará cuando llegue y esté estacionado.")
            if link_chofer:
                aviso.append(f"💬 Telegram: {link_chofer}")
            if mail_cliente:
                aviso.append("📧 Te mandé la confirmación a tu correo. Si tienes dudas, revísala: ahí está toda la información del viaje.")
            aviso.append("Cualquier otra duda, responde aquí.")
            await telegram.enviar(chat_id, "\n".join(aviso))
        await self._decir_al_chofer(
            f"Listo, confirmado con {cliente}. Te espera en {r.direccion} a las {r.hora_carga}. "
            f"Comprobante {c['folio']}: {c['carga']}, {c['ruta']}, tarifa pactada {clp(r.precio_final)}, "
            f"pago a 30 días desde la factura. Ponte en contacto con el cliente para generar la factura y coordinar "
            f"los detalles del retiro" + (f": {link_cliente}" if link_cliente else ", escríbele en el grupo de cargas")
            + ". " + (f"Cuando llegues a {r.direccion} y estés estacionado, llama a {carga.contacto} al {tel_cliente} "
                      "para que te reciban. " if tel_cliente else
                      f"Cuando llegues a {r.direccion} y estés estacionado, avísale a {carga.contacto} para que te reciban. ")
            + ("Te mandé la confirmación a tu correo: si tienes dudas, revísala, ahí está toda la información del viaje. "
               if mail_chofer else "")
            + "¡Buen viaje de vuelta!")

    async def _correo_confirmacion(self, c, carga, cli, tel_cliente, tel_chofer) -> tuple[bool, bool]:
        """Registro por escrito del trato: un correo al chofer y otro al cliente (si dieron correo al registrarse)."""
        from channels import correo
        asunto = f"Vuelta Llena · Viaje confirmado {c['folio']} · {c['ruta']}"
        datos_cliente = [("Cliente", carga.contacto + (f", {carga.empresa}" if carga.empresa else ""))]
        if carga.rut:
            datos_cliente.append(("RUT cliente", carga.rut))
        if tel_cliente:
            datos_cliente.append(("Celular cliente", tel_cliente))
        datos_chofer = [("Chofer", self.chofer_nombre or "chofer de Vuelta Llena")]
        if self.chofer_patente:
            datos_chofer.append(("Patente", self.chofer_patente))
        if tel_chofer:
            datos_chofer.append(("Celular chofer", tel_chofer))
        ok_chofer = await correo.enviar((self.ficha or {}).get("correo"), asunto, correo.comprobante_html(
            c, self.chofer_nombre or "", datos_cliente,
            "Ponte en contacto con el cliente para generar la factura. Cuando llegues y estés estacionado, llámalo"
            + (f" al {tel_cliente}." if tel_cliente else ".")))
        ok_cliente = await correo.enviar((cli or {}).get("correo"), asunto, correo.comprobante_html(
            c, carga.contacto, datos_chofer,
            "El chofer te llamará cuando llegue y esté estacionado. Coordina con él la factura del flete."))
        return ok_chofer, ok_cliente


agente = Agente()
