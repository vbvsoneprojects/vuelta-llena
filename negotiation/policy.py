"""Reglas de negociación (deterministas). El agente de voz recibe estos mismos números como variables."""
from dataclasses import dataclass

from app.models import Carga, PerfilViaje
from matching.engine import precio_objetivo


def clp(n: int) -> str:
    return "$" + f"{n:,}".replace(",", ".")


def lucas(n: int) -> str:
    """Cómo se dice un precio en voz alta: 420000 -> '420 lucas'."""
    return f"{n // 1000} lucas" if n % 1000 == 0 else clp(n)


@dataclass
class Limites:
    oferta: int        # lo que ofrece el dueño de la carga
    objetivo: int      # lo que pide el agente al abrir
    minimo: int        # nunca aceptar menos


def limites(perfil: PerfilViaje, carga: Carga) -> Limites:
    oferta = carga.precio or perfil.precio_minimo
    return Limites(oferta=oferta, objetivo=precio_objetivo(perfil, carga), minimo=perfil.precio_minimo)


def responder_contraoferta(precio: int, lim: Limites) -> str:
    """'aceptar' si la contraoferta llega al mínimo; si no, 'rechazar'. El agente no regatea dos veces."""
    return "aceptar" if precio >= lim.minimo else "rechazar"
