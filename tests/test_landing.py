"""La landing (Three.js) se sirve sola, con Three.js incluido: no depende de un CDN."""
from fastapi.testclient import TestClient

from app.main import app


def test_landing_y_sus_archivos():
    c = TestClient(app)   # sin `with`: no arranca el canal de Telegram
    r = c.get("/landing")
    assert r.status_code == 200 and "Vuelta Llena" in r.text
    for ruta in ("/static/landing.css", "/static/landing.js", "/static/vendor/three.module.js", "/static/vendor/three.core.js"):
        assert c.get(ruta).status_code == 200, ruta


def test_ejemplo_de_registro():
    c = TestClient(app)
    r = c.get("/ejemplo")
    assert r.status_code == 200 and "factura" in r.text


def test_peajes_por_ruta():
    from matching import peajes
    assert peajes.calcular("Santiago", "Valparaíso")["total"] == 17200          # Lo Prado + Zapata (Ruta 68)
    assert peajes.calcular("Santiago", "Rancagua")["total"] == 12200            # Angostura (Ruta 5 Sur)
    assert peajes.calcular("Santiago", "Los Andes")["total"] == 10600           # Chacabuco (Ruta 57)
    assert peajes.calcular("Quilicura", "Pudahuel")["total"] == 0               # solo ciudad
    assert "Ruta 78" in peajes.calcular("Santiago", "Buin", "San Antonio")["detalle"][0]
