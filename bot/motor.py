"""Motor de conversación del bot de WhatsApp.

Camionero: registra su camión hablando -> dice dónde está y adónde va -> recibe cargas que caben en su camión
y en su ruta -> elige con una palabra -> pregunta "¿cuántos pedidos tengo?" y el bot le dice cuánto espacio le
queda y si sigue buscando para llenarlo.

Proveedor: describe su carga -> el bot le dice cuántos camioneros pueden llevarla y les avisa al tiro -> le
llegan las ofertas -> elige con un número o pide "busca más".

En la demo, los personajes simulados (choferes y proveedores ficticios) responden solos en pocos segundos.
"""
import asyncio
import logging
import random
import re
import time
from collections import defaultdict
from typing import Optional

from app.config import settings
from app.events import bus
from app.geo import km_ruta, normalizar
from bot import canal, nlu
from bot.confianza import emoji, ficha_chofer, ficha_proveedor, formatear_rut, validar_rut
from bot.consolidacion import (asignados, choferes_para_pedido, evaluar, ocupacion, pedidos_para_chofer,
                               que_cabe_junto)
from bot.modelos import Camion, Evidencia, Interpretacion, Oferta, Pedido, Usuario
from bot.evidencia import guardar as guardar_evidencia
from bot.pagos_flujo import DeudaPendiente, PagosMixin
from bot.store import store
from bot.tarifas import cotizar, resumen
from extraction.mock_parser import _precio
from negotiation.policy import clp

log = logging.getLogger("bot")

BIENVENIDA = ("¡Hola! Soy Vuelta Llena 🚛. Tu número ya quedó verificado por WhatsApp: no necesitas clave ni "
              "instalar nada.\n¿Eres *camionero* o necesitas *mover una carga*? Me puedes responder con un audio.")
INTRO_CHOFER = ("¡Bienvenido, {nombre}! Cuéntame de tu camión: las medidas (largo, ancho y alto), cuánto peso "
                "puedes llevar y si es seco o refrigerado. Mándame un audio, es más fácil que escribir.")
INTRO_PROVEEDOR = ("¡Bienvenido, {nombre}! Cuéntame qué necesitas mover: qué es, cuánto pesa, desde dónde, hacia "
                   "dónde y cuánto pagas.\nEjemplo: \"5 toneladas de fertilizante de Rancagua a San Antonio hoy, "
                   "pago 400 lucas\".")
TIPO_TXT = {"seco": "seco", "refrigerado": "refrigerado", "cama_baja": "cama baja"}
KG_POR_M3_ESTIMADO = 400


def kg(n: float) -> str:
    return f"{int(n):,}".replace(",", ".") + " kg"


def m3(n: Optional[float]) -> str:
    return (f"{n:.1f}".rstrip("0").rstrip(".").replace(".", ",") if n is not None else "?") + " m³"


def num(x: float) -> str:
    return f"{x:g}".replace(".", ",")


def distancia(km: float) -> str:
    return "en tu misma ciudad" if km < 3 else f"a {km:.0f} km"


def precio_txt(p: Pedido) -> str:
    return clp(p.precio) if p.precio else "precio a convenir"


def kpis() -> dict:
    """Indicadores de la demo: cada carga asignada son km que el camión habría hecho vacío."""
    pedidos = store.lista_pedidos()
    activas = [p for p in pedidos if p.estado in ("asignado", "retirado", "en_transito", "incidencia")]
    completadas = [p for p in pedidos if p.estado in ("entregado", "acuse_recibido")]
    # Solo cargas publicadas en vivo: las de ejemplo existen desde que arrancó el servidor.
    tiempos = [p.primera_oferta_s for p in store.lista_pedidos() if p.primera_oferta_s is not None
               and not getattr(store.usuarios.get(p.proveedor_tel), "simulado", True)]
    return {"asignadas": len(activas) + len(completadas),
            "activas": len(activas), "viajes_completados": len(completadas),
            "km_evitados": round(sum((p.km_evitados_estimados or km_ruta(p.origen, p.destino) or 0)
                                     for p in activas + completadas)),
            "plata": sum(p.precio_final or 0 for p in activas + completadas),
            "evidencias": sum(len(p.evidencias) for p in pedidos),
            "acuses": sum(bool(p.acuse_en) for p in pedidos),
            "en_garantia": sum(p.pago.retenido for p in pedidos if p.pago),
            "pagado_a_choferes": sum(p.pago.pago_chofer for p in pedidos if p.pago and p.pago.estado == "liberado"),
            "primera_oferta_s": round(sum(tiempos) / len(tiempos), 1) if tiempos else None}


