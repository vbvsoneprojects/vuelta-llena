import pytest

from app.models import Mensaje
from extraction.mock_parser import extraer_carga, extraer_perfil
from negotiation.mock import guion
from simulator.player import cargar_semilla


def ext(texto: str):
    return extraer_carga(Mensaje(id=1, autor="Prueba", texto=texto))


def test_mensaje_clasico_del_grupo():
    r = ext("nesesito camion stgo-sn antonio 18 pallets vino urgte pago 400 lucas carga quilicura 16:30")
    c = r.carga
    assert r.tipo == "carga"
    assert (c.origen, c.destino) == ("Quilicura", "San Antonio")
    assert (c.pallets, c.precio, c.hora, c.tipo_carga, c.fecha) == (18, 400_000, "16:30", "vino", "hoy")
    assert not c.requiere_frio


@pytest.mark.parametrize("texto,precio", [
    ("cerezas buin a sn antonio 22 pall reefer 380 mil", 380_000),
    ("congelados renca a concepcion 20 pallets 1,2 palos", 1_200_000),
    ("papel talca a stgo 24 pallets $600.000", 600_000),
    ("arroz linares a santiago 20 pallets pago 700", 700_000),
])
def test_precios_chilenos(texto, precio):
    assert ext(texto).carga.precio == precio


def test_frio_y_cama_baja():
    assert ext("cerezas buin a sn antonio 22 pall 380 mil").carga.requiere_frio
    assert ext("madera talca a sn antonio 30 ton cama baja 650 lucas").carga.requiere_cama_baja


def test_spam_y_saludos():
    assert ext("VENDO NEUMATICOS 295/80 baratos").tipo == "spam"
    assert ext("buenas tardes grupo").tipo == "saludo"
    assert ext("alguien que me preste una gata de 20 ton en pudahuel?").tipo != "carga"


def test_duplicados_tienen_mismo_id():
    t = "nesesito camion stgo-sn antonio 18 pallets vino urgte pago 400 lucas carga quilicura 16:30"
    assert ext(t).carga.id == ext(t).carga.id


def test_perfil_del_chofer():
    p = extraer_perfil("Descargo en Santiago a las 15:00, tengo rampla refrigerada de 24 pallets, "
                       "quiero volver a San Antonio, mínimo $350.000")
    assert (p.origen, p.destino, p.hora_disponible) == ("Santiago", "San Antonio", "15:00")
    assert (p.tipo_camion, p.capacidad_pallets, p.precio_minimo) == ("refrigerado", 24, 350_000)


def test_semilla_tiene_80_y_varias_cargas_buenas():
    from matching.engine import rankear
    msgs = cargar_semilla()
    assert len(msgs) == 80
    cargas = {c.id: c for m in msgs if (c := extraer_carga(m).carga)}
    p = extraer_perfil("Descargo en Santiago a las 15:00, rampla refrigerada 24 pallets, volver a San Antonio, mínimo 350 lucas")
    buenas = [m for m in rankear(p, list(cargas.values())) if not m.descartada and m.puntaje >= 60]
    assert 2 <= len(buenas) <= 4


def test_negociacion_nunca_baja_del_minimo():
    p = extraer_perfil("Descargo en Santiago a las 15:00, rampla refrigerada 24 pallets, volver a San Antonio, mínimo 350 lucas")
    for texto in ["vino quilicura a sn antonio 18 pallets 400 lucas 16:30",
                  "cajas maipu a sn antonio 10 pallets 330 lucas 18:00",
                  "uva san bernardo a sn antonio 20 pallets 370 lucas 16:00"]:
        _, res = guion(p, ext(texto).carga)
        if res.acuerdo:
            assert res.precio_final >= p.precio_minimo
