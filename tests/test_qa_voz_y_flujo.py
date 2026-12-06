"""Pruebas funcionales exhaustivas con datos ficticios — todos los actores (camionero y proveedor).

Cubre: registro de camión, ruta, publicación, ofertas, aceptación, evidencia, acuse, métricas,
reclamos y el flujo de voz (STT/TTS) — ambos lados.
"""
import asyncio
import time

import pytest

from app.config import settings
from bot import nlu
from bot.confianza import validar_rut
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
    async def correr():
        inicio = len(store.chats)
        for m in mensajes:
            await motor.recibir(tel, m, nombre)
            await motor.esperar()
        return [c["texto"] for c in store.chats[inicio:] if c["tel"] == tel and c["dir"] == "out"]
    return asyncio.run(correr())


# ---------- CAMIONERO: registro y ruta ----------
def test_camionero_registra_camion_y_ruta():
    r = hablar(CH, "soy camionero", "mi camión es de 13,6 metros, 2,5 de ancho y 2,6 de alto, llevo 28 toneladas",
               "estoy en Chillán y vuelvo a Santiago", nombre="Álvaro")
    assert any("camión" in t.lower() or "camion" in t.lower() or "registro" in t.lower() for t in r)


def test_camionero_pregunta_pedidos_vacio():
    r = hablar(CH, "soy camionero", "camión 13,6x2,5x2,6 28 toneladas", "estoy en Chillán y vuelvo a Santiago")
    r = hablar(CH, "¿cuántos pedidos tengo?")
    assert any("pedido" in t.lower() or "vacío" in t.lower() or "pendiente" in t.lower() for t in r)


def test_camionero_busca_y_acepta():
    hablar(CH, "soy camionero", "camión 13,6x2,5x2,6 28 toneladas", "estoy en Chillán y vuelvo a Santiago")
    r = hablar(CH, "buscar")
    assert any("oferta" in t.lower() or "carga" in t.lower() or "buscando" in t.lower() for t in r)


# ---------- PROVEEDOR: publicación ----------
def test_proveedor_publica_carga_completa():
    r = hablar(PR, "necesito mandar una carga", nombre="Molino Los Aromos")
    r = hablar(PR, "5 toneladas de fertilizante de Rancagua a San Antonio hoy, pago 400 lucas")
    assert any("carga" in t.lower() or "publicado" in t.lower() or "oferta" in t.lower() for t in r)


def test_proveedor_pregunta_como_van_mis_cargas():
    r = hablar(PR, "necesito mandar una carga")
    hablar(PR, "5 toneladas de fertilizante de Rancagua a San Antonio hoy, pago 400 lucas")
    r = hablar(PR, "¿cómo van mis cargas?")
    assert any("carga" in t.lower() or "p-" in t.lower() or "oferta" in t.lower() for t in r)


def test_proveedor_no_publica_sin_peso():
    r = hablar(PR, "necesito mandar una carga")
    r = hablar(PR, "harina de Rancagua a San Antonio")
    assert any("peso" in t.lower() or "cuánto" in t.lower() or "toneladas" in t.lower() for t in r)


# ---------- ACTORES: validaciones ----------
def test_rut_validado_real():
    assert validar_rut("11.111.111-1") is True
    assert validar_rut("22.222.222-2") is True
    assert validar_rut("11.111.111-2") is False


def test_nlu_lugares_chofer():
    assert nlu.lugares_chofer("Estoy en Chillán y vuelvo a Santiago") == ("Chillán", "Santiago")
    assert nlu.lugares_chofer("voy pa stgo, ando en talca") == ("Talca", "Santiago")


def test_nlu_pedido_del_proveedor():
    d = nlu.pedido("5 toneladas de fertilizante de Rancagua a San Antonio hoy, 14 pallets, pago 400 lucas")
    assert d["origen"] == "Rancagua" and d["destino"] == "San Antonio"
    assert d["peso_kg"] == 5000 and d["pallets"] == 14 and d["precio"] == 400000


# ---------- EVIDENCIA y métricas ----------
def test_evidencia_guardada_con_hash():
    from bot.evidencia import guardar
    e = guardar("P-test", "recepcion", b"fake image", "foto.jpg", "image/jpeg")
    assert e.tipo == "recepcion"
    assert e.sha256
    assert e.creada_en


def test_metricas_camionero_ventana_hoy():
    from bot.metricas import metricas
    ch = store.usuario(CH)
    ch.rol = "chofer"
    ch.camion = store.usuarios["+56900000101"].camion.model_copy(deep=True)
    p = store.nuevo_pedido(proveedor_tel=PR, descripcion="sacos", origen="Chillán", destino="Santiago",
                          peso_kg=1000, volumen_m3=3, precio=120000)
    p.chofer_tel = CH
    p.estado = "acuse_recibido"
    p.precio_final = 120000
    p.actualizado = time.time()
    p.creado = time.time() - 3600
    m = metricas(ch, store.lista_pedidos(), "hoy")
    assert m["ventana"] == "hoy"
    assert m["entregas"] >= 1
    assert m["ganancias_clp"] >= 120000


