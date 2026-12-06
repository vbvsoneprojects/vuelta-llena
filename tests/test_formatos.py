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
    assert len(formatos.faltan_carga(c)) == 3   # volumen, cuándo y empresa+RUT (sin precio: el agente cotiza)


def test_carga_completa():
    c = Carga(origen="Buin", destino="San Antonio", pallets=20, hora="17:00", empresa="Frutícola Demo SpA", rut="11.111.111-1")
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


def test_rut_invalido_se_avisa():
    c = Carga(origen="Buin", destino="San Antonio", pallets=20, hora="17:00")
    assert any("dígito verificador" in f for f in formatos.faltan_carga(c, "Frutícola Demo SpA rut 11.111.111-2"))


def test_registro_completo_y_licencia():
    from channels import registro
    from app import db
    chat = "test-registro-1"
    registro.iniciar(chat, pendiente="Quedo libre en Santiago a las 15:00, vuelvo a San Antonio", rol="chofer")
    for r in ["Juan Pérez", "9 8765 4321", "juan arroba gmail punto com", "11.111.111-1", "A5", "HJKL-23", "rampla refrigerada", "24 pallets, 26 toneladas"]:
        msg, ficha, pend = registro.responder(chat, r)
        assert ficha is None, msg
    msg, ficha, pend = registro.responder(chat, "2,8")
    assert ficha["licencia_ok"] and ficha["rendimiento"] == 2.8 and pend.startswith("Quedo libre")
    assert db.chofer(chat)["patente"] == "HJKL-23" and ficha["telefono"] == "+56 9 8765 4321" and ficha["correo"] == "juan@gmail.com"
    texto = registro.completar(pend, ficha)
    assert formatos.faltan_chofer(texto) == []


def test_rampla_con_licencia_a4_no_habilita():
    from channels import registro
    chat = "test-registro-2"
    registro.iniciar(chat, rol="chofer")
    for r in ["Ana Soto", "+56912345678", "no", "22.222.222-2", "A4", "ABCD-12", "rampla seca", "26 toneladas", "no sé"]:
        msg, ficha, _ = registro.responder(chat, r)
    assert ficha and not ficha["licencia_ok"] and "A5" in msg


def test_rut_mal_escrito_se_vuelve_a_pedir():
    from channels import registro
    chat = "test-registro-3"
    registro.iniciar(chat, rol="chofer")
    registro.responder(chat, "Ana Soto")
    assert "celular" in registro.responder(chat, "hola")[0]
    registro.responder(chat, "9 1234 5678")
    registro.responder(chat, "no")
    msg, _, _ = registro.responder(chat, "11.111.111-2")
    assert "dígito verificador" in msg


def test_registro_cliente_y_su_carga_sin_rut():
    import asyncio
    from channels import registro
    from app import db
    chat = "test-cliente-1"
    dichos = []

    async def decir(t):
        dichos.append(t)

    async def correr():
        assert "camionero o cliente" in registro.iniciar(chat)
        for r in ["soy cliente", "Felipe Lagos", "912345678", "felipe@demo.cl", "empresa", "Frutícola Demo SpA", "11.111.111-1"]:
            await registro.turno(chat, r, decir, decir)
    asyncio.run(correr())
    cli = db.cliente(chat)
    assert cli["empresa"] == "Frutícola Demo SpA" and cli["rut"] == "11.111.111-1" and cli["correo"] == "felipe@demo.cl" and "verificacion" in cli
    assert "publica tus cargas" in dichos[-1]


def test_elige_camionero():
    from channels import registro
    registro.iniciar("test-rol-1")
    msg, _, _ = registro.responder("test-rol-1", "camionero")
    assert "9 preguntas" in msg


def test_cliente_persona_natural_solo_pide_su_rut():
    import asyncio
    from channels import registro
    from app import db
    chat = "test-cliente-natural"

    async def decir(t):
        pass

    async def correr():
        registro.iniciar(chat)
        for r in ["cliente", "Rosa Muñoz", "9 1111 2222", "no", "persona natural"]:
            await registro.turno(chat, r, decir, decir)
        assert registro.en_curso(chat)
        await registro.turno(chat, "12.345.678-5", decir, decir)
    asyncio.run(correr())
    cli = db.cliente(chat)
    assert cli["tipo"] == "natural" and cli["empresa"] == "Rosa Muñoz" and cli["rut"] == "12.345.678-5"
