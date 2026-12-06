"""Bot de WhatsApp: entender mensajes, llenar el camión y los flujos completos de camionero y proveedor."""
import asyncio

import pytest

from app.config import settings
from bot import nlu
from bot.confianza import validar_rut
from bot.consolidacion import ocupacion
from bot.motor import motor
from bot.store import DEMO_CHOFER as CH, DEMO_PROVEEDOR as PR, store


@pytest.fixture(autouse=True)
def limpio(monkeypatch):
    monkeypatch.setattr(settings, "SIM_RESPUESTA_S", 0)
    monkeypatch.setattr(settings, "MOCK_LLM", True)
    monkeypatch.setattr(settings, "MOCK_VOICE", True)
    monkeypatch.setattr(settings, "TWILIO_ACCOUNT_SID", "")
    store.reiniciar()
    yield


def hablar(tel: str, *mensajes: str, nombre: str = "") -> list[str]:
    """Manda los mensajes en orden y devuelve lo que el bot le respondió a ese teléfono."""
    async def correr():
        inicio = len(store.chats)
        for m in mensajes:
            await motor.recibir(tel, m, nombre)
            await motor.esperar()
        return [c["texto"] for c in store.chats[inicio:] if c["tel"] == tel and c["dir"] == "out"]
    return asyncio.run(correr())


# ---------- entender ----------
def test_camion_con_medidas_y_peso():
    c = nlu.camion("Mi camión es de 13,6 metros de largo, 2,5 de ancho y 2,7 de alto, llevo 28 toneladas")
    assert (c.largo_m, c.ancho_m, c.alto_m, c.capacidad_kg) == (13.6, 2.5, 2.7, 28000)
    assert c.volumen() == pytest.approx(91.8)


def test_camion_formato_por_y_refrigerado():
    c = nlu.camion("tengo un camion refrigerado 12x2.5x2.6, 24000 kilos")
    assert c.tipo == "refrigerado" and c.capacidad_kg == 24000 and c.largo_m == 12


def test_lugares_del_chofer():
    assert nlu.lugares_chofer("Estoy en Chillán y vuelvo a Santiago") == ("Chillán", "Santiago")
    assert nlu.lugares_chofer("voy pa stgo, ando en talca") == ("Talca", "Santiago")


def test_pedido_del_proveedor():
    d = nlu.pedido("5 toneladas de fertilizante de Rancagua a San Antonio hoy, 14 pallets, pago 400 lucas")
    assert d["origen"] == "Rancagua" and d["destino"] == "San Antonio"
    assert d["peso_kg"] == 5000 and d["pallets"] == 14 and d["precio"] == 400000


def test_elecciones():
    assert nlu.elecciones("la 1 y la 3") == [1, 3]
    assert nlu.elecciones("todas") == [0]
    assert nlu.elecciones("la segunda") == [2]
    assert nlu.elecciones("por 400 lucas") == []


def test_rut():
    assert validar_rut("76.543.210-3")
    assert not validar_rut("76.543.210-4")


# ---------- flujos ----------
CAMION = "Mi camión es una rampla de 13,6 de largo, 2,5 de ancho y 2,7 de alto, llevo 28 toneladas, es seco"


def test_chofer_llena_el_camion_y_pregunta_sus_pedidos():
    r = hablar(CH, "Hola", "soy camionero", CAMION, "Estoy en Chillán y vuelvo a Santiago", nombre="Álvaro")
    assert "camionero" in r[0] and "Registré tu camión" in " ".join(r)
    assert "Encontré 3 cargas" in r[-1]

    r = hablar(CH, "todas")
    assert sum("Confirmado" in x for x in r) == 3
    u = store.usuarios[CH]
    occ = ocupacion(u, store.lista_pedidos())
    assert occ["kg"] == 15500 and occ["libre_kg"] == 12500

    r = hablar(CH, "¿cuántos pedidos tengo?")
    assert "Tienes 3 pedidos" in r[0] and "12.500 kg" in r[0] and "llenar el camión" in r[0]
    r = hablar(CH, "sí")
    assert "afrecho" in r[0]                    # sigue buscando y encuentra la que cabe


def test_chofer_no_recibe_carga_que_no_cabe():
    hablar(CH, "soy camionero", "camión 3/4 de 4,5 de largo, llevo 5 toneladas", "estoy en Chillán y vuelvo a Santiago")
    r = [c["texto"] for c in store.chats if c["tel"] == CH and c["dir"] == "out"]
    assert "harina" in r[-1] and "materiales" not in r[-1]   # 4.000 kg cabe, 8.000 kg no


def test_proveedor_publica_recibe_ofertas_y_elige():
    r = hablar(PR, "necesito mandar una carga", nombre="Distribuidora Demo")
    r = hablar(PR, "5 toneladas de fertilizante de Rancagua a San Antonio hoy, pago 400 lucas")
    assert "Publiqué tu carga" in r[0] and "2 camioneros" in r[0] and "diésel" in r[0]
    p = store.pedidos_de(PR)[0]
    ofertas = p.ofertas_ordenadas()
    assert len(ofertas) == 2 and ofertas[0].precio <= ofertas[1].precio and ofertas[0].desglose
    r = hablar(PR, "la 2")
    assert "Listo:" in r[0]
    assert p.estado == "asignado" and p.chofer_tel == ofertas[1].chofer_tel   # la 2 de la lista que vio


def test_proveedor_completa_datos_que_faltan():
    hablar(PR, "necesito mandar una carga")
    r = hablar(PR, "2 toneladas de harina desde Chillán")
    assert "hacia dónde va" in r[0]
    r = hablar(PR, "a Santiago")
    assert "Publiqué tu carga" in r[0]


