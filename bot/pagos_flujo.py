"""Flujo del pago en garantía dentro del motor: pedir el pago, retener, liberar, cancelar, disputar y deuda.

Todo es simulado (no hay pasarela real). Los mensajes dejan claro cuándo la plata queda retenida y cuándo se libera.
"""
import re
import time
from datetime import datetime, timezone

from app.config import settings
from app.geo import normalizar
from bot import nlu
from bot.modelos import Pedido, Usuario
from bot.pagos import PLAN_TXT, multa, nivel_proveedor, plan
from bot.store import store
from negotiation.policy import clp

ESTADOS_EN_CURSO = ("asignado", "retirado", "en_transito", "entregado", "incidencia")
RE_PAGAR = re.compile(r"(ya )?(pagar|pague|pagado|pagalo|pagare|pago listo)( ahora| la garantia| garantia| deuda| la deuda"
                      r"| mi deuda| el viaje| todo)?")
RE_DEUDA = re.compile(r"\b(cuanto debo|mi deuda|que debo|tengo deuda|estoy bloqueado)\b")
RE_PLATA = re.compile(r"\b(billetera|mi saldo|cuanto me (deben|pagan|han pagado)|cuando me pagan|mi plata|"
                      r"cuanto he ganado|mis pagos)\b")
RE_CANCELAR = re.compile(r"\b(cancelar|cancelo|cancela|no voy a poder|no puedo llevar|anular)\b")


class DeudaPendiente(Exception):
    def __init__(self, monto: int):
        super().__init__(f"Tienes una deuda de {clp(monto)}")
        self.monto = monto


def _ahora_iso() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat()


def resumen_billetera(u: Usuario) -> dict:
    pedidos = store.lista_pedidos()
    if u.rol == "chofer":
        mios = [p for p in pedidos if p.chofer_tel == u.telefono and p.pago and p.estado in ESTADOS_EN_CURSO]
        garantizado = sum(p.pago.total - p.pago.comision for p in mios
                          if p.pago.estado in ("en_garantia", "preautorizado", "en_disputa"))
        esperando = sum(p.pago.total - p.pago.comision for p in mios if p.pago.estado == "pendiente")
        return {"rol": "chofer", "billetera": u.billetera, "por_cobrar": garantizado, "esperando_pago": esperando,
                "multa_pendiente": u.multa_pendiente}
    mios = [p for p in pedidos if p.proveedor_tel == u.telefono and p.pago]
    nivel = nivel_proveedor(u)
    return {"rol": "proveedor", "deuda": u.deuda, "bloqueado": u.deuda > 0, "nivel": nivel, "plan": PLAN_TXT[nivel],
            "en_garantia": sum(p.pago.retenido for p in mios), "tarjeta": u.tarjeta}


