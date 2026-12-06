"""El asistente de voz («Oye Vuelta Llena») se sirve sola y reconoce la palabra de activación."""
import asyncio

from fastapi.testclient import TestClient

from app.main import app
from channels import boton


def test_asistente_y_su_manifest():
    c = TestClient(app)   # sin `with`: no arranca el canal de Telegram
    r = c.get("/asistente")
    assert r.status_code == 200
    assert "Oye Vuelta Llena" in r.text
    assert "speech" in r.text.lower() or "SpeechRecognition" in r.text
    m = c.get("/asistente/manifest.json?t=12345.abc")
    assert m.status_code == 200
    assert m.json()["start_url"] == "/asistente?t=12345.abc"


def test_link_del_asistente(monkeypatch):
    from app.config import settings
    monkeypatch.setattr(settings, "TELEGRAM_BOT_TOKEN", "token-de-prueba")
    url = boton.asistente_link("12345")
    t = url.split("?t=", 1)[1]
    assert boton.chat_de(t) == "12345"


def test_quitar_wake_word():
    assert boton.quitar_wake("Oye Vuelta Llena, quiero una carga a San Antonio") == "quiero una carga a San Antonio"
    assert boton.quitar_wake("oye vuelta llena") == ""
    assert boton.quitar_wake("vuelta llena") == ""
    assert boton.quitar_wake("Quiero una carga a San Antonio") == "Quiero una carga a San Antonio"
    assert boton.quitar_wake("") == ""


def test_agente_responde_a_la_palabra_de_activacion():
    from app.agent import agente
    asyncio.run(agente.mensaje_chofer("Oye Vuelta Llena", canal="dashboard"))
    ultimo = agente.chat_chofer[-1]
    assert ultimo["rol"] == "agente" and "¿Qué necesitas?" in ultimo["texto"]