def test_chofer_real_recibe_aviso_y_acepta_carga_nueva():
    hablar(CH, "soy camionero", CAMION, "estoy en Rancagua y voy a San Antonio")
    hablar(PR, "necesito mandar una carga")
    hablar(PR, "3 toneladas de cajas de Rancagua a San Antonio, pago 300 lucas")
    aviso = [c["texto"] for c in store.chats if c["tel"] == CH and c["dir"] == "out"][-1]
    assert "Nueva carga en tu ruta" in aviso
    hablar(CH, "sí, la tomo por 320 lucas")
    p = store.pedidos_de(PR)[0]
    assert any(o.chofer_tel == CH and o.precio == 320000 for o in p.ofertas)


# ---------- tarifas ----------
def test_cotizacion_desglosada_y_mas_barata_que_flete_dedicado():
    from bot.tarifas import cotizar
    ch = store.usuarios["+56900000103"]                     # Marcelo, Rancagua -> San Antonio
    p = store.nuevo_pedido(proveedor_tel=PR, origen="Rancagua", destino="San Antonio", peso_kg=5000, volumen_m3=21)
    d = cotizar(ch, p, 0)
    assert d["km_con_carga"] > 100 and d["litros"] == round(d["km_total"] / d["rendimiento_km_l"], 1)
    assert d["diesel"] > 0 and d["peajes"] > 0 and d["parte_pct"] >= 35
    assert d["precio"] < d["dedicado"] and d["ahorro"] > 0
    p.exclusivo = True
    assert cotizar(ch, p, 0)["precio"] > d["precio"]          # camión completo cuesta más


def test_requisitos_del_camion_filtran():
    from bot.consolidacion import choferes_para_pedido
    p = store.nuevo_pedido(proveedor_tel=PR, origen="Rancagua", destino="San Antonio", peso_kg=3000,
                           volumen_m3=8, tipo_camion_req="refrigerado")
    assert choferes_para_pedido(p, store.choferes(), store.lista_pedidos()) == []   # Marcelo y Pedro son secos


def test_ciclo_operativo_evidencia_y_acuse():
    from bot.consolidacion import evaluar
    from bot.modelos import Oferta

    ch = store.usuario(CH)
    ch.rol = "chofer"
    ch.simulado = True
    ch.camion = store.usuarios["+56900000101"].camion.model_copy(deep=True)
    ch.ubicacion, ch.destino = "Chillán", "Santiago"
    prov = store.usuario(PR)
    prov.rol, prov.simulado = "proveedor", True
    p = store.nuevo_pedido(proveedor_tel=PR, descripcion="sacos", origen="Chillán", destino="Santiago",
                           peso_kg=1000, volumen_m3=3, precio=120000)
    calce = evaluar(ch, p, store.lista_pedidos())
    oferta = Oferta(chofer_tel=CH, chofer_nombre=ch.nombre, precio=120000,
                    km_a_cargar=calce.km_a_cargar, desvio_km=calce.desvio_km)
    store.agregar_oferta(p, oferta)

    async def correr():
        assert await motor.asignar(p, oferta)
        assert await motor.registrar_evidencia(p.id, "recepcion", b"retiro", "retiro.txt", "text/plain")
        assert p.estado == "retirado"
        await motor.cambiar_estado(p.id, "en_transito")
        await motor.registrar_evidencia(p.id, "entrega", b"entrega", "entrega.txt", "text/plain")
        assert p.estado == "entregado" and len(p.evidencias) == 2
        await motor.registrar_acuse(p.id)

    asyncio.run(correr())
    assert p.estado == "acuse_recibido" and p.acuse_en
    assert p.km_evitados_estimados is not None


def test_store_persiste_y_recupera_estado(tmp_path, monkeypatch):
    from bot.store import Store

    monkeypatch.setattr(settings, "DB_PATH", tmp_path / "bot.db")
    primero = Store()
    pedido = primero.nuevo_pedido(proveedor_tel=PR, origen="Chillán", destino="Santiago", peso_kg=500, volumen_m3=1)
    pedido.estado = "en_transito"
    primero.persistir()
    segundo = Store()
    assert segundo.pedidos[pedido.id].estado == "en_transito"


def test_reclamo_estructurado():
    from bot.reclamos import crear
    from bot.modelos import Pedido

    p = store.nuevo_pedido(proveedor_tel=PR, origen="Chillán", destino="Santiago", peso_kg=500, volumen_m3=1)
    reclamo = crear(p.id, "pago_tarde", "alta", "camionero", "proveedor", "me pagaron 3 días tarde")
    assert reclamo.razon == "pago_tarde"
    assert reclamo.severidad == "alta"
    assert reclamo.actor_que_reclama == "camionero"
    assert reclamo.actor_reclamado == "proveedor"
    assert reclamo.sla_expirado() is False
    assert reclamo.escalado_por_sla() is False


def test_metricas_camionero():
    from bot.metricas import metricas

    ch = store.usuario(CH)
    ch.rol = "chofer"
    ch.simulado = True
    ch.camion = store.usuarios["+56900000101"].camion.model_copy(deep=True)
    ch.ubicacion, ch.destino = "Chillán", "Santiago"
    p = store.nuevo_pedido(proveedor_tel=PR, descripcion="sacos", origen="Chillán", destino="Santiago",
                           peso_kg=1000, volumen_m3=3, precio=120000)
    p.chofer_tel = CH
    p.estado = "acuse_recibido"
    p.precio_final = 120000
    p.acuse_en = "2026-12-06T10:00:00"
    p.actualizado = __import__("time").time()
    p.creado = __import__("time").time() - 3600

    m = metricas(ch, store.lista_pedidos(), "hoy")
    assert m["entregas"] >= 1
    assert m["ganancias_clp"] >= 120000
    assert m["ventana"] == "hoy"
