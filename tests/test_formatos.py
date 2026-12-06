from app.models import Carga
from extraction import formatos


def test_chofer_completo():
    assert formatos.faltan_chofer("Quedo libre en Santiago a las 15:00, vuelvo a San Antonio, refrigerado 24 pallets, mínimo 350 lucas") == []


def test_chofer_incompleto_pide_lo_que_falta():
    f = formatos.faltan_chofer("voy saliendo a San Antonio")
    assert len(f) == 4 and any("camión" in x for x in f)


def test_chofer_completa_en_dos_mensajes():
    assert formatos.faltan_chofer("voy de Santiago a San Antonio. refrigerado 24 pallets, minimo 350 lucas") == []


def test_carga_incompleta():
    c = Carga(origen="Buin", destino="San Antonio")
    assert len(formatos.faltan_carga(c)) == 3


def test_carga_completa():
    c = Carga(origen="Buin", destino="San Antonio", pallets=20, hora="17:00", precio=400000)
    assert formatos.faltan_carga(c) == []


def test_parece_pedido():
    assert formatos.parece_pedido("necesito camión urgente")
    assert not formatos.parece_pedido("buenas tardes a todos")
