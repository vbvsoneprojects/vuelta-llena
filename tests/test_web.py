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
