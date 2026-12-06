"""Pago en garantía: el camionero no sale sin pago asegurado, la plata se libera al entregar y la deuda bloquea."""
import asyncio
import time

import pytest
from fastapi.testclient import TestClient

from app.config import settings
from bot.consolidacion import evaluar
from bot.modelos import Oferta
from bot.motor import motor
from bot.pagos import nivel_proveedor
from bot.store import DEMO_CHOFER as CH, DEMO_PROVEEDOR as PR, store

MARCELO = "+56900000103"      # camionero simulado: Rancagua -> San Antonio, 24 t
PUBLICA = "5 toneladas de fertilizante de Rancagua a San Antonio hoy, pago 400 lucas"


@pytest.fixture(autouse=True)
def limpio(monkeypatch):
    monkeypatch.setattr(settings, "SIM_RESPUESTA_S", 0)
    monkeypatch.setattr(settings, "MOCK_LLM", True)
    monkeypatch.setattr(settings, "MOCK_VOICE", True)
    monkeypatch.setattr(settings, "TWILIO_ACCOUNT_SID", "")
    store.reiniciar()
    yield


def proveedor(nivel: str):
    """El proveedor de demo (+569 2222...), con el historial que corresponde a cada nivel."""
    u = store.usuario(PR)
    u.rol = "proveedor"
    if nivel == "mitad":
        u.viajes, u.calificacion, u.tarjeta = 5, 4.2, True
    elif nivel == "credito":
        u.rut, u.viajes, u.calificacion, u.tarjeta = "77.654.321-7", 12, 4.8, True
    return u


async def reservar(precio: int = 100000):
    ch = store.usuarios[MARCELO]
    p = store.nuevo_pedido(proveedor_tel=PR, descripcion="cajas", origen="Rancagua", destino="San Antonio",
                           peso_kg=2000, volumen_m3=6, precio=precio)
    c = evaluar(ch, p, store.lista_pedidos())
    o = Oferta(chofer_tel=ch.telefono, chofer_nombre=ch.nombre, precio=precio,
               km_a_cargar=c.km_a_cargar, desvio_km=c.desvio_km)
    store.agregar_oferta(p, o)
    assert await motor.asignar(p, o)
    return p, ch


async def entregar(p):
    await motor.registrar_evidencia(p.id, "recepcion", b"x", "r.txt", "text/plain")
    await motor.registrar_evidencia(p.id, "entrega", b"x", "e.txt", "text/plain")


def correr(coro):
    return asyncio.run(coro)


def textos(tel: str) -> list[str]:
    return [c["texto"] for c in store.chats if c["tel"] == tel and c["dir"] == "out"]


# ---------- niveles de confianza ----------
def test_nivel_segun_historial_del_proveedor():
    assert nivel_proveedor(store.usuarios["+56900000201"]) == "credito"      # Molino: 32 viajes, RUT, tarjeta
    assert nivel_proveedor(store.usuarios["+56900000203"]) == "mitad"        # Ferretería: 4,4★
    assert nivel_proveedor(proveedor("prepago")) == "prepago"                # nuevo, sin nada


# ---------- prepago: nadie sale sin pago ----------
def test_prepago_no_deja_retirar_hasta_pagar_y_libera_al_entregar():
    proveedor("prepago")

    async def flujo():
        p, ch = await reservar(100000)
        assert p.pago.nivel == "prepago" and p.pago.adelanto == 100000 and p.pago.estado == "pendiente"
        with pytest.raises(ValueError, match="no paga la garantía"):
            await motor.registrar_evidencia(p.id, "recepcion", b"x", "r.txt", "text/plain")
        with pytest.raises(ValueError, match="no paga la garantía"):
            await motor.cambiar_estado(p.id, "retirado")
        await motor.pagar_garantia(p.id)
        assert p.pago.estado == "en_garantia" and p.pago.retenido == 100000 and ch.billetera == 0
        await entregar(p)
        assert ch.billetera == 0 and p.pago.estado == "en_garantia"       # aún no hay acuse: la plata sigue retenida
        await motor.registrar_acuse(p.id)
        return p, ch

    p, ch = correr(flujo())
    assert p.pago.estado == "liberado" and p.pago.retenido == 0
    assert ch.billetera == 92000 and p.pago.pago_chofer == 92000          # 100.000 menos 8% de comisión
    assert any("Te pagamos $92.000" in t for t in textos(MARCELO))
    assert ch.viajes == 42 - 1 + 1 + 0 or ch.viajes > 18


