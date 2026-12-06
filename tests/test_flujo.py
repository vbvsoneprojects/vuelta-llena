"""Demo visual del flujo: camionero -> asistente -> proveedor -> viaje (sin IA real: reglas)."""
import pytest
from fastapi.testclient import TestClient

from app.config import settings
from app.main import app
from bot import flujo_demo


@pytest.fixture
def c(monkeypatch):
    monkeypatch.setattr(settings, "MOCK_LLM", True)
    flujo_demo.reiniciar()
    return TestClient(app)


CAM = "Voy de Santiago a San Antonio, tengo una rampla de 24 toneladas"
PROV = "Necesito llevar 5 toneladas de fertilizante de Buin a San Antonio, pago 120 lucas"


def test_la_pagina_existe(c):
    assert c.get("/flujo").status_code == 200


def test_el_asistente_anota_al_camionero(c):
    d = c.post("/api/flujo/camionero", json={"texto": CAM}).json()
    assert d["ok"] and d["entendido"]["desde"] == "Santiago" and d["entendido"]["hasta"] == "San Antonio"
    assert any(x["origen"] == "Recién dicho" for x in c.get("/api/flujo/estado").json()["camioneros"])
    c.post("/api/flujo/camionero", json={"texto": CAM})            # repetir no lo duplica
    assert sum(x["origen"] == "Recién dicho" for x in c.get("/api/flujo/estado").json()["camioneros"]) == 1


def test_si_falta_la_ruta_lo_pregunta(c):
    d = c.post("/api/flujo/camionero", json={"texto": "hola"}).json()
    assert not d["ok"] and d["falta"]


def test_el_match_descarta_con_motivo_y_elige_al_que_conviene(c):
    c.post("/api/flujo/camionero", json={"texto": CAM})
    d = c.post("/api/flujo/proveedor", json={"texto": PROV}).json()
    por = {a["camionero"]["nombre"]: a for a in d["analisis"]}
    assert por["Patricio Soto"]["ok"] is False                      # se desvía demasiado
    assert por["Camila Vera"]["ok"] is False                        # va en dirección contraria
    assert por["Hugo Pérez"]["ok"] is False                        # no le caben 5 t
    assert any(not f["ok"] and f["clave"] == "capacidad" for f in por["Hugo Pérez"]["filtros"])
    assert d["match"] and por[d["match"]["camionero"]["nombre"]]["ok"]
    assert 0 < d["trato"]["total"] <= 120000                        # nunca más de lo que ofrece el proveedor
    assert all(a["acuerdo"] <= 120000 for a in d["analisis"] if a["ok"] or a["acuerdo"])   # nadie cobra más de lo ofrecido
    assert d["trato"]["neto"] == d["trato"]["total"] - d["trato"]["comision"]


def test_sin_camionero_que_calce_no_hay_trato(c):
    d = c.post("/api/flujo/proveedor", json={"texto": "Tengo 40 toneladas de cemento de Buin a San Antonio"}).json()
    assert d["match"] is None and not any(a["ok"] for a in d["analisis"])
    assert c.post("/api/flujo/avanzar").status_code == 409


def test_el_viaje_avanza_con_evidencia_y_termina_pagando(c):
    assert c.post("/api/flujo/avanzar").status_code == 409          # sin trato todavía
    c.post("/api/flujo/camionero", json={"texto": CAM})
    c.post("/api/flujo/proveedor", json={"texto": PROV})
    for _ in range(7):
        t = c.post("/api/flujo/avanzar").json()
    assert [p["clave"] for p in t["pasos"]] == [p[0] for p in flujo_demo.PASOS]
    assert [p["evidencia"] for p in t["pasos"]].count(True) == 2    # retiro y entrega
    assert t["pasos"][-1]["clave"] == "pago"
    assert c.post("/api/flujo/avanzar").status_code == 409          # ya terminó
