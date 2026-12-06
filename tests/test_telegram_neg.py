import asyncio

from app.models import Carga
from extraction.mock_parser import extraer_perfil
from negotiation import telegram_neg
from channels import telegram

PERFIL = extraer_perfil("voy saliendo de Santiago a San Antonio, quedo libre a las 3, refrigerado 24 pallets, minimo 350 lucas")
CARGA = Carga(id="x", origen="Buin", destino="San Antonio", tipo_carga="cerezas", pallets=20, precio=400_000,
              contacto="Pedro", ref="tg:-100:55:777")


def _correr(respuestas):
    enviados = []

    async def enviar(chat_id, texto, responder_a=None):
        enviados.append(texto)

    async def esperar(chat_id, user_id, timeout):
        return respuestas.pop(0) if respuestas else None

    telegram.enviar, telegram.esperar_respuesta = enviar, esperar
    pasos = []

    async def main():
        async for p in telegram_neg.negociar(PERFIL, CARGA):
            pasos.append(p)
    asyncio.run(main())
    return pasos[-1], enviados


def test_acepta_contraoferta_sobre_minimo():
    res, _ = _correr(["le llego a 420", "Bodega 5 Buin, a las 17:00"])
    assert res.acuerdo and res.precio_final == 420_000 and res.hora_carga == "17:00"


def test_rechaza_bajo_minimo():
    res, enviados = _correr(["300 lucas máximo"])
    assert not res.acuerdo and "350 lucas" in enviados[-1]


def test_dale_acepta_el_objetivo():
    res, _ = _correr(["dale", "Av. Central 123"])
    assert res.acuerdo and res.precio_final >= 400_000


def test_sin_respuesta():
    res, _ = _correr([])
    assert not res.acuerdo