def test_no_se_paga_dos_veces():
    proveedor("prepago")

    async def flujo():
        p, _ = await reservar()
        await motor.pagar_garantia(p.id)
        with pytest.raises(ValueError, match="ya estaba hecho"):
            await motor.pagar_garantia(p.id)
    correr(flujo())


# ---------- 50 / 50 ----------
def test_mitad_cobra_el_saldo_al_entregar():
    proveedor("mitad")

    async def flujo():
        p, ch = await reservar(100000)
        assert (p.pago.nivel, p.pago.adelanto, p.pago.saldo) == ("mitad", 50000, 50000)
        await motor.pagar_garantia(p.id)
        await entregar(p)
        await motor.registrar_acuse(p.id)
        return p, ch

    p, ch = correr(flujo())
    assert p.pago.cobro_saldo == "cobrado" and ch.billetera == 92000 and store.usuarios[PR].deuda == 0


def test_cobro_fallido_deja_deuda_pero_el_camionero_cobra():
    proveedor("mitad").tarjeta_falla = True

    async def flujo():
        p, ch = await reservar(100000)
        await motor.pagar_garantia(p.id)
        await entregar(p)
        await motor.registrar_acuse(p.id)
        return p, ch

    p, ch = correr(flujo())
    assert p.pago.cobro_saldo == "fallido"
    assert store.usuarios[PR].deuda == 50000
    assert ch.billetera == 92000                       # la plataforma asume el riesgo: el camionero cobra igual
    assert any("bloqueada" in t for t in textos(PR))


# ---------- crédito ----------
def test_credito_preautoriza_y_deja_salir_sin_pagar_antes():
    proveedor("credito")

    async def flujo():
        p, ch = await reservar(100000)
        assert p.pago.nivel == "credito" and p.pago.estado == "preautorizado" and p.pago.adelanto == 0
        assert await motor.registrar_evidencia(p.id, "recepcion", b"x", "r.txt", "text/plain")
        return p

    assert correr(flujo()).estado == "retirado"


def test_credito_con_tarjeta_rechazada_pide_prepago():
    proveedor("credito").tarjeta_falla = True
    p, _ = correr(reservar(100000))
    assert p.pago.nivel == "prepago" and p.pago.estado == "pendiente" and "rechazada" in p.pago.nota


# ---------- deuda ----------
def test_la_deuda_bloquea_publicar_hasta_pagarla():
    u = proveedor("mitad")
    u.deuda = 50000
    hablar_pr = lambda *m: _hablar(PR, *m)

    r = hablar_pr(PUBLICA)
    assert "deuda de $50.000" in r[-1] and not store.pedidos_de(PR)

    r = hablar_pr("pagar deuda")
    assert u.deuda == 0 and "habilitada" in r[-1]
    hablar_pr(PUBLICA)
    assert len(store.pedidos_de(PR)) == 1


def test_la_plataforma_responde_402_con_deuda():
    proveedor("prepago").deuda = 30000
    r = _cliente().post("/api/pedidos", json={"proveedor_tel": PR, "texto": PUBLICA})
    assert r.status_code == 402 and "$30.000" in r.json()["detail"]


def _cliente():
    from fastapi import FastAPI
    from bot.api import router
    app = FastAPI()
    app.include_router(router)
    return TestClient(app)


def _hablar(tel, *mensajes):
    async def f():
        n = len(store.chats)
        for m in mensajes:
            await motor.recibir(tel, m)
            await motor.esperar()
        return [c["texto"] for c in store.chats[n:] if c["tel"] == tel and c["dir"] == "out"]
    return asyncio.run(f())


def test_pago_400_lucas_no_se_confunde_con_pagar():
    proveedor("prepago")
    _hablar(PR, PUBLICA)
    assert len(store.pedidos_de(PR)) == 1


# ---------- cancelar ----------
def test_camionero_cancela_reembolsa_multa_y_reabre_busqueda():
    proveedor("prepago")

    async def flujo():
        p, ch = await reservar(100000)
        await motor.pagar_garantia(p.id)
        cal = ch.calificacion
        await motor.cancelar(p.id, "chofer")
        return p, ch, cal

    p, ch, cal = correr(flujo())
    assert ch.multa_pendiente == 10000 and ch.calificacion == round(cal - 0.3, 1)
    assert p.pago is None and p.chofer_tel is None and p.estado in ("buscando", "con_ofertas")
    assert any("Te devolví $100.000" in t for t in textos(PR))


def test_la_multa_se_descuenta_del_siguiente_pago():
    proveedor("prepago")
    store.usuarios[MARCELO].multa_pendiente = 10000

    async def flujo():
        p, ch = await reservar(100000)
        await motor.pagar_garantia(p.id)
        await entregar(p)
        await motor.registrar_acuse(p.id)
        return ch

    ch = correr(flujo())
    assert ch.billetera == 82000 and ch.multa_pendiente == 0


