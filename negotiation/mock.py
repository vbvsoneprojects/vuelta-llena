"""Negociación simulada: una contraparte guionizada con algo de variación (determinista por carga).

Produce las líneas una por una para que el dashboard las muestre en vivo.
"""
import random
from typing import AsyncIterator, Optional

from app.models import Carga, LineaConversacion, PerfilViaje, ResultadoNegociacion
from negotiation.policy import Limites, limites, lucas, responder_contraoferta

NOMBRES = ["Marcela", "Jorge", "Paola", "Cristián", "Javiera", "Rodrigo", "Daniela", "Felipe"]
CAMION = {"refrigerado": "rampla refrigerada", "seco": "rampla seca", "cama_baja": "cama baja"}


def _volumen(c: Carga) -> str:
    if c.pallets:
        return f"{c.pallets} pallets"
    if c.toneladas:
        return f"{c.toneladas:g} toneladas"
    return "la carga completa"


def guion(perfil: PerfilViaje, carga: Carga) -> tuple[list[LineaConversacion], ResultadoNegociacion]:
    rnd = random.Random(carga.id)
    lim: Limites = limites(perfil, carga)
    tope = int(round(lim.oferta * rnd.uniform(1.03, 1.08) / 5000) * 5000)   # lo máximo que pagaría
    nombre = rnd.choice(NOMBRES)
    hora_carga = carga.hora or f"{int(perfil.hora_disponible[:2]) + 1:02d}:30"
    direccion = f"Bodega {rnd.randint(2, 18)}, parque industrial de {carga.origen}"
    tipo = carga.tipo_carga or "carga"

    L = []
    def ag(t): L.append(LineaConversacion(rol="agente", texto=t))
    def ct(t): L.append(LineaConversacion(rol="contraparte", texto=t))

    ag(f"Hola, buenas tardes. Le llamo por la carga {('de ' + tipo + ' ') if tipo != 'carga' else ''}de {carga.origen} a {carga.destino}. "
       f"Tengo {CAMION[perfil.tipo_camion]} disponible desde las {perfil.hora_disponible}.")
    if carga.precio:
        ct(f"Ah, perfecto. Habla {nombre}. Son {_volumen(carga)}, cargamos a las {hora_carga}. Pagamos {lucas(carga.precio)}.")
    else:
        ct(f"Ah, perfecto. Habla {nombre}. Son {_volumen(carga)}, cargamos a las {hora_carga}. ¿Cuánto me cobra?")
    argumento = ("El camión es refrigerado y llega hoy mismo a " + carga.destino) if perfil.tipo_camion == "refrigerado" \
        else ("Puedo estar cargando a la hora y llega hoy mismo a " + carga.destino)
    ag(f"{argumento}. ¿Lo podemos dejar en {lucas(lim.objetivo)}?")

    final: Optional[int]
    if lim.objetivo <= tope:
        final = lim.objetivo
        ct(f"Ya, dale, {lucas(final)}.")
    else:
        contra = max(lim.oferta, tope)
        ct(f"{lucas(lim.objetivo)} es mucho... le llego a {lucas(contra)}.")
        final = contra if responder_contraoferta(contra, lim) == "aceptar" else None
    if final:
        ag(("Trato" if final != lim.objetivo else "Perfecto") + f", {lucas(final)}. ¿Me confirma la dirección exacta de carga?")
        ct(f"{direccion}. Pregunte por {nombre} en portería.")
        ag("Perfecto, le confirmo con el chofer en un minuto. ¡Gracias!")
    else:
        ag(f"Lo siento, con menos de {lucas(lim.minimo)} no le conviene al chofer. Si cambia algo, me avisa. Gracias.")

    res = ResultadoNegociacion(
        carga_id=carga.id, acuerdo=bool(final), precio_final=final,
        hora_carga=hora_carga if final else None, direccion=direccion if final else None,
        transcript=L, modo="mock",
    )
    return L, res


async def negociar(perfil: PerfilViaje, carga: Carga) -> AsyncIterator[LineaConversacion | ResultadoNegociacion]:
    lineas, res = guion(perfil, carga)
    for linea in lineas:
        yield linea
    yield res