class Motor(PagosMixin):
    def __init__(self) -> None:
        self._locks: dict[str, asyncio.Lock] = defaultdict(asyncio.Lock)
        self._tareas: set[asyncio.Task] = set()
        self._auto_aceptando: set[str] = set()

    # ---------- infraestructura ----------
    def _lanzar(self, coro) -> None:
        t = asyncio.create_task(coro)
        self._tareas.add(t)
        t.add_done_callback(self._tareas.discard)

    async def esperar(self) -> None:
        """Espera a que terminen las respuestas simuladas (para los tests)."""
        while self._tareas:
            await asyncio.gather(*list(self._tareas), return_exceptions=True)

    def reiniciar(self) -> None:
        for t in list(self._tareas):
            t.cancel()
        self._tareas.clear()
        self._auto_aceptando.clear()
        store.reiniciar()
        bus.publish("wa_reinicio", {})

    def publicar_estado(self) -> None:
        bus.publish("wa_estado", {"usuarios": [u.model_dump() for u in store.usuarios.values()],
                                  "pedidos": [p.model_dump() for p in store.pedidos.values()], "kpis": kpis()})

    async def _decir(self, u: Usuario, texto: str) -> None:
        await canal.enviar(u, texto, voz=(u.rol == "chofer" or u.prefiere_voz))

    def _demora(self) -> float:
        base = settings.SIM_RESPUESTA_S
        return random.uniform(base * 0.5, base * 1.5) if base > 0 else 0

    # ---------- entrada ----------
    async def recibir(self, tel: str, texto: str, nombre: str = "", es_audio: bool = False,
                      audio: Optional[str] = None) -> None:
        u = store.usuario(tel, nombre)
        if es_audio:
            u.prefiere_voz = True
        await self.liberar_vencidos()
        await canal.entrada(u, texto, audio, es_audio)
        async with self._locks[tel]:
            try:
                await self._procesar(u, texto)
            except Exception:
                log.exception("Fallo procesando el mensaje de %s", tel)
                await self._decir(u, "Uy, algo falló de mi lado. ¿Me lo repites?")
        store.persistir()
        self.publicar_estado()

    async def audio_no_entendido(self, tel: str, nombre: str = "") -> None:
        u = store.usuario(tel, nombre)
        await canal.entrada(u, "🎤 (nota de voz)", es_audio=True)
        await self._decir(u, "Recibí tu audio, pero no lo pude escuchar bien. ¿Me lo repites o me lo escribes?")

    async def _procesar(self, u: Usuario, texto: str) -> None:
        if u.rol and await self._pagos_whatsapp(u, texto):
            return
        i = await nlu.interpretar(texto, u.rol)
        if u.rol is None:
            rol = i.rol
            if not rol and (u.pendiente or {}).get("tipo") == "rol":
                t = normalizar(texto)
                if re.search(r"\b(1|uno|camion\w*|chofer|transportista|conductor|manejo)\b", t):
                    rol = "chofer"
                elif re.search(r"\b(2|dos|carga|proveedor|mandar|enviar|mover|empresa|cliente)\b", t):
                    rol = "proveedor"
            if not rol:
                u.pendiente = {"tipo": "rol"}
                await self._decir(u, BIENVENIDA)
                return
            u.rol, u.pendiente = rol, None
            i = await nlu.interpretar(texto, rol)
            if i.intencion in ("rol", "saludo", "otro", "afirmar", "ayuda", "elegir"):
                plantilla = INTRO_CHOFER if rol == "chofer" else INTRO_PROVEEDOR
                await self._decir(u, plantilla.format(nombre=u.nombre.split()[0]))
                return
        if i.intencion == "rut" and i.rut:
            await self._rut(u, i.rut)
        elif u.rol == "chofer":
            await self._chofer(u, i, texto)
        else:
            await self._proveedor(u, i, texto)

    async def _rut(self, u: Usuario, rut: str) -> None:
        if validar_rut(rut):
            u.rut = formatear_rut(rut)
            await self._decir(u, f"✅ RUT {u.rut} válido. Lo dejé asociado a tu número; los camioneros verán "
                                 "que estás verificado.")
        else:
            await self._decir(u, "Ese RUT no es válido: el dígito verificador no calza. ¿Lo revisas?")

    # =====================================================================
    # CAMIONERO
    # =====================================================================
    async def _chofer(self, u: Usuario, i: Interpretacion, texto: str) -> None:
        pend = u.pendiente or {}
        tipo = pend.get("tipo")
        precio_dicho = _precio(normalizar(texto))
        texto_normalizado = normalizar(texto)

        if re.search(r"\b(agenda|siguiente|proximo|próximo|ruta del dia|ruta de hoy)\b", texto_normalizado):
            await self._agenda_chofer(u)
            return
        if estado := next((e for palabra, e in (("retiro", "retirado"), ("retire", "retirado"),
                                                  ("transito", "en_transito"), ("entregue", "entregado"),
                                                  ("incidencia", "incidencia")) if palabra in texto_normalizado), None):
            pid = re.search(r"\b(p[- ]?\d+)\b", texto_normalizado)
            if pid:
                try:
                    await self.cambiar_estado(pid.group(1).replace(" ", "-"), estado, texto)
                    await self._decir(u, f"✅ Actualicé {pid.group(1).upper()} a {estado.replace('_', ' ')}.")
                except ValueError as exc:
                    await self._decir(u, str(exc))
                return

        if tipo == "elegir_carga" and (i.intencion in ("elegir", "afirmar", "negar") or i.elecciones):
            await self._chofer_elige(u, i, pend["opciones"], precio_dicho)
            return
        if tipo == "oferta_carga" and (i.intencion in ("afirmar", "negar", "elegir") or precio_dicho):
            p = store.pedidos.get(pend["pedido"])
            u.pendiente = None
            if i.afirmacion is False and not precio_dicho:
                await self._decir(u, "Ok, la dejo pasar. Te aviso si aparece otra en tu ruta.")
            elif p and p.abierto():
                await self._ofertar(u, [p], precio_dicho)
            else:
                await self._decir(u, "Esa carga ya la tomó otro camionero. Te aviso apenas aparezca otra.")
            return
        if tipo == "seguir_buscando" and i.intencion in ("afirmar", "negar", "buscar", "buscar_mas"):
            u.pendiente = None
            if i.intencion == "negar":
                await self._decir(u, "Perfecto. ¡Buen viaje! 🚛 Si necesitas algo, mándame un audio.")
            else:
                await self._buscar_para_chofer(u)
            return
        if tipo == "camion" and i.intencion != "camion":
            if cam := nlu.camion("camion " + texto):
                i.intencion, i.camion = "camion", cam
        if tipo == "ubicacion" and i.intencion != "ubicacion":
            ubic, dest = nlu.lugares_chofer(texto)
            if ubic or dest:
                i.intencion, i.ubicacion, i.destino = "ubicacion", ubic, dest

        if i.intencion == "camion" and i.camion:
            await self._registrar_camion(u, i)
        elif i.intencion == "ubicacion":
            if i.ubicacion:
                u.ubicacion = i.ubicacion
            if i.destino:
                u.destino = i.destino
            if i.ubicacion and not i.destino and u.destino == u.ubicacion:
                u.destino = None
            if "pasado manana" in texto_normalizado:
                u.fecha_vuelta = "pasado mañana"
            elif "manana" in texto_normalizado:
                u.fecha_vuelta = "mañana"
            else:
                u.fecha_vuelta = "hoy"
            await self._buscar_para_chofer(u)
        elif i.intencion == "mis_pedidos":
            await self._resumen_chofer(u)
        elif i.intencion in ("buscar", "buscar_mas"):
            await self._buscar_para_chofer(u)
        elif not u.camion or not u.camion.completo():
            await self._decir(u, INTRO_CHOFER.format(nombre=u.nombre.split()[0]))
        else:
            await self._decir(u, "Te escucho. Puedes decirme dónde estás y para dónde vas, preguntarme "
                                 "\"¿qué viajes hay?\" o \"¿cuántos pedidos tengo?\".")

    async def _agenda_chofer(self, u: Usuario) -> None:
        pedidos = [p for p in store.lista_pedidos() if p.chofer_tel == u.telefono and
                   p.estado in ("asignado", "retirado", "en_transito", "incidencia")]
        pedidos.sort(key=lambda p: (p.estado == "incidencia", p.hora_retiro or "99:99", p.creado))
        if not pedidos:
            await self._decir(u, "Tu agenda está libre. Si quieres, dime dónde estás y a dónde vuelves y busco una carga.")
            return
        lineas = []
        for p in pedidos:
            estado = p.estado.replace("_", " ")
            hora = f" · retiro {p.hora_retiro}" if p.hora_retiro else ""
            lineas.append(f"{p.id}: {estado}{hora} · {p.origen} → {p.destino} · {p.descripcion}")
        await self._decir(u, "Tu agenda operativa:\n" + "\n".join(lineas) +
                          "\nPuedes enviar evidencia de retiro o entrega desde el enlace del pedido.")

    async def _registrar_camion(self, u: Usuario, i: Interpretacion) -> None:
        nuevo = i.camion
        cam = u.camion or Camion()
        for campo in ("largo_m", "ancho_m", "alto_m", "volumen_m3", "capacidad_kg"):
            if getattr(nuevo, campo):
                setattr(cam, campo, getattr(nuevo, campo))
        if nuevo.tipo != "seco" or u.camion is None:
            cam.tipo = nuevo.tipo
        u.camion = cam
        if i.ubicacion:
            u.ubicacion = i.ubicacion
        if i.destino:
            u.destino = i.destino
        if not cam.completo():
            u.pendiente = {"tipo": "camion"}
            anotado = []
            if cam.volumen():
                anotado.append(m3(cam.volumen()))
            if cam.capacidad_kg:
                anotado.append(kg(cam.capacidad_kg))
            inicio = f"Anoté {' y '.join(anotado)}. " if anotado else ""
            await self._decir(u, f"{inicio}Me falta {' y '.join(cam.faltantes())}.")
            return
        u.pendiente = None
        medidas = ""
        if cam.largo_m and not cam.volumen_m3:
            medidas = f"{num(cam.largo_m)} × {num(cam.ancho_m or 2.5)} × {num(cam.alto_m or 2.6)} m, "
        supuesto = " (supuse ancho 2,5 m y alto 2,6 m; si no es así, dime)" if cam.largo_m and not (cam.ancho_m and cam.alto_m) and not cam.volumen_m3 else ""
        await self._decir(u, f"✅ Registré tu camión {TIPO_TXT[cam.tipo]}: {medidas}{m3(cam.volumen())} y "
                             f"{kg(cam.capacidad_kg)}{supuesto}.")
        if u.ubicacion:
            await self._buscar_para_chofer(u)
        else:
            u.pendiente = {"tipo": "ubicacion"}
            await self._decir(u, "¿Dónde estás ahora y para dónde vas? Por ejemplo: \"estoy en Chillán y vuelvo "
                                 "a Santiago\".")

    async def _buscar_para_chofer(self, u: Usuario) -> None:
        if not u.camion or not u.camion.completo():
            u.pendiente = {"tipo": "camion"}
            faltan = u.camion.faltantes() if u.camion else ["las medidas de tu camión", "cuánto peso llevas"]
            await self._decir(u, f"Para buscarte carga necesito {' y '.join(faltan)}.")
            return
        if not u.ubicacion:
            u.pendiente = {"tipo": "ubicacion"}
            await self._decir(u, "¿Dónde estás ahora y para dónde vas?")
            return
        pedidos = store.lista_pedidos()
        if u.fecha_vuelta != "hoy":
            pedidos = [p for p in pedidos if p.fecha in (u.fecha_vuelta, "hoy")]
        occ = ocupacion(u, pedidos)
        calces = pedidos_para_chofer(u, pedidos)[:3]
        ruta = f"{u.ubicacion} → {u.destino}" if u.destino else f"cerca de {u.ubicacion}"
        if not calces:
            u.pendiente = None
            await self._decir(u, f"Ahora no hay cargas en tu ruta ({ruta}) que quepan en lo que te queda "
                                 f"({kg(occ['libre_kg'])}, {m3(occ['libre_m3'])}). Quedas en alerta: te aviso apenas "
                                 "un proveedor publique algo en tu camino.")
            return
        lineas = []
        for n, c in enumerate(calces, 1):
            p = c.pedido
            prov = store.usuarios.get(p.proveedor_tel)
            ficha = ficha_proveedor(prov) if prov else {"nivel": "amarillo"}
            desvio = "sin desvío" if c.desvio_km <= 5 else f"te desvías {c.desvio_km:.0f} km"
            lineas.append(f"{n}) {p.descripcion}, {kg(p.peso_kg)} y {m3(p.volumen_m3)}, {p.origen} → {p.destino}, "
                          f"{precio_txt(p)} · {desvio} {emoji(ficha['nivel'])}")
        juntas = que_cabe_junto(calces, u, pedidos)
        cabe = f"\nCaben {len(juntas)} juntas en tu camión." if len(calces) > 1 else ""
        u.pendiente = {"tipo": "elegir_carga", "opciones": [c.pedido.id for c in calces]}
        await self._decir(u, f"Encontré {len(calces)} carga{'s' if len(calces) > 1 else ''} en tu ruta {ruta} que "
                             f"cabe{'n' if len(calces) > 1 else ''} en tu camión:\n" + "\n".join(lineas) + cabe +
                          "\n¿Cuál tomas? Di el número" + (", o \"todas\" para llenar el camión." if len(calces) > 1 else ", o \"sí\"."))

    async def _chofer_elige(self, u: Usuario, i: Interpretacion, opciones: list[str], precio: Optional[int]) -> None:
        if i.afirmacion is False and not i.elecciones:
            u.pendiente = None
            await self._decir(u, "Ok, no tomo ninguna. Te aviso si aparece algo mejor en tu ruta.")
            return
        pedidos = store.lista_pedidos()
        abiertos = [store.pedidos[pid] for pid in opciones if pid in store.pedidos and store.pedidos[pid].abierto()]
        if i.elecciones == [0]:
            calces = [c for c in (evaluar(u, p, pedidos) for p in abiertos) if c]
            elegidos = [c.pedido for c in que_cabe_junto(calces, u, pedidos)]
        elif i.elecciones:
            elegidos = [store.pedidos[opciones[n - 1]] for n in i.elecciones if n <= len(opciones)]
        elif i.afirmacion and len(opciones) == 1:
            elegidos = abiertos[:1]
        else:
            elegidos = []
        elegidos = [p for p in elegidos if p.abierto()]
        if not elegidos:
            await self._decir(u, f"No te entendí cuál. Dime un número del 1 al {len(opciones)}, o \"todas\".")
            return
        u.pendiente = None
        await self._ofertar(u, elegidos, precio if len(elegidos) == 1 else None)

    async def _ofertar(self, u: Usuario, elegidos: list[Pedido], precio: Optional[int]) -> None:
        pedidos = store.lista_pedidos()
        partes = []
        for p in elegidos:
            c = evaluar(u, p, pedidos)
            cot = cotizar(u, p, c.km_a_cargar if c else 0)
            oferta = Oferta(chofer_tel=u.telefono, chofer_nombre=u.nombre, precio=precio or p.precio or cot["precio"],
                            km_a_cargar=c.km_a_cargar if c else 0, desvio_km=c.desvio_km if c else 0, desglose=cot)
            store.agregar_oferta(p, oferta)
            partes.append(f"{p.descripcion} ({p.proveedor_nombre}) por {clp(oferta.precio)}")
            await self._avisar_oferta(p, oferta)
        await self._decir(u, "📨 Le mandé tu oferta a " + ("los proveedores: " if len(partes) > 1 else "") +
                          "; ".join(partes) + ". Te aviso apenas acepten.")
        self.publicar_estado()

    async def _resumen_chofer(self, u: Usuario) -> None:
        pedidos = store.lista_pedidos()
        mios = [p for p in pedidos if p.chofer_tel == u.telefono and
                p.estado in ("asignado", "retirado", "en_transito", "entregado", "incidencia")]
        esperando = [p for p in pedidos if p.abierto() and any(o.chofer_tel == u.telefono and o.estado == "pendiente" for o in p.ofertas)]
        if not u.camion or not u.camion.completo():
            await self._decir(u, "Todavía no tienes pedidos. Primero cuéntame de tu camión: medidas y peso.")
            return
        occ = ocupacion(u, pedidos)
        extra = f"\nTienes {len(esperando)} oferta{'s' if len(esperando) > 1 else ''} esperando respuesta del proveedor." if esperando else ""
        if not mios:
            u.pendiente = {"tipo": "seguir_buscando"}
            await self._decir(u, f"Todavía no tienes pedidos confirmados; tu camión va vacío "
                                 f"({kg(occ['cap_kg'])} y {m3(occ['cap_m3'])} libres).{extra}\n¿Quieres que te busque cargas ahora?")
            return
        lineas = [f"{n}) {p.descripcion}, {kg(p.peso_kg)} y {m3(p.volumen_m3)}, {p.origen} → {p.destino}, "
                  f"{clp(p.precio_final or 0)} · {p.estado.replace('_', ' ')}" for n, p in enumerate(mios, 1)]
        total = sum(p.precio_final or 0 for p in mios)
        u.pendiente = {"tipo": "seguir_buscando"}
        await self._decir(u, f"Tienes {len(mios)} pedido{'s' if len(mios) > 1 else ''} confirmado{'s' if len(mios) > 1 else ''}:\n" +
                          "\n".join(lineas) +
                          f"\nLlevas {kg(occ['kg'])} de {kg(occ['cap_kg'])} y {m3(occ['m3'])} de {m3(occ['cap_m3'])} "
                          f"({occ['pct']}% del camión). Te quedan {kg(occ['libre_kg'])} y {m3(occ['libre_m3'])} libres. "
                          f"Total del viaje: {clp(total)}.{extra}\n¿Quieres que siga buscando proveedores para llenar el camión?")

    # =====================================================================
    # PROVEEDOR
    # =====================================================================
    async def _proveedor(self, u: Usuario, i: Interpretacion, texto: str) -> None:
        pend = u.pendiente or {}
        tipo = pend.get("tipo")
        texto_normalizado = normalizar(texto)
        if "acuse" in texto_normalizado or "confirmo la entrega" in texto_normalizado:
            pid = re.search(r"\b(p[- ]?\d+)\b", texto_normalizado)
            candidatos = [p for p in store.pedidos_de(u.telefono) if p.estado == "entregado"]
            p = store.pedidos.get(pid.group(1).replace(" ", "-").upper()) if pid else (candidatos[-1] if candidatos else None)
            if p:
                try:
                    await self.registrar_acuse(p.id)
                    await self._decir(u, f"✅ Acuse registrado para {p.id}. Gracias por confirmar.")
                except ValueError as exc:
                    await self._decir(u, str(exc))
            else:
                await self._decir(u, "No encuentro una entrega pendiente de acuse.")
            return
        if tipo == "elegir_oferta":
            p = store.pedidos.get(pend["pedido"])
            if p and p.abierto():
                pendientes = p.ofertas_ordenadas()
                if i.intencion == "buscar_mas":
                    await self.buscar_mas(p)
                    return
                if (i.elecciones and i.elecciones != [0]) or (i.intencion == "afirmar" and len(pendientes) == 1):
                    n = i.elecciones[0] if i.elecciones else 1
                    if 1 <= n <= len(pendientes):
                        await self.asignar(p, pendientes[n - 1])
                    else:
                        await self._decir(u, f"No tengo la opción {n}. Tienes {len(pendientes)} oferta(s) para {p.id}.")
                    return
                if i.intencion == "negar":
                    await self._decir(u, "Ok, seguimos esperando ofertas. Te aviso apenas lleguen.")
                    return
        if tipo == "borrador" and i.intencion in ("publicar", "otro", "elegir", "afirmar") :
            datos = dict(pend["datos"])
            datos.update({k: v for k, v in nlu.pedido(texto).items() if v})
            if i.afirmacion is False and "precio" in pend.get("falta", []):
                datos["precio"] = None
            await self._publicar(u, datos, borrador=True)
            return

        if i.intencion == "publicar":
            datos = {k: getattr(i, k) for k in ("origen", "destino", "peso_kg", "volumen_m3", "pallets", "precio",
                                                "fecha", "descripcion", "requiere_frio") if getattr(i, k)}
            await self._publicar(u, datos)
        elif i.intencion == "mis_pedidos":
            await self._resumen_proveedor(u)
        elif i.intencion == "buscar_mas":
            abiertos = [p for p in store.pedidos_de(u.telefono) if p.abierto()]
            if abiertos:
                await self.buscar_mas(abiertos[-1])
            else:
                await self._decir(u, "No tienes cargas abiertas. Cuéntame qué necesitas mover.")
        else:
            await self._decir(u, INTRO_PROVEEDOR.format(nombre=u.nombre.split()[0]) +
                              "\nTambién puedes preguntarme \"¿cómo van mis cargas?\".")

    async def _publicar(self, u: Usuario, datos: dict, borrador: bool = False, fuente: str = "WhatsApp",
                        extra: Optional[dict] = None) -> Optional[Pedido]:
        if u.deuda > 0:
            u.pendiente = None
            await self._decir(u, f"⛔ Tienes una deuda de {clp(u.deuda)} y no puedes publicar cargas hasta pagarla. "
                                 "Responde *pagar deuda* y quedas habilitado al tiro.")
            return None
        falta = []
        if not datos.get("origen"):
            falta.append("desde dónde sale")
        if not datos.get("destino"):
            falta.append("hacia dónde va")
        if not datos.get("peso_kg"):
            falta.append("cuánto pesa (en kilos o toneladas)")
        if falta:
            u.pendiente = {"tipo": "borrador", "datos": datos, "falta": falta}
            await self._decir(u, f"Perfecto. Para publicarla me falta saber {', '.join(falta)}.")
            return None
        u.pendiente = None
        estimado = not datos.get("volumen_m3")
        extra = extra or {}
        detalle = extra.get("detalle")
        p = store.nuevo_pedido(
            proveedor_tel=u.telefono, descripcion=datos.get("descripcion") or "carga general",
            origen=datos["origen"], destino=datos["destino"], peso_kg=int(datos["peso_kg"]),
            volumen_m3=datos.get("volumen_m3") or round(datos["peso_kg"] / KG_POR_M3_ESTIMADO, 1),
            pallets=datos.get("pallets"), requiere_frio=bool(datos.get("requiere_frio")),
            precio=datos.get("precio"), fecha=datos.get("fecha") or "hoy", fuente=fuente,
            estado="planificando" if (datos.get("fecha") or "hoy") not in ("hoy", "") else "buscando",
            reserva_anticipada=(datos.get("fecha") or "hoy") not in ("hoy", ""),
            hora_retiro=datos.get("hora_retiro") or getattr(detalle, "hora_desde", None),
            hora_entrega=datos.get("hora_entrega"), **extra)
        calces = choferes_para_pedido(p, store.choferes(), store.lista_pedidos())
        vol = f"~{m3(p.volumen_m3)}, estimado" if estimado else m3(p.volumen_m3)
        cabecera = (f"📦 Publiqué tu carga {p.id}: {p.descripcion}, {kg(p.peso_kg)} ({vol}), {p.origen} → "
                    f"{p.destino}, {p.fecha}, {precio_txt(p) if p.precio else 'pides tarifas'}.")
        u.pendiente = {"tipo": "elegir_oferta", "pedido": p.id}
        # Regla de negocio: si el precio ofrecido está muy por debajo del costo real del trayecto,
        # avisar al proveedor con el desglose de gastos y el precio sugerido.
        if p.precio:
            from bot.tarifas import estimar_costo
            est = estimar_costo(p)
            if p.precio < est["precio_sugerido"] * 0.8:
                await self._decir(u, f"⚠️ Ojo: tu precio de {clp(p.precio)} está muy por debajo del costo real del trayecto. "
                                     f"Estimado: {est['km']:.0f} km · diésel {clp(est['diesel'])} · peajes {clp(est['peajes'])} · "
                                     f"operación {clp(est['operacion'])} · costo total ~{clp(est['costo_tramo'])} "
                                     f"(tu parte ~{est['parte_pct']}%) · precio sugerido ~{clp(est['precio_sugerido'])}. "
                                     f"¿Quieres ajustarlo?")
        if calces:
            reales = await self._convocar(p, calces)
            await self._decir(u, cabecera + "\n\n" + self._texto_ofertas(p, reales))
        else:
            await self._decir(u, f"{cabecera}\n\nAhora no hay camioneros pasando cerca de esa ruta. Amplío la "
                                 "búsqueda a camioneros más lejos.")
            await self.buscar_mas(p, avisar_si_nada=True)
        self.publicar_estado()
        return p

    def _texto_ofertas(self, p: Pedido, reales_avisados: int = 0) -> str:
        ofertas = p.ofertas_ordenadas()
        espera = (f"\nTambién les avisé a {reales_avisados} camionero{'s' if reales_avisados > 1 else ''} más; "
                  "si alguno se suma, te aviso.") if reales_avisados else ""
        if not ofertas:
            return ("Les avisé a los camioneros que pasan por tu ruta. Te mando sus tarifas apenas respondan "
                    "(normalmente en menos de 5 minutos)." if reales_avisados else
                    "Todavía no hay camioneros con tarifa para esta carga. Di \"busca más\" para ampliar la búsqueda.")
        lineas = []
        for n, o in enumerate(ofertas, 1):
            ch = store.usuarios.get(o.chofer_tel)
            f = ficha_chofer(ch) if ch else {"nivel": "amarillo", "frase": ""}
            cam = f"camión {TIPO_TXT[ch.camion.tipo]}" if ch and ch.camion else ""
            linea = f"{n}) {o.chofer_nombre} · *{clp(o.precio)}* · {distancia(o.km_a_cargar)} · {cam} {emoji(f['nivel'])}"
            if o.desglose:
                linea += f"\n   ↳ {resumen(o.desglose)}"
            lineas.append(linea)
        mejor = ofertas[0].desglose
        ahorro = (f"\nUn flete dedicado (camión solo para ti, vuelve vacío) costaría ~{clp(mejor['dedicado'])}: "
                  f"ahorras {clp(mejor['ahorro'])}.") if mejor and mejor.get("ahorro") else ""
        return (f"{len(ofertas)} camionero{'s' if len(ofertas) > 1 else ''} pasa{'n' if len(ofertas) > 1 else ''} por "
                f"tu ruta y {'ya tienen' if len(ofertas) > 1 else 'ya tiene'} tarifa para tu carga:\n" + "\n".join(lineas) +
                ahorro + espera + "\n\nResponde el número para reservar, o \"busca más\".")

    async def buscar_mas(self, p: Pedido, avisar_si_nada: bool = True) -> int:
        u = store.usuarios[p.proveedor_tel]
        antes = len(p.ofertas_ordenadas())
        calces = [c for c in choferes_para_pedido(p, store.choferes(), store.lista_pedidos(), factor_radio=3.0)
                  if c.chofer.telefono not in p.avisados]
        if calces:
            reales = await self._convocar(p, calces)
            nuevas = len(p.ofertas_ordenadas()) - antes
            u.pendiente = {"tipo": "elegir_oferta", "pedido": p.id}
            await self._decir(u, f"🔎 Amplié la búsqueda para {p.id}: {nuevas} tarifa{'s' if nuevas != 1 else ''} "
                                 f"nueva{'s' if nuevas != 1 else ''}.\n\n" + self._texto_ofertas(p, reales))
        elif avisar_si_nada:
            await self._decir(u, f"Ya consulté a todos los camioneros que pasan por esa ruta. Apenas alguien nuevo "
                                 f"quede disponible cerca, le aviso de {p.id}.")
        self.publicar_estado()
        return len(calces)

    async def _convocar(self, p: Pedido, calces) -> int:
        """Los camioneros simulados ya declararon su tarifa: cotizan al tiro. A los reales se les pregunta por
        WhatsApp con la tarifa calculada. Devuelve a cuántos reales se les avisó."""
        prov = store.usuarios.get(p.proveedor_tel)
        ficha = ficha_proveedor(prov) if prov else {"nivel": "amarillo", "frase": ""}
        reales = 0
        for c in calces:
            ch = c.chofer
            if ch.telefono in p.avisados:
                continue
            p.avisados.append(ch.telefono)
            cot = cotizar(ch, p, c.km_a_cargar)
            if ch.simulado:
                store.agregar_oferta(p, Oferta(chofer_tel=ch.telefono, chofer_nombre=ch.nombre, precio=cot["precio"],
                                               km_a_cargar=c.km_a_cargar, desvio_km=c.desvio_km, desglose=cot))
                continue
            reales += 1
            ch.pendiente = {"tipo": "oferta_carga", "pedido": p.id}
            paga = f"el proveedor ofrece {clp(p.precio)}" if p.precio else f"según tu tarifa serían {clp(cot['precio'])}"
            await self._decir(ch, f"🔔 Nueva carga en tu ruta: {p.descripcion}, {kg(p.peso_kg)} y {m3(p.volumen_m3)}, "
                                  f"{p.origen} → {p.destino}, {p.fecha}; {paga}. Está {distancia(c.km_a_cargar)} de ti.\n"
                                  f"↳ {resumen(cot)}\n{emoji(ficha['nivel'])} {ficha['frase']}.\n"
                                  "¿La tomas? Responde sí, o dime tu precio.")
        return reales

    async def _avisar_oferta(self, p: Pedido, nueva: Optional[Oferta] = None) -> None:
        prov = store.usuarios.get(p.proveedor_tel)
        if not prov or not p.ofertas_ordenadas():
            return
        if prov.simulado:
            if p.id not in self._auto_aceptando:
                self._auto_aceptando.add(p.id)
                self._lanzar(self._aceptar_simulado(p))
            return
        prov.pendiente = {"tipo": "elegir_oferta", "pedido": p.id}
        intro = f"🚛 {nueva.chofer_nombre} se sumó con {clp(nueva.precio)} para tu carga {p.id}.\n\n" if nueva else ""
        await self._decir(prov, intro + self._texto_ofertas(p))

    async def _aceptar_simulado(self, p: Pedido) -> None:
        await asyncio.sleep(self._demora())
        ofertas = p.ofertas_ordenadas()
        if p.abierto() and ofertas:
            await self.asignar(p, ofertas[0])
        self._auto_aceptando.discard(p.id)

    async def asignar(self, p: Pedido, oferta: Oferta) -> bool:
        prov = store.usuarios[p.proveedor_tel]
        ch = store.usuarios.get(oferta.chofer_tel)
        if not p.abierto() or not ch:
            return False
        occ = ocupacion(ch, store.lista_pedidos())
        if p.peso_kg > occ["libre_kg"] or (p.volumen_m3 or 0) > occ["libre_m3"]:
            oferta.estado = "rechazada"
            await self._decir(prov, f"{ch.nombre} ya llenó su camión con otras cargas. Elige otra oferta o di \"busca más\".")
            self.publicar_estado()
            return False
        p.estado, p.chofer_tel, p.precio_final = "asignado", ch.telefono, oferta.precio
        p.actualizado = time.time()
        p.oferta_en = p.actualizado
        p.aceptacion_en = p.actualizado
        p.km_vacios_antes_estimados = round(km_ruta(ch.ubicacion, ch.destino) or 0, 1)
        p.km_vacios_despues_estimados = round(km_ruta(p.destino, ch.destino) or 0, 1)
        p.km_evitados_estimados = round(max(0, p.km_vacios_antes_estimados - p.km_vacios_despues_estimados), 1)
        p.reserva_anticipada = p.fecha not in ("hoy", "") or getattr(ch, "fecha_vuelta", "hoy") != "hoy"
        for o in p.ofertas:
            o.estado = "aceptada" if o is oferta else "rechazada"
        if (prov.pendiente or {}).get("pedido") == p.id:
            prov.pendiente = None
        fch, fprov = ficha_chofer(ch), ficha_proveedor(prov)
        await self._decir(prov, f"✅ Listo: {ch.nombre} lleva tu carga {p.id} ({p.descripcion}) por {clp(oferta.precio)}.\n"
                                f"{emoji(fch['nivel'])} {fch['frase']}.\nSu WhatsApp: {ch.telefono}. Te aviso cuando la retire.")
        occ = ocupacion(ch, store.lista_pedidos())
        ch.pendiente = {"tipo": "seguir_buscando"}
        await self._decir(ch, f"✅ ¡Confirmado! {prov.nombre} aceptó: {p.descripcion}, {kg(p.peso_kg)}, {p.origen} → "
                              f"{p.destino}, {p.fecha}, por {clp(oferta.precio)}.\n{emoji(fprov['nivel'])} {fprov['frase']}. "
                              f"Contacto: {prov.telefono}.\nLlevas {kg(occ['kg'])} de {kg(occ['cap_kg'])} y "
                              f"{m3(occ['m3'])} de {m3(occ['cap_m3'])} ({occ['pct']}% del camión). "
                              "¿Quieres que siga buscando proveedores para llenar el camión?")
        await self._iniciar_pago(p)
        for o in p.ofertas:
            if o.estado == "rechazada" and o is not oferta and (otro := store.usuarios.get(o.chofer_tel)) and not otro.simulado:
                await self._decir(otro, f"La carga {p.id} ({p.descripcion}) la tomó otro camionero. Sigo buscando para ti.")
        self.publicar_estado()
        store.persistir()
        return True

    async def cambiar_estado(self, pedido_id: str, estado: str, motivo: str = "") -> Pedido:
        p = store.pedidos.get(pedido_id)
        if not p:
            raise ValueError("No existe ese pedido")
        permitidos = {
            "asignado": {"retirado", "incidencia"}, "retirado": {"en_transito", "entregado", "incidencia"},
            "en_transito": {"entregado", "incidencia"}, "entregado": {"acuse_recibido", "incidencia"},
            "incidencia": {"asignado", "retirado", "en_transito", "entregado"},
        }
        if estado not in permitidos.get(p.estado, set()):
            raise ValueError(f"Transición no permitida: {p.estado} → {estado}")
        if estado == "retirado" and p.pago and not p.pago.listo_para_salir():
            raise ValueError("El proveedor todavía no paga la garantía: el camionero no debe retirar")
        p.estado = estado
        p.incidencia = motivo or None if estado == "incidencia" else p.incidencia
        p.actualizado = time.time()
        store.persistir()
        self.publicar_estado()
        return p

    async def registrar_evidencia(self, pedido_id: str, tipo: str, contenido: bytes, nombre: str, mime: str) -> Pedido:
        p = store.pedidos.get(pedido_id)
        if not p:
            raise ValueError("No existe ese pedido")
        if tipo == "recepcion" and p.estado != "asignado":
            raise ValueError("La recepción solo se registra después de asignar el pedido")
        if tipo == "recepcion" and p.pago and not p.pago.listo_para_salir():
            raise ValueError("El proveedor todavía no paga la garantía: el camionero no debe retirar")
        if tipo == "entrega" and p.estado not in ("retirado", "en_transito"):
            raise ValueError("La entrega requiere retiro confirmado o pedido en tránsito")
        evidencia: Evidencia = guardar_evidencia(pedido_id, tipo, contenido, nombre, mime)
        p.evidencias.append(evidencia)
        p.estado = "retirado" if tipo == "recepcion" else "entregado"
        p.actualizado = time.time()
        if tipo == "recepcion":
            p.recepcion_en = time.time()
        else:
            p.entrega_en = time.time()
        store.persistir()
        prov = store.usuarios.get(p.proveedor_tel)
        if prov:
            await self._decir(prov, f"✅ Evidencia de {tipo} recibida para {p.id} ({evidencia.creada_en}). "
                                  "Puedes confirmar el acuse cuando revises la entrega." if tipo == "entrega" else
                                  f"✅ Evidencia de retiro recibida para {p.id} ({evidencia.creada_en}).")
        self.publicar_estado()
        return p

    async def registrar_acuse(self, pedido_id: str) -> Pedido:
        p = store.pedidos.get(pedido_id)
        if not p:
            raise ValueError("No existe ese pedido")
        if p.estado != "entregado":
            raise ValueError("El acuse requiere una entrega registrada")
        from datetime import datetime, timezone
        p.acuse_en = datetime.now(timezone.utc).astimezone().isoformat()
        p.estado = "acuse_recibido"
        p.actualizado = time.time()
        store.persistir()
        ch = store.usuarios.get(p.chofer_tel or "")
        if ch:
            await self._decir(ch, f"✅ El proveedor confirmó el acuse de entrega de {p.id}. ¡Viaje cerrado!")
        await self._liberar(p, "acuse")
        store.persistir()
        self.publicar_estado()
        return p

    async def registrar_reclamo(self, pedido_id: str, razon: str, severidad: str, actor_que_reclama: str,
                                actor_reclamado: str, motivo: str = "", evidencia: Optional[list[str]] = None) -> Pedido:
        from bot.reclamos import crear as crear_reclamo
        p = store.pedidos.get(pedido_id)
        if not p:
            raise ValueError("No existe ese pedido")
        reclamo = crear_reclamo(pedido_id, razon, severidad, actor_que_reclama, actor_reclamado, motivo, evidencia)
        store.agregar_reclamo(reclamo)
        p.incidencia = motivo or razon
        p.actualizado = time.time()
        await self.congelar_pago(p, razon)
        store.persistir()
        prov = store.usuarios.get(p.proveedor_tel)
        if prov and actor_que_reclama == "camionero":
            await self._decir(prov, f"⚠️ Reclamo registrado para {p.id}: {razon}. Te respondemos en 48 horas.")
        self.publicar_estado()
        return p

    async def metricas_camionero(self, tel: str, ventana: str = "hoy") -> dict:
        from bot.metricas import metricas
        ch = store.usuario(tel)
        pedidos = store.lista_pedidos()
        return metricas(ch, pedidos, ventana)

    async def _resumen_proveedor(self, u: Usuario) -> None:
        mios = store.pedidos_de(u.telefono)
        if not mios:
            await self._decir(u, "Todavía no has publicado cargas. Cuéntame qué necesitas mover.")
            return
        lineas = []
        for p in mios:
            pend = [o for o in p.ofertas if o.estado == "pendiente"]
            if p.estado == "asignado":
                ch = store.usuarios.get(p.chofer_tel)
                estado = f"la lleva {ch.nombre if ch else p.chofer_tel} por {clp(p.precio_final or 0)}"
            elif pend:
                estado = f"{len(pend)} oferta(s), la mejor {clp(min(o.precio for o in pend))}"
            else:
                estado = f"buscando camionero (avisé a {len(p.avisados)})"
            lineas.append(f"• {p.id} {p.descripcion}, {p.origen} → {p.destino}: {estado}")
        await self._decir(u, "Tus cargas:\n" + "\n".join(lineas))

    # ---------- plataforma web del proveedor ----------
    async def publicar_solicitud(self, plantilla: Pedido, chofer_tel: Optional[str] = None) -> tuple[Pedido, str]:
        """Solicitud del formulario profesional. Si viene chofer_tel, reserva directo con ese camionero."""
        d = plantilla.detalle
        u = store.usuario(plantilla.proveedor_tel, d.empresa or d.contacto_nombre)
        u.rol = u.rol or "proveedor"
        self.verificar_deuda(u)
        if d.rut and validar_rut(d.rut):
            u.rut = formatear_rut(d.rut)
        datos = {k: getattr(plantilla, k) for k in ("origen", "destino", "peso_kg", "volumen_m3", "pallets", "precio",
                                                    "fecha", "descripcion", "requiere_frio")}
        extra = {"tipo_camion_req": plantilla.tipo_camion_req, "exclusivo": plantilla.exclusivo, "detalle": d}
        p = await self._publicar(u, datos, fuente="Plataforma", extra=extra)
        if not chofer_tel:
            return p, "publicado"
        oferta = next((o for o in p.ofertas_ordenadas() if o.chofer_tel == chofer_tel), None)
        if oferta:
            return p, "asignado" if await self.asignar(p, oferta) else "sin_espacio"
        return p, "esperando_camionero" if chofer_tel in p.avisados else "camionero_no_disponible"

    async def publicar_desde_plataforma(self, tel: str, texto: str) -> tuple[Optional[Pedido], list[str]]:
        u = store.usuario(tel)
        u.rol = u.rol or "proveedor"
        self.verificar_deuda(u)
        datos = nlu.pedido(texto)
        falta = [n for k, n in (("origen", "origen"), ("destino", "destino"), ("peso_kg", "peso")) if not datos.get(k)]
        if falta:
            return None, falta
        p = await self._publicar(u, datos, fuente="Plataforma")
        return p, []


motor = Motor()