class PagosMixin:
    # ---------- reservar: pedir y retener ----------
    async def _iniciar_pago(self, p: Pedido) -> None:
        prov, ch = store.usuarios[p.proveedor_tel], store.usuarios[p.chofer_tel]
        pago = plan(prov, p.precio_final)
        if pago.nivel == "credito" and prov.tarjeta_falla:
            pago = plan(prov, p.precio_final, "prepago")
            pago.nota = "La tarjeta fue rechazada: se pide el pago por adelantado."
        p.pago = pago
        if pago.nivel == "credito":
            pago.estado, pago.pagado_en = "preautorizado", time.time()
            await self._decir(prov, f"💳 Preautoricé tu tarjeta por {clp(pago.total)}. Se cobra recién cuando recibas "
                                    f"la carga. ({PLAN_TXT['credito']})")
            await self._decir(ch, f"🔒 Pago garantizado: la tarjeta de {prov.nombre} quedó preautorizada por "
                                  f"{clp(pago.total)}. Puedes salir a retirar.")
            return
        extra = f" {pago.nota}" if pago.nota else ""
        await self._decir(prov, f"💳 Para confirmar el viaje {p.id} paga {clp(pago.adelanto)} en garantía "
                                f"({PLAN_TXT[pago.nivel]}).{extra}\nResponde *pagar* o págalo en la plataforma. La plata "
                                "queda retenida y solo se libera al camionero cuando recibas la carga.")
        await self._decir(ch, f"⏳ {prov.nombre} tiene que pagar {clp(pago.adelanto)} en garantía. Te aviso apenas "
                              "esté pagado; no salgas a retirar antes.")
        if prov.simulado:
            if self._demora() == 0:
                await self.pagar_garantia(p.id)
            else:
                self._lanzar(self._pagar_simulado(p.id))

    async def _pagar_simulado(self, pid: str) -> None:
        import asyncio
        await asyncio.sleep(self._demora())
        p = store.pedidos.get(pid)
        if p and p.pago and p.pago.estado == "pendiente":
            await self.pagar_garantia(pid)

    async def pagar_garantia(self, pid: str) -> Pedido:
        p = store.pedidos.get(pid)
        if not p or not p.pago:
            raise ValueError("Ese pedido no tiene un pago pendiente")
        pago = p.pago
        if pago.estado != "pendiente":
            raise ValueError("Ese pago ya estaba hecho" if pago.estado != "reembolsado" else "El pago fue reembolsado")
        prov, ch = store.usuarios[p.proveedor_tel], store.usuarios.get(p.chofer_tel or "")
        pago.retenido, pago.estado, pago.pagado_en = pago.adelanto, "en_garantia", time.time()
        p.pago_en, p.actualizado = pago.pagado_en, pago.pagado_en
        resto = f" El resto ({clp(pago.saldo)}) se cobra al entregar." if pago.saldo else ""
        await self._decir(prov, f"✅ Pago recibido: {clp(pago.retenido)} en garantía para {p.id}.{resto}")
        if ch:
            await self._decir(ch, f"✅ {prov.nombre} pagó {clp(pago.retenido)} en garantía por {p.id}. El pago está "
                                  "asegurado: ya puedes salir a retirar.")
        store.persistir()
        self.publicar_estado()
        return p

    # ---------- entregar: liberar ----------
    async def _liberar(self, p: Pedido, motivo: str = "acuse") -> None:
        pago = p.pago
        if not pago or pago.estado not in ("en_garantia", "preautorizado"):
            return
        prov, ch = store.usuarios[p.proveedor_tel], store.usuarios[p.chofer_tel]
        if pago.saldo > 0:
            if prov.tarjeta_falla:
                pago.cobro_saldo = "fallido"
                prov.deuda += pago.saldo
            else:
                pago.cobro_saldo = "cobrado"
        else:
            pago.cobro_saldo = "na"
        neto = pago.total - pago.comision
        descuento = min(ch.multa_pendiente, neto)
        ch.multa_pendiente -= descuento
        neto -= descuento
        ch.billetera += neto
        pago.pago_chofer, pago.estado, pago.liberado_en, pago.retenido = neto, "liberado", time.time(), 0
        ch.viajes += 1
        prov.viajes += 1
        quien = {"acuse": "confirmaste la entrega", "auto": "pasaron 24 horas sin reclamo", "disputa": "se resolvió el reclamo"}[motivo]
        multa_txt = f" y {clp(descuento)} de multa" if descuento else ""
        await self._decir(ch, f"💰 Te pagamos {clp(neto)} por {p.id} ({clp(pago.total)} menos {clp(pago.comision)} de "
                              f"comisión{multa_txt}). Ya está en tu billetera.")
        if pago.cobro_saldo == "fallido":
            await self._decir(prov, f"⚠️ No pude cobrar {clp(pago.saldo)} a tu tarjeta por {p.id}. Tu cuenta queda "
                                    f"bloqueada para publicar cargas hasta que pagues la deuda. Responde *pagar deuda*.")
        else:
            cobro = f" Cobré {clp(pago.saldo)} a tu tarjeta." if pago.saldo else ""
            await self._decir(prov, f"✅ Viaje {p.id} cerrado ({quien}).{cobro} Liberé el pago al camionero.")
        store.persistir()

    async def liberar_vencidos(self) -> int:
        """Entregas sin acuse ni reclamo después de PAGO_AUTOLIBERA_H horas: el pago se libera solo."""
        limite, ahora, n = settings.PAGO_AUTOLIBERA_H * 3600, time.time(), 0
        for p in store.lista_pedidos():
            if (p.estado == "entregado" and p.pago and p.pago.estado in ("en_garantia", "preautorizado")
                    and p.entrega_en and ahora - p.entrega_en > limite):
                p.estado, p.acuse_en, p.actualizado = "acuse_recibido", _ahora_iso(), ahora
                await self._liberar(p, "auto")
                n += 1
        if n:
            store.persistir()
            self.publicar_estado()
        return n

    async def cerrar_viaje_demo(self, pid: str) -> Pedido:
        """Atajo de la demo: pasa por retiro, entrega y acuse para ver cómo se libera el pago."""
        p = store.pedidos.get(pid)
        if not p or p.estado not in ("asignado", "retirado", "en_transito", "entregado"):
            raise ValueError("Ese pedido no está en curso")
        if p.pago and p.pago.estado == "pendiente":
            await self.pagar_garantia(pid)
        ahora = time.time()
        p.recepcion_en = p.recepcion_en or ahora
        p.entrega_en = p.entrega_en or ahora
        p.estado, p.actualizado = "entregado", ahora
        return await self.registrar_acuse(pid)

    # ---------- reclamos ----------
    async def congelar_pago(self, p: Pedido, razon: str) -> None:
        if p.pago and p.pago.estado in ("en_garantia", "preautorizado"):
            p.pago.estado = "en_disputa"
            ch = store.usuarios.get(p.chofer_tel or "")
            if ch:
                await self._decir(ch, f"🧊 El pago de {p.id} queda congelado mientras se revisa el reclamo ({razon}).")

    async def resolver_disputa(self, pid: str, a_favor: str) -> Pedido:
        p = store.pedidos.get(pid)
        if not p or not p.pago or p.pago.estado != "en_disputa":
            raise ValueError("Ese pedido no tiene una disputa de pago abierta")
        pago = p.pago
        prov, ch = store.usuarios[p.proveedor_tel], store.usuarios[p.chofer_tel]
        if a_favor == "chofer":
            pago.estado = "preautorizado" if pago.nivel == "credito" else "en_garantia"
            await self._liberar(p, "disputa")
        else:
            pago.estado, devuelto, pago.retenido = "reembolsado", pago.retenido, 0
            await self._decir(prov, f"✅ Se resolvió a tu favor: te devolvimos {clp(devuelto)} por {p.id}.")
            await self._decir(ch, f"El reclamo de {p.id} se resolvió a favor del proveedor: el pago no se libera.")
        p.actualizado = time.time()
        store.persistir()
        self.publicar_estado()
        return p

    # ---------- cancelar ----------
    async def cancelar(self, pid: str, quien: str) -> Pedido:
        p = store.pedidos.get(pid)
        if not p or p.estado != "asignado":
            raise ValueError("Solo se puede cancelar un viaje reservado, antes de retirar la carga")
        prov, ch, pago = store.usuarios[p.proveedor_tel], store.usuarios[p.chofer_tel], p.pago
        total = p.precio_final or 0
        if quien == "chofer":
            reembolso = pago.retenido if pago else 0
            m = multa(total)
            ch.multa_pendiente += m
            ch.calificacion = round(max(1.0, ch.calificacion - 0.3), 1)
            for o in p.ofertas:
                if o.chofer_tel == ch.telefono:
                    o.estado = "rechazada"
            p.estado, p.chofer_tel, p.precio_final, p.pago, p.ofertas = "buscando", None, None, None, []
            p.avisados = [ch.telefono]
            p.actualizado = time.time()
            cola = f"Te devolví {clp(reembolso)} completos y " if reembolso else ""
            await self._decir(prov, f"❌ {ch.nombre} canceló {p.id}. {cola}ya busco otro camionero.")
            await self._decir(ch, f"Cancelaste {p.id}. Quedó una multa de {clp(m)} que se descuenta de tus próximos "
                                  "pagos, y tu calificación bajó.")
            store.persistir()
            await self.buscar_mas(p, avisar_si_nada=True)
        elif quien == "proveedor":
            retenido = pago.retenido if pago else 0
            comp = min(multa(total), retenido)
            if pago:
                ch.billetera += comp
                pago.pago_chofer, pago.retenido = comp, 0
                pago.estado = "parcial_reembolso" if comp else "reembolsado"
            p.estado, p.actualizado = "cancelado", time.time()
            dev = retenido - comp
            if retenido:
                await self._decir(prov, f"Cancelaste {p.id}. Te devolvimos {clp(dev)}; {clp(comp)} se le pagan al "
                                        "camionero por avisarle tarde.")
                await self._decir(ch, f"❌ {prov.nombre} canceló {p.id}. Recibiste {clp(comp)} de compensación.")
            else:
                await self._decir(prov, f"Cancelaste {p.id}. No se cobró nada.")
                await self._decir(ch, f"❌ {prov.nombre} canceló {p.id}. Sigo buscando cargas para ti.")
            store.persistir()
        else:
            raise ValueError("Cancela el chofer o el proveedor")
        self.publicar_estado()
        return p

    # ---------- deuda ----------
    async def pagar_deuda(self, tel: str) -> int:
        u = store.usuarios.get(tel)
        if not u or u.deuda <= 0:
            raise ValueError("No tienes deuda pendiente")
        monto, u.deuda, u.tarjeta_falla = u.deuda, 0, False
        await self._decir(u, f"✅ Pagaste tu deuda de {clp(monto)}. Tu cuenta quedó habilitada: ya puedes publicar cargas.")
        store.persistir()
        self.publicar_estado()
        return monto

    def verificar_deuda(self, u: Usuario) -> None:
        if u.deuda > 0:
            raise DeudaPendiente(u.deuda)

    # ---------- por WhatsApp ----------
    async def _pagos_whatsapp(self, u: Usuario, texto: str) -> bool:
        """Frases de plata ('pagar', '¿cuánto me deben?', 'cancelar'). True si las atendió."""
        t = re.sub(r"[¿?¡!.,]", " ", normalizar(texto))
        t = re.sub(r"\s+", " ", t).strip()
        pend = u.pendiente or {}
        if pend.get("tipo") == "confirmar_cancelacion":
            u.pendiente = None
            resp = nlu.afirmacion(texto)
            if resp is True:
                try:
                    await self.cancelar(pend["pedido"], u.rol)
                except ValueError as e:
                    await self._decir(u, f"No pude cancelar: {e}.")
            else:
                await self._decir(u, "Perfecto, no cancelo nada.")
            return True
        if u.rol == "proveedor":
            if RE_PAGAR.fullmatch(t):
                if u.deuda > 0:
                    await self.pagar_deuda(u.telefono)
                    return True
                pendientes = [x for x in store.pedidos_de(u.telefono) if x.pago and x.pago.estado == "pendiente"]
                if not pendientes:
                    await self._decir(u, "No tienes pagos pendientes.")
                    return True
                for x in pendientes:
                    await self.pagar_garantia(x.id)
                return True
            if RE_DEUDA.search(t):
                await self._decir(u, f"Tu deuda es de {clp(u.deuda)}." + (" Responde *pagar deuda* para habilitar tu cuenta." if u.deuda else
                                                                       " Estás al día: puedes publicar cargas."))
                return True
        if RE_PLATA.search(t):
            await self._decir(u, self.texto_billetera(u))
            return True
        if RE_CANCELAR.search(t) and not re.search(r"\d", t):
            campo = "chofer_tel" if u.rol == "chofer" else "proveedor_tel"
            reservados = [x for x in store.lista_pedidos() if x.estado == "asignado" and getattr(x, campo) == u.telefono]
            if not reservados:
                return False
            x = reservados[-1]
            u.pendiente = {"tipo": "confirmar_cancelacion", "pedido": x.id}
            aviso = (f"Tendrías una multa de {clp(multa(x.precio_final or 0))} y bajaría tu calificación." if u.rol == "chofer"
                     else "Si ya pagaste, se descuenta una compensación al camionero por avisarle tarde.")
            await self._decir(u, f"¿Seguro que quieres cancelar {x.id} ({x.descripcion}, {x.origen} → {x.destino})? {aviso} "
                                 "Responde sí o no.")
            return True
        return False

    def texto_billetera(self, u: Usuario) -> str:
        r = resumen_billetera(u)
        if r["rol"] == "chofer":
            lineas = [f"💰 Ya cobraste: {clp(r['billetera'])}.", f"🔒 Asegurado en garantía (se libera al entregar): {clp(r['por_cobrar'])}."]
            if r["esperando_pago"]:
                lineas.append(f"⏳ Esperando que el proveedor pague: {clp(r['esperando_pago'])}.")
            if r["multa_pendiente"]:
                lineas.append(f"⚠️ Multa pendiente: {clp(r['multa_pendiente'])} (se descuenta de tu próximo pago).")
            return "\n".join(lineas)
        estado = "⛔ Cuenta bloqueada para publicar cargas." if r["bloqueado"] else "✅ Cuenta al día."
        return (f"{estado}\nDeuda: {clp(r['deuda'])}. En garantía: {clp(r['en_garantia'])}.\n"
                f"Tu plan de pago: {r['plan']}.")
