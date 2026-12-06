"""Lo que dice el chofer -> perfil de viaje."""
from app.geo import canonico
from app.models import PerfilViaje
from extraction import llm_client, mock_parser

SYSTEM = """Eres el despachador de un camionero chileno. Del mensaje del chofer extrae su perfil de viaje:
origen (dónde queda libre), destino (adónde quiere volver), hora_disponible (HH:MM, 24 h),
tipo_camion ("refrigerado" si dice refrigerado/reefer/termo, "cama_baja" si dice cama baja, si no "seco"),
capacidad_pallets, capacidad_ton y precio_minimo en pesos enteros ("350 lucas" = 350000).
Ojo con el sentido: si cuenta un viaje de ida y quiere carga de vuelta ("voy de Santiago a San Antonio y puedo
traerme carga"), queda libre donde termina la ida (San Antonio) y vuelve a donde partió (Santiago).
Deja en null lo que no diga. texto_original = el mensaje tal cual."""


async def extraer(texto: str) -> tuple[PerfilViaje, str]:
    r = await llm_client.completar_json(SYSTEM, texto, PerfilViaje)
    if r is None:
        return mock_parser.extraer_perfil(texto), "reglas"
    r.origen = canonico(r.origen) or r.origen
    r.destino = canonico(r.destino) or r.destino
    if lv := mock_parser.libre_y_vuelta(texto):      # el sentido del viaje lo fijan las reglas: el modelo a veces lo invierte
        r.origen, r.destino = lv
    r.texto_original = texto
    return r, "llm"
