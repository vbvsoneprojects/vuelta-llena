"""Datos del bot de WhatsApp: usuarios (camioneros y proveedores), camiones, pedidos y ofertas."""
import time
from typing import Literal, Optional

from pydantic import BaseModel, Field

Rol = Literal["chofer", "proveedor"]
TipoCamion = Literal["seco", "refrigerado", "cama_baja"]
EstadoPedido = Literal["planificando", "buscando", "con_ofertas", "asignado", "retirado",
                       "en_transito", "entregado", "acuse_recibido", "incidencia", "cancelado"]

ANCHO_DEFECTO_M = 2.5
ALTO_DEFECTO_M = 2.6


class Camion(BaseModel):
    tipo: TipoCamion = "seco"
    largo_m: Optional[float] = None
    ancho_m: Optional[float] = None
    alto_m: Optional[float] = None
    volumen_m3: Optional[float] = None       # si lo dice directo; si no, se calcula con las medidas
    capacidad_kg: Optional[int] = None
    patente: str = ""

    def volumen(self) -> Optional[float]:
        if self.volumen_m3:
            return self.volumen_m3
        if self.largo_m:
            return round(self.largo_m * (self.ancho_m or ANCHO_DEFECTO_M) * (self.alto_m or ALTO_DEFECTO_M), 1)
        return None

    def completo(self) -> bool:
        return bool(self.capacidad_kg and self.volumen())

    def faltantes(self) -> list[str]:
        f = []
        if not self.volumen():
            f.append("las medidas (largo, ancho y alto) o los metros cúbicos")
        if not self.capacidad_kg:
            f.append("cuánto peso puedes llevar")
        return f


class Usuario(BaseModel):
    telefono: str                            # E.164, por ejemplo +56912345678
    nombre: str = ""
    rol: Optional[Rol] = None
    verificado: bool = True                  # el número lo verificó WhatsApp al escribirnos
    simulado: bool = False                   # personaje de la demo (no se le manda WhatsApp real)
    camion: Optional[Camion] = None
    ubicacion: Optional[str] = None
    destino: Optional[str] = None
    fecha_vuelta: str = "hoy"
    hora_disponible: str = ""
    rut: str = ""
    calificacion: float = 0.0
    viajes: int = 0
    pendiente: Optional[dict] = None         # qué le preguntamos y qué respuesta esperamos
    prefiere_voz: bool = False
    tarifa: Optional["Tarifa"] = None        # cómo cobra el camionero; si no la dio, se estima por su camión
    # Pagos (simulados): billetera del camionero, deuda y tarjeta del proveedor
    billetera: int = 0                       # lo que la plataforma ya le pagó al camionero
    multa_pendiente: int = 0                 # multa por cancelar; se descuenta de sus próximos pagos
    deuda: int = 0                           # lo que el proveedor no pagó: mientras sea > 0 no puede publicar
    tarjeta: bool = False                    # tiene tarjeta guardada (permite crédito si tiene buen historial)
    tarjeta_falla: bool = False              # solo demo: simula que el cobro a la tarjeta es rechazado
    creado: float = Field(default_factory=time.time)


class Tarifa(BaseModel):
    """Lo que el camionero declaró que cobra. Con esto el bot cotiza al tiro, sin esperar su respuesta."""
    rendimiento_km_l: float = 2.8            # km por litro de diésel
    margen_pct: float = 25                   # ganancia sobre el costo
    minimo_clp: int = 80000                  # no sale por menos de esto


class Oferta(BaseModel):
    chofer_tel: str
    chofer_nombre: str
    precio: int
    km_a_cargar: float = 0
    desvio_km: float = 0
    estado: Literal["pendiente", "aceptada", "rechazada"] = "pendiente"
    desglose: Optional[dict] = None          # de dónde sale el precio (km, litros, diésel, peajes...)
    ts: float = Field(default_factory=time.time)


class Evidencia(BaseModel):
    """Registro verificable de recepción o entrega."""
    id: str
    pedido_id: str
    tipo: Literal["recepcion", "entrega"]
    creada_en: str
    nombre: str
    ruta: str
    mime: str = "application/octet-stream"
    tamano: int = 0
    sha256: str = ""


class Detalle(BaseModel):
    """Campos de la solicitud de transporte profesional (formulario de la plataforma)."""
    direccion_retiro: str = ""
    direccion_entrega: str = ""
    fecha_retiro: str = ""                   # AAAA-MM-DD
    hora_desde: str = ""
    hora_hasta: str = ""
    fecha_entrega: str = ""                  # fecha límite de entrega
    embalaje: str = ""                       # pallets, cajas, sacos, granel, maquinaria...
    bultos: Optional[int] = None
    apilable: bool = True
    fragil: bool = False
    peligrosa: bool = False
    clase_onu: str = ""
    temperatura: str = ""                    # rango, si requiere frío
    carga_descarga: str = ""                 # quién carga y descarga, si se necesita grúa o ayudante
    forma_pago: str = ""
    valor_declarado: Optional[int] = None
    seguro: bool = False
    factura: bool = True                     # necesita factura y guía de despacho
    empresa: str = ""
    rut: str = ""
    contacto_nombre: str = ""
    contacto_tel: str = ""
    notas: str = ""


