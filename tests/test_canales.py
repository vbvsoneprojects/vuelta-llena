import asyncio

from fastapi.testclient import TestClient

from app.main import app
from extraction.mock_parser import extraer_perfil
from verification import croma


def test_voy_saliendo():
    p = extraer_perfil("voy saliendo a San Antonio desde Quilicura, rampla seca, minimo 300 lucas")
    assert (p.origen, p.destino, p.tipo_camion, p.precio_minimo) == ("Quilicura", "San Antonio", "seco", 300_000)
    p = extraer_perfil("voy saliendo de Santiago a San Antonio, quedo libre a las 3, refrigerado 24 pallets, minimo 350 lucas")
    assert (p.origen, p.destino, p.hora_disponible, p.tipo_camion) == ("Santiago", "San Antonio", "15:00", "refrigerado")


def test_croma_simulado():
    v = asyncio.run(croma.verificar("Despacho viña"))
    assert v["estado"] == "verificado" and v["fuente"] == "simulado"
    assert asyncio.run(croma.verificar("Distrib. Maipo"))["estado"] == "con_antecedentes"
    assert asyncio.run(croma.verificar(""))["estado"] == "sin_datos"


def test_webhook_whatsapp_responde_twiml():
    with TestClient(app) as c:
        r = c.post("/webhooks/whatsapp", data={"From": "whatsapp:+56900000000", "Body": "hola", "NumMedia": "0"})
        assert r.status_code == 200
        assert "<Response>" in r.text