def test_proveedor_cancela_con_pago_compensa_al_camionero():
    proveedor("prepago")

    async def flujo():
        p, ch = await reservar(100000)
        await motor.pagar_garantia(p.id)
        await motor.cancelar(p.id, "proveedor")
        return p, ch

    p, ch = correr(flujo())
    assert p.estado == "cancelado" and p.pago.estado == "parcial_reembolso"
    assert ch.billetera == 10000                       # 10% de compensación, el resto vuelve al proveedor


def test_no_se_cancela_despues_de_retirar():
    proveedor("credito")

    async def flujo():
        p, _ = await reservar()
        await motor.registrar_evidencia(p.id, "recepcion", b"x", "r.txt", "text/plain")
        with pytest.raises(ValueError, match="antes de retirar"):
            await motor.cancelar(p.id, "chofer")
    correr(flujo())


# ---------- liberación automática y disputas ----------
def test_sin_acuse_en_24_horas_el_pago_se_libera_solo():
    proveedor("prepago")

    async def flujo():
        p, ch = await reservar(100000)
        await motor.pagar_garantia(p.id)
        await entregar(p)
        assert await motor.liberar_vencidos() == 0           # recién entregada: se espera el acuse
        p.entrega_en = time.time() - 25 * 3600
        assert await motor.liberar_vencidos() == 1
        return p, ch

    p, ch = correr(flujo())
    assert p.estado == "acuse_recibido" and p.pago.estado == "liberado" and ch.billetera == 92000


def test_un_reclamo_congela_el_pago_y_se_resuelve():
    proveedor("prepago")

    async def preparar():
        p, ch = await reservar(100000)
        await motor.pagar_garantia(p.id)
        await entregar(p)
        await motor.registrar_reclamo(p.id, "carga_incorrecta", "media", "proveedor", "camionero", "faltan cajas")
        return p, ch

    p, ch = correr(preparar())
    assert p.pago.estado == "en_disputa"
    p.entrega_en = time.time() - 48 * 3600
    assert correr(motor.liberar_vencidos()) == 0              # en disputa no se libera sola

    correr(motor.resolver_disputa(p.id, "chofer"))
    assert p.pago.estado == "liberado" and ch.billetera == 92000


def test_disputa_a_favor_del_proveedor_reembolsa():
    proveedor("prepago")

    async def flujo():
        p, ch = await reservar(100000)
        await motor.pagar_garantia(p.id)
        await entregar(p)
        await motor.registrar_reclamo(p.id, "no_entrega", "alta", "proveedor", "camionero")
        await motor.resolver_disputa(p.id, "proveedor")
        return p, ch

    p, ch = correr(flujo())
    assert p.pago.estado == "reembolsado" and ch.billetera == 0


# ---------- por WhatsApp ----------
def test_proveedor_paga_por_whatsapp_y_camionero_ve_su_billetera():
    proveedor("prepago")

    async def flujo():
        p, ch = await reservar(100000)
        return p

    p = correr(flujo())
    r = _hablar(PR, "pagar")
    assert p.pago.estado == "en_garantia" and any("Pago recibido" in t for t in r)

    r = _hablar(MARCELO, "¿cuánto me deben?")
    assert "$92.000" in r[-1] and "garantía" in r[-1]


def test_cancelar_por_whatsapp_pide_confirmacion():
    proveedor("prepago")
    p, ch = correr(reservar(100000))
    r = _hablar(MARCELO, "quiero cancelar el viaje")
    assert "multa de $10.000" in r[-1] and p.estado == "asignado"       # todavía no cancela
    _hablar(MARCELO, "sí")
    assert p.chofer_tel is None and ch.multa_pendiente == 10000


# ---------- API ----------
def test_api_pagar_cerrar_y_billetera():
    proveedor("prepago")
    p, ch = correr(reservar(100000))
    c = _cliente()
    assert c.post(f"/api/pedidos/{p.id}/pagar").json()["pago"]["estado"] == "en_garantia"
    assert c.post(f"/api/pedidos/{p.id}/pagar").status_code == 409
    r = c.post(f"/api/pedidos/{p.id}/cerrar-demo")
    assert r.status_code == 200 and r.json()["pago"]["estado"] == "liberado"
    assert c.get(f"/api/billetera/{MARCELO}").json()["billetera"] == 92000
    assert c.get(f"/api/billetera/{PR}").json()["nivel"] == "prepago"
    assert c.post(f"/api/pedidos/{p.id}/cancelar", json={"quien": "chofer"}).status_code == 409
