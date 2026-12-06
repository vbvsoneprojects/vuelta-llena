"""Negociación REAL por Telegram con el dueño de una carga publicada en el grupo.

El agente responde al aviso dentro del grupo (citándolo y mencionando al dueño), espera su respuesta
y aplica la misma política que la versión simulada: abre pidiendo el precio objetivo y acepta
cualquier contraoferta que llegue al mínimo del chofer. Nunca baja del mínimo.
"""
import asyncio
import re
from typing import AsyncIterator, Optional

from app.models import Carga, LineaConversacion, PerfilViaje, ResultadoNegociacion
from channels import telegram
from extraction.mock_parser import _precio
from negotiation.policy import limites, lucas, responder_contraoferta

ESPERA_S = 150          # cuánto espera la respuesta del dueño antes de pasar a la siguiente carga
CAMION = {"refrigerado": "rampla refrigerada", "seco": "rampla seca", "cama_baja": "cama baja"}
SI = re.compile(r"\b(si|sí|dale|ok|okey|trato|acepto|listo|hecho|de acuerdo|perfecto|ya)\b", re.I)
NO = re.compile(r"\b(no|nop|imposible|muy caro|caro|paso)\b", re.I)
BARATO = re.compile(r"barat|rebaj|descuent|menos|mejor precio|mas bajo|más bajo|caro|alto|mucho|bajar|baje|achic", re.I)


def _redondear(n: float, paso: int = 5000) -> int:
    return int(round(n / paso) * paso)


def es_de_telegram(carga: Carga) -> bool:
    return bool(carga.ref and carga.ref.startswith("tg:"))


def _ref(carga: Carga) -> tuple[str, int, str]:
    _, chat_id, msg_id, user_id = carga.ref.split(":", 3)
    return chat_id, int(msg_id), user_id


def _leer_precio(texto: str) -> Optional[int]:
    p = _precio(texto.lower())
    if p:
        return p
    m = re.search(r"\b(\d{3})\b", texto)          # "480" a secas en una negociación = 480 lucas
    return int(m.group(1)) * 1000 if m else None


def _cantidad(carga) -> str:
    if carga.pallets:
        return f" ({carga.pallets} pallets)"
    return f" ({carga.toneladas:g} toneladas)" if carga.toneladas else ""


async def negociar(perfil: PerfilViaje, carga: Carga) -> AsyncIterator[LineaConversacion | ResultadoNegociacion]:
    chat_id, msg_id, user_id = _ref(carga)
    lim = limites(perfil, carga)
    nombre = carga.contacto or "dueño"
    L: list[LineaConversacion] = []

    async def agente(texto: str, citar: Optional[int] = None):
        await telegram.enviar(chat_id, texto, responder_a=citar)
        linea = LineaConversacion(rol="agente", texto=texto)
        L.append(linea)
        return linea

    def dueno(texto: str):
        linea = LineaConversacion(rol="contraparte", texto=texto)
        L.append(linea)
        return linea

    def fin(acuerdo: bool, precio: Optional[int] = None, hora: Optional[str] = None, direccion: Optional[str] = None):
        return ResultadoNegociacion(carga_id=carga.id, acuerdo=acuerdo, precio_final=precio, hora_carga=hora,
                                    direccion=direccion, transcript=L, modo="telegram")

    yield await agente(
        f"Hola {nombre}, soy Vuelta Llena, despachador de un chofer con {CAMION[perfil.tipo_camion]} libre en "
        f"{perfil.origen} a las {perfil.hora_disponible}, rumbo a {carga.destino}. Le tomo su carga"
        f"{(' de ' + carga.tipo_carga) if carga.tipo_carga else ''}{_cantidad(carga)}: le cotizo {lucas(lim.objetivo)} por el flete, con petróleo y peajes incluidos. "
        "¿Le parece? Respóndame aquí mismo.", citar=msg_id)

    # Regateo: hasta 3 rondas. Baja de a poco hacia el mínimo del chofer, nunca más abajo.
    oferta = lim.objetivo
    precio: Optional[int] = None
    ultimo_dicho = False
    for ronda in range(5):
        respuesta = await telegram.esperar_respuesta(chat_id, user_id, ESPERA_S)
        if respuesta is None:
            yield await agente(f"Sin respuesta de {nombre}; sigo con otra carga. Si le interesa, escríbame.")
            yield fin(False)
            return
        yield dueno(respuesta)

        pedido = _leer_precio(respuesta)
        if pedido is not None:
            if pedido >= lim.minimo:                       # su contraoferta cubre los costos del chofer
                precio = pedido
                break
            if not ultimo_dicho:
                oferta, ultimo_dicho = lim.minimo, True
                yield await agente(f"{lucas(pedido)} no le alcanza al chofer para el petróleo, los peajes y su tiempo. "
                                   f"Lo más bajo que puedo es {lucas(oferta)}. ¿Lo cerramos?")
                continue
            break                                         # insiste bajo el mínimo: no hay trato
        if BARATO.search(respuesta) or NO.search(respuesta):
            if ultimo_dicho:
                break                                     # ya ofreció el mínimo y le siguen pidiendo menos
            if oferta <= lim.minimo:
                ultimo_dicho = True
                yield await agente(f"{lucas(oferta)} ya es lo más bajo que puedo: cubre petróleo, peajes y el "
                                   "tiempo del chofer. ¿Lo cerramos?")
                continue
            # 1ª rebaja: a mitad de camino; 2ª: directo al mínimo del chofer como última oferta
            nueva = lim.minimo if oferta < lim.objetivo else max(lim.minimo, _redondear((oferta + lim.minimo) / 2))
            ultimo = nueva == lim.minimo
            oferta, ultimo_dicho = nueva, ultimo
            yield await agente(f"Le puedo dejar el flete en {lucas(oferta)}"
                               + (", y es lo último que puedo." if ultimo else ".") + " ¿Lo cerramos?")
            continue
        if SI.search(respuesta):
            precio = oferta
            break
        yield await agente(f"¿Le parece {lucas(oferta)}? Respóndame sí, o dígame cuánto ofrece.")

    if precio is None:
        yield await agente(f"Gracias {nombre}. {lucas(lim.minimo)} es lo mínimo: menos que eso no le cubre al chofer "
                           "el petróleo, los peajes y su tiempo. Si le sirve, escríbame y lo vemos.")
        yield fin(False)
        return

    yield await agente(f"Trato, {lucas(precio)}. ¿Me confirma la dirección exacta y la hora de carga?")
    detalle = await telegram.esperar_respuesta(chat_id, user_id, ESPERA_S)
    if detalle:
        yield dueno(detalle)
    from extraction.mock_parser import _hora
    hora = (_hora(detalle.lower()) if detalle else None) or carga.hora or "por confirmar"
    from extraction.formatos import limpiar_direccion
    direccion = limpiar_direccion(detalle) if detalle else f"{carga.origen} (dirección por confirmar)"
    yield await agente("Perfecto, le confirmo con el chofer en un minuto.")
    yield fin(True, precio, hora, direccion)
