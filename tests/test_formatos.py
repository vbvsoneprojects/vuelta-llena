from app.models import Carga
from extraction import formatos


def test_chofer_completo():
    assert formatos.faltan_chofer("Quedo libre en Santiago a las 15:00, vuelvo a San Antonio, refrigerado 24 pallets, mínimo 350 lucas") == []


def test_chofer_incompleto_pide_lo_que_falta():
    f = formatos.faltan_chofer("voy saliendo a San Antonio")
    assert len(f) == 3 and any("camión" in x for x in f)   # el precio ya no se pide


def test_chofer_completa_en_dos_mensajes():
    assert formatos.faltan_chofer("voy de Santiago a San Antonio. refrigerado 24 pallets, minimo 350 lucas") == []


def test_carga_incompleta():
    c = Carga(origen="Buin", destino="San Antonio")
    assert len(formatos.faltan_carga(c)) == 2   # sin precio: el agente cotiza


def test_carga_completa():
    c = Carga(origen="Buin", destino="San Antonio", pallets=20, hora="17:00", precio=400000)
    assert formatos.faltan_carga(c) == []


def test_parece_pedido():
    assert formatos.parece_pedido("necesito camión urgente")
    assert not formatos.parece_pedido("buenas tardes a todos")


def test_cotizacion_por_costos_sin_precio_publicado():
    from extraction.mock_parser import extraer_perfil
    from matching import costos
    from negotiation.policy import limites
    p = extraer_perfil("Quedo libre en Santiago a las 15:00, vuelvo a San Antonio, refrigerado 24 pallets")
    c = Carga(origen="Buin", destino="San Antonio", pallets=20, hora="17:00")
    cot = costos.cotizar(p, c)
    assert cot and cot["sugerido"] > cot["costo"] > 0
    lim = limites(p, c)
    assert lim.objetivo == cot["sugerido"] and lim.minimo >= cot["costo"]


def test_minimo_del_chofer_manda_si_es_mayor():
    from extraction.mock_parser import extraer_perfil
    from negotiation.policy import limites
    p = extraer_perfil("Quedo libre en Santiago a las 15:00, vuelvo a San Antonio, refrigerado 24 pallets, minimo 500 lucas")
    c = Carga(origen="Buin", destino="San Antonio", pallets=20, hora="17:00")
    assert limites(p, c).minimo == 500_000 and limites(p, c).objetivo >= 500_000
