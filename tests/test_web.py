import asyncio

from extraction.mock_parser import extraer_carga, extraer_perfil
from matching.engine import rankear
from sources import web

PERFIL = extraer_perfil("voy saliendo de Santiago a San Antonio, quedo libre a las 3, refrigerado 24 pallets, minimo 350 lucas")


def test_web_simulada_entrega_avisos_extraibles():
    avisos = asyncio.run(web.buscar(PERFIL))
    assert len(avisos) == 3 and all(a.fuente == "web" for a in avisos)
    cargas = [c for a in avisos if (c := extraer_carga(a).carga)]
    assert len(cargas) == 3
    buenas = [m for m in rankear(PERFIL, cargas) if not m.descartada]
    assert [m.carga.origen for m in buenas] == ["Melipilla"]


def test_parrafos_filtra_ruido():
    md = "# Inicio\n\nBienvenidos a nuestro sitio web de noticias.\n\nSe necesita camión rampla Santiago a San Antonio, 18 pallets, pago 400 lucas\n\n[Contacto](x)"
    ps = web._parrafos(md)
    assert len(ps) == 1 and "18 pallets" in ps[0]


def test_consultas_usan_la_ruta():
    assert all("San Antonio" in q for q in web.consultas(PERFIL))


def test_borrar_registro_de_chofer():
    from fastapi.testclient import TestClient
    from app import db
    from app.main import app
    db.guardar_chofer("999001", {"nombre": "Prueba"})
    from app.config import settings
    c = TestClient(app, headers={"X-Admin-Token": settings.ADMIN_TOKEN or ""})
    assert c.delete("/api/registros/choferes/999001").status_code == 200
    assert db.chofer("999001") is None
    assert c.delete("/api/registros/choferes/999001").status_code == 404


def test_mis_viajes_del_chofer(monkeypatch):
    from fastapi.testclient import TestClient
    from app import db
    from app.main import app
    from channels import boton
    from extraction.mock_parser import extraer_perfil
    from app.models import Carga, ResultadoNegociacion
    monkeypatch.setattr(boton.settings, "TELEGRAM_BOT_TOKEN", boton.settings.TELEGRAM_BOT_TOKEN or "x:prueba")
    p = extraer_perfil("Quedo libre en Santiago a las 15:00, vuelvo a San Antonio, refrigerado 24 pallets")
    carga = Carga(id="mv1", origen="Buin", destino="San Antonio", pallets=20, contacto="Felipe")
    r = ResultadoNegociacion(carga_id="mv1", acuerdo=True, precio_final=320_000, transcript=[], modo="telegram")
    db.guardar_viaje(p, carga, r, 110, 90, chofer="777001", detalle={"folio": "VL-1"})
    c = TestClient(app)
    d = c.get("/api/boton/viajes", params={"t": boton.token("777001")}).json()
    assert d["viajes"] >= 1 and d["total"] >= 320_000 and d["lista"][0]["folio"] == "VL-1"
    assert c.get("/api/boton/viajes", params={"t": "777001.malo"}).status_code == 401
    assert c.get("/mis-viajes").status_code == 200
    db.conn().execute("DELETE FROM viajes WHERE chofer = '777001'"); db.conn().commit()