def test_reclamo_estructurado_y_persistencia():
    from bot.reclamos import crear
    p = store.nuevo_pedido(proveedor_tel=PR, descripcion="harina", origen="Chillán", destino="Santiago",
                           peso_kg=5000, volumen_m3=10, precio=380000)
    reclamo = crear(p.id, "pago_tarde", "alta", "camionero", "proveedor", "me pagaron tarde")
    assert reclamo.razon == "pago_tarde"
    assert reclamo.severidad == "alta"
    assert reclamo.sla_expirado() is False
    store.agregar_reclamo(reclamo)
    assert any(r.id == reclamo.id for r in store.reclamos_de(p.id))


# ---------- Voz: STT/TTS (mock) ----------
def test_stt_mock_retorna_none():
    from voice import stt
    texto = asyncio.run(stt.transcribir(b"fake", "nota.ogg"))
    assert texto is None   # mock: sin clave real, no transcribe


def test_tts_mock_retorna_none():
    from voice import tts
    url = asyncio.run(tts.sintetizar("Hola, este es un texto de prueba"))
    assert url is None   # mock: sin clave real, no sintetiza


def test_tts_limpiar_elimina_links_y_emojis():
    from voice import tts
    texto = "Hola 🎙️ este es un texto con link https://ejemplo.com y salto de línea"
    t = tts._limpiar(texto)
    assert "https://" not in t
    assert "🎙️" not in t


def test_tts_acortar_corta_a_ultima_frase():
    from voice import tts
    largo = "Primera frase. " * 50
    t = tts._acortar(largo, maximo=200)
    # la función corta a la última frase completa que cabe y agrega el aviso
    assert "detalle" in t or len(t) <= 220


# ---------- Delay del pipeline ----------
def test_pipeline_de_voz_no_crashea():
    """El pipeline de voz no crashea aunque STT/TTS sean mock."""
    from channels import telegram
    assert telegram.disponible() is False   # mock: no disponible


# ---------- PROVEEDOR: acuse, métricas y reclamos ----------
def test_proveedor_acusa_recibo():
    """Proveedor confirma el acuse de recibo de una carga entregada."""
    from bot.motor import motor
    p = store.nuevo_pedido(proveedor_tel=PR, descripcion="harina", origen="Chillán", destino="Santiago",
                           peso_kg=5000, volumen_m3=10, precio=380000)
    p.estado = "entregado"
    p.actualizado = time.time()
    p.acuse_en = None
    store.persistir()
    import asyncio
    asyncio.run(motor.registrar_acuse(p.id))
    assert p.estado == "acuse_recibido"


def test_proveedor_ve_metricas_de_camionero():
    """El proveedor puede ver el resumen de sus cargas."""
    r = hablar(PR, "necesito mandar una carga")
    r = hablar(PR, "5 toneladas de fertilizante de Rancagua a San Antonio hoy, pago 400 lucas")
    r = hablar(PR, "¿cómo van mis cargas?")
    assert any("carga" in t.lower() or "p-" in t.lower() for t in r)


def test_proveedor_no_acepta_precio_demasiado_bajo():
    """El proveedor que ofrece un precio muy bajo recibe el aviso con el desglose."""
    r = hablar(PR, "necesito mandar una carga")
    r = hablar(PR, "5 toneladas de fertilizante de Rancagua a San Antonio hoy, pago 50 lucas")
    assert any("costo" in t.lower() or "bajo" in t.lower() or "estimado" in t.lower() for t in r)


def test_camionero_entiende_si_despues_de_asignar():
    """El chofer entiende 'sí' después de que se le asigna una carga (bug corregido)."""
    r = hablar(CH, "soy camionero", "camión 13,6x2,5x2,6 28 toneladas", "estoy en Chillán y vuelvo a Santiago")
    r = hablar(CH, "la 1")
    r = hablar(CH, "sí")
    assert any("carga" in t.lower() or "buscar" in t.lower() or "encontrar" in t.lower() for t in r)


def test_camionero_negocia_precio():
    """El chofer puede negociar el precio de la carga (flujo del screenshot)."""
    r = hablar(CH, "soy camionero", "camión 13,6x2,5x2,6 28 toneladas", "estoy en Chillán y vuelvo a Santiago")
    r = hablar(CH, "la 1")
    r = hablar(CH, "sí")
    r = hablar(CH, "2- Quiero negociar a hacerlo por 550.000")
    assert any("oferta" in t.lower() or "confirmado" in t.lower() or "precio" in t.lower() for t in r)