NivelPago = Literal["prepago", "mitad", "credito"]
EstadoPago = Literal["pendiente", "preautorizado", "en_garantia", "en_disputa", "liberado", "reembolsado",
                     "parcial_reembolso"]


class Pago(BaseModel):
    """Pago en garantía de un viaje: la plata queda retenida y se libera al camionero cuando la carga llega."""
    nivel: NivelPago
    total: int
    comision: int
    adelanto: int                            # lo que el proveedor paga al reservar (0 si es crédito)
    saldo: int                               # lo que se cobra al entregar
    estado: EstadoPago = "pendiente"
    retenido: int = 0                        # plata del proveedor que está en garantía
    cobro_saldo: Literal["pendiente", "cobrado", "fallido", "na"] = "pendiente"
    pago_chofer: int = 0                     # neto que recibió el camionero
    pagado_en: Optional[float] = None
    liberado_en: Optional[float] = None
    nota: str = ""

    def listo_para_salir(self) -> bool:
        """El camionero puede retirar solo si el pago está garantizado."""
        return self.estado in ("preautorizado", "en_garantia") and self.retenido >= self.adelanto


class Pedido(BaseModel):
    id: str
    proveedor_tel: str
    proveedor_nombre: str
    descripcion: str = "carga general"
    origen: str
    destino: str
    peso_kg: int
    volumen_m3: Optional[float] = None
    pallets: Optional[int] = None
    requiere_frio: bool = False
    precio: Optional[int] = None             # lo que ofrece el proveedor (None = a convenir)
    fecha: str = "hoy"
    estado: EstadoPedido = "buscando"
    ofertas: list[Oferta] = Field(default_factory=list)
    chofer_tel: Optional[str] = None
    precio_final: Optional[int] = None
    fuente: str = "WhatsApp"                 # WhatsApp, Plataforma o una bolsa externa agregada
    avisados: list[str] = []                 # choferes a los que ya les avisamos
    creado: float = Field(default_factory=time.time)
    primera_oferta_s: Optional[float] = None # cuánto tardó en llegar la primera oferta
    tipo_camion_req: Optional[TipoCamion] = None   # None = cualquiera
    exclusivo: bool = False                  # camión completo, no se comparte con otras cargas
    detalle: Detalle = Field(default_factory=Detalle)
    reserva_anticipada: bool = False
    hora_retiro: Optional[str] = None
    hora_entrega: Optional[str] = None
    km_vacios_antes_estimados: Optional[float] = None
    km_vacios_despues_estimados: Optional[float] = None
    km_evitados_estimados: Optional[float] = None
    evidencias: list[Evidencia] = Field(default_factory=list)
    acuse_en: Optional[str] = None
    incidencia: Optional[str] = None
    actualizado: float = Field(default_factory=time.time)
    # Trazabilidad: timestamps de respuesta por actor
    oferta_en: Optional[float] = None          # cuándo se envió la oferta
    aceptacion_en: Optional[float] = None      # cuándo el camionero aceptó
    recepcion_en: Optional[float] = None       # cuándo el camionero confirmó recepción
    entrega_en: Optional[float] = None         # cuándo el camionero confirmó entrega
    pago_en: Optional[float] = None            # cuándo el proveedor pagó
    pago: Optional[Pago] = None

    def abierto(self) -> bool:
        return self.estado in ("planificando", "buscando", "con_ofertas")

    def ofertas_ordenadas(self) -> list[Oferta]:
        """Ofertas vigentes de la más barata a la más cara. La numeración que ve el proveedor sale de aquí."""
        return sorted((o for o in self.ofertas if o.estado == "pendiente"), key=lambda o: o.precio)

    def sla_expirado(self, paso: str) -> bool:
        """¿El paso excedió su SLA?"""
        import time as _time
        ahora = _time.time()
        if paso == "oferta" and self.oferta_en:
            return (ahora - self.oferta_en) > 7200   # 2 horas
        if paso == "recepcion" and self.recepcion_en:
            return (ahora - self.recepcion_en) > 14400  # 4 horas
        if paso == "acuse" and self.entrega_en:
            return (ahora - self.entrega_en) > 86400   # 24 horas
        return False


Usuario.model_rebuild()


class Interpretacion(BaseModel):
    """Lo que el NLU entiende de un mensaje. Todos los campos son opcionales."""
    intencion: Literal["saludo", "rol", "camion", "ubicacion", "buscar", "mis_pedidos", "elegir", "afirmar",
                       "negar", "buscar_mas", "publicar", "rut", "ayuda", "otro"] = "otro"
    rol: Optional[Rol] = None
    ubicacion: Optional[str] = None
    destino: Optional[str] = None
    origen: Optional[str] = None
    camion: Optional[Camion] = None
    peso_kg: Optional[int] = None
    volumen_m3: Optional[float] = None
    pallets: Optional[int] = None
    precio: Optional[int] = None
    fecha: Optional[str] = None
    descripcion: Optional[str] = None
    requiere_frio: bool = False
    elecciones: list[int] = Field(default_factory=list)  # índices 1..n que eligió; [0] = todas
    afirmacion: Optional[bool] = None
    rut: Optional[str] = None
