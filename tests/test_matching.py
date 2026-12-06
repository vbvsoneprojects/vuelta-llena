from app.models import Carga, PerfilViaje
from matching.engine import evaluar, precio_objetivo, rankear

PERFIL = PerfilViaje(origen="Santiago", destino="San Antonio", hora_disponible="15:00",
                     tipo_camion="refrigerado", capacidad_pallets=24, precio_minimo=350_000)


def carga(**kw) -> Carga:
    base = dict(id=kw.pop("id", "x"), origen="Quilicura", destino="San Antonio", hora="16:30", fecha="hoy",
                tipo_carga="vino", pallets=18, precio=400_000)
    base.update(kw)
    return Carga(**base)


def test_carga_ideal_calza_con_explicacion():
    m = evaluar(PERFIL, carga(), max_desvio_km=60)
    assert not m.descartada
    assert m.puntaje >= 70
    assert m.desvio_km < 25
    assert any("calza ruta" in e for e in m.explicacion)
    assert any("sobre tu mínimo" in e for e in m.explicacion)


def test_descarta_cama_baja_y_frio():
    assert evaluar(PERFIL, carga(requiere_cama_baja=True)).motivo == "requiere cama baja"
    seco = PERFIL.model_copy(update={"tipo_camion": "seco"})
    assert evaluar(seco, carga(requiere_frio=True)).motivo == "requiere camión refrigerado"


def test_descarta_capacidad():
    m = evaluar(PERFIL, carga(pallets=30))
    assert m.descartada and "30 pallets" in m.motivo


def test_descarta_direccion_contraria_y_desvio():
    assert "contraria" in evaluar(PERFIL, carga(origen="Rancagua", destino="Talca")).motivo
    m = evaluar(PERFIL, carga(origen="Pudahuel", destino="Valparaíso"), max_desvio_km=60)
    assert m.descartada and "desvío" in m.motivo


def test_descarta_horario_y_fecha():
    assert "no alcanzas" in evaluar(PERFIL, carga(hora="14:00")).motivo
    assert "mañana" in evaluar(PERFIL, carga(fecha="mañana")).motivo


def test_precio_bajo_minimo():
    assert evaluar(PERFIL, carga(precio=250_000)).descartada            # muy bajo
    m = evaluar(PERFIL, carga(precio=335_000))                           # se negocia
    assert not m.descartada and any("se negocia" in e for e in m.explicacion)


def test_objetivo_nunca_bajo_minimo():
    assert precio_objetivo(PERFIL, carga(precio=400_000)) == 440_000
    assert precio_objetivo(PERFIL, carga(precio=300_000)) >= 350_000
    assert precio_objetivo(PERFIL, carga(precio=None)) >= 350_000


def test_ranking_ordena_y_omite_duplicadas():
    buena = carga(id="a")
    peor = carga(id="b", origen="Buin", precio=360_000, hora="18:30")
    dup = carga(id="c", duplicada_de="a")
    mala = carga(id="d", origen="Rancagua", destino="Talca")
    r = rankear(PERFIL, [peor, mala, buena, dup])
    assert [m.carga.id for m in r] == ["a", "b", "d"]
    assert r[-1].descartada


def test_determinista():
    a = evaluar(PERFIL, carga())
    b = evaluar(PERFIL, carga())
    assert a.model_dump() == b.model_dump()


def test_entiende_ciudades_del_norte():
    from extraction.mock_parser import extraer_perfil
    p = extraer_perfil("De La Serena a Santiago, refrigerado 24 pallets")
    assert (p.origen, p.destino) == ("La Serena", "Santiago")


def test_carga_parcial_se_cobra_proporcional():
    from app.models import Mensaje
    from extraction.mock_parser import extraer_carga, extraer_perfil
    from matching.engine import rankear
    p = extraer_perfil("Quedo libre en La Serena a las 15:00, vuelvo a Santiago, refrigerado 24 pallets")
    poca = extraer_carga(Mensaje(id=1, autor="F", texto="Coquimbo a Santiago 4 pallets hoy 18:00", hora="13:00", fuente="grupo")).carga
    mucha = extraer_carga(Mensaje(id=2, autor="F", texto="Coquimbo a Santiago 20 pallets hoy 18:00", hora="13:00", fuente="grupo")).carga
    a, b = rankear(p, [poca])[0], rankear(p, [mucha])[0]
    assert a.precio_objetivo < b.precio_objetivo / 2


def test_viaje_de_ida_queda_libre_en_el_destino():
    from extraction.mock_parser import extraer_perfil
    p = extraer_perfil("Voy de Santiago a San Antonio y puedo traerme carga a las 18:00 horas.")
    assert (p.origen, p.destino) == ("San Antonio", "Santiago")
    p = extraer_perfil("Descargo en Santiago a las 15:00, quiero volver a San Antonio")
    assert (p.origen, p.destino) == ("Santiago", "San Antonio")
