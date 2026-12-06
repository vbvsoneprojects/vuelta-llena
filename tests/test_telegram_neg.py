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
    res, enviados = _correr(["300 lucas máximo", "no, 300"])
    assert not res.acuerdo and "350 lucas" in enviados[1] and "350 lucas" in enviados[-1]


def test_dale_acepta_el_objetivo():
    res, _ = _correr(["dale", "Av. Central 123"])
    assert res.acuerdo and res.precio_final >= 400_000


def test_sin_respuesta():
    res, _ = _correr([])
    assert not res.acuerdo


def test_regatea_si_pide_mas_barato():
    global PERFIL
    sin_precio = CARGA.model_copy(update={"precio": None})
    orig, PERFIL = PERFIL, extraer_perfil("Quedo libre en Santiago a las 15:00, vuelvo a San Antonio, refrigerado 24 pallets")
    try:
        lim = telegram_neg.limites(PERFIL, sin_precio)
        res, enviados = _correr_con(sin_precio, ["Puede ser más barato?", "ok", "Bodega 5, Buin"])
    finally:
        PERFIL = orig
    assert res.acuerdo and lim.minimo <= res.precio_final < lim.objetivo
    assert "Le puedo dejar el flete" in enviados[1]


def test_sin_margen_dice_que_es_lo_minimo():
    global PERFIL
    orig, PERFIL = PERFIL, extraer_perfil("Quedo libre en Santiago a las 15:00, vuelvo a San Antonio, refrigerado 24 pallets, minimo 500 lucas")
    try:
        res, enviados = _correr_con(CARGA.model_copy(update={"precio": None}), ["muy caro", "ok", "Bodega 5"])
    finally:
        PERFIL = orig
    assert "lo más bajo que puedo" in enviados[1] and res.acuerdo and res.precio_final == 500_000


def test_rechazo_bajo_minimo_ofrece_minimo_y_cierra_si_acepta():
    res, enviados = _correr(["300 lucas máximo", "ya, 350", "Bodega 5, Buin"])
    assert res.acuerdo and res.precio_final == 350_000


def _correr_con(carga, respuestas):
    global CARGA
    orig, CARGA = CARGA, carga
    try:
        return _correr(respuestas)
    finally:
        CARGA = orig


def test_otro_chofer_toma_el_agente_si_el_anterior_solo_espera():
    from app.agent import Agente
    a = Agente()
    a.chofer_tg, a.estado, a.chofer_nombre = "111", "esperando_cargas", "Maxi"
    a.cargas = {"x": CARGA}
    a._cambiar_chofer()
    assert a.estado == "idle" and a.perfil is None and a.chofer_nombre is None and "x" in a.cargas


def test_aviso_nuevo_igual_a_uno_ya_cerrado_se_ofrece():
    from app.agent import Agente
    from app.models import Match
    a = Agente()
    vieja = CARGA.model_copy(update={"ref": "tg:-100:10:777"})
    nueva = CARGA.model_copy(update={"ref": "tg:-100:99:777"})   # mismo contenido, otro mensaje
    a.tomadas = {vieja.ref}
    a.ranking = [Match(carga=nueva, puntaje=80)]
    assert a._mejor() is not None
