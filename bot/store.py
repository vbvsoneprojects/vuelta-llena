"""Estado en memoria del bot, con datos de demo. Todos los nombres, empresas, RUT, patentes y teléfonos son
ficticios (los teléfonos +56 9 0000 xxxx no existen)."""
import time

from bot.modelos import Camion, Oferta, Pedido, Usuario

DEMO_CHOFER = "+56911111111"       # celular de demo del camionero en el simulador
DEMO_PROVEEDOR = "+56922222222"    # celular de demo del proveedor en el simulador


def _chofer(tel, nombre, ubic, dest, tipo, largo, kg, patente, viajes, cal) -> Usuario:
    return Usuario(telefono=tel, nombre=nombre, rol="chofer", simulado=True, ubicacion=ubic, destino=dest,
                   camion=Camion(tipo=tipo, largo_m=largo, ancho_m=2.5, alto_m=2.6, capacidad_kg=kg, patente=patente),
                   viajes=viajes, calificacion=cal)


def _proveedor(tel, nombre, rut, viajes, cal) -> Usuario:
    return Usuario(telefono=tel, nombre=nombre, rol="proveedor", simulado=True, rut=rut, viajes=viajes, calificacion=cal)


class Store:
    def __init__(self) -> None:
        self.reiniciar()

    def reiniciar(self) -> None:
        self.usuarios: dict[str, Usuario] = {}
        self.pedidos: dict[str, Pedido] = {}
        self.chats: list[dict] = []          # {tel, dir: in|out, texto, audio, ts}
        self._seq = 100
        for u in (
            _chofer("+56900000101", "Juan Pérez", "Chillán", "Santiago", "seco", 13.6, 28000, "JPKX-21", 41, 4.8),
            _chofer("+56900000102", "Rosa Muñoz", "Talca", "San Antonio", "refrigerado", 13.6, 26000, "RMFR-07", 27, 4.9),
            _chofer("+56900000103", "Marcelo Díaz", "Rancagua", "San Antonio", "seco", 12.0, 24000, "MDTR-55", 18, 4.6),
            _chofer("+56900000104", "Pedro Soto", "Machalí", "San Antonio", "seco", 7.0, 9000, "PSLV-33", 9, 4.5),
            _chofer("+56900000105", "Carla Rojas", "Santiago", "Concepción", "seco", 12.0, 22000, "CRSU-18", 33, 4.7),
            _proveedor("+56900000201", "Molino Los Aromos", "76.543.210-3", 32, 4.7),
            _proveedor("+56900000202", "Frutícola Valle Lindo", "77.123.456-9", 58, 4.8),
            _proveedor("+56900000203", "Ferretería El Roble", "78.901.234-2", 12, 4.4),
            _proveedor("+56900000204", "Viña Cerro Azul", "76.987.654-5", 21, 4.6),
        ):
            self.usuarios[u.telefono] = u
        for d in (
            ("+56900000201", "harina", "Chillán", "Santiago", 4000, 10, None, False, 380000, "WhatsApp"),
            ("+56900000203", "materiales de construcción", "Linares", "Santiago", 8000, 22, None, False, 450000,
             "Bolsa externa A (agregada, simulada)"),
            ("+56900000204", "vino embotellado", "Curicó", "Santiago", 3500, 9, 6, False, 300000, "WhatsApp"),
            ("+56900000201", "afrecho", "Chillán", "Rancagua", 6000, 18, None, False, 330000,
             "Bolsa externa B (agregada, simulada)"),
            ("+56900000202", "cerezas", "Talca", "San Antonio", 6000, 20, 16, True, 520000, "WhatsApp"),
            ("+56900000203", "fierro", "Santiago", "Concepción", 30000, 30, None, False, 900000, "Plataforma"),
        ):
            self.nuevo_pedido(proveedor_tel=d[0], descripcion=d[1], origen=d[2], destino=d[3], peso_kg=d[4],
                              volumen_m3=d[5], pallets=d[6], requiere_frio=d[7], precio=d[8], fuente=d[9])

    # ---------- usuarios ----------
    def usuario(self, tel: str, nombre: str = "") -> Usuario:
        if tel not in self.usuarios:
            self.usuarios[tel] = Usuario(telefono=tel, nombre=nombre or f"Usuario {tel[-4:]}")
        u = self.usuarios[tel]
        if nombre and u.nombre.startswith("Usuario "):
            u.nombre = nombre
        return u

    def choferes(self) -> list[Usuario]:
        return [u for u in self.usuarios.values() if u.rol == "chofer"]

    # ---------- pedidos ----------
    def nuevo_pedido(self, proveedor_tel: str, **datos) -> Pedido:
        self._seq += 1
        prov = self.usuarios.get(proveedor_tel)
        p = Pedido(id=f"P-{self._seq}", proveedor_tel=proveedor_tel,
                   proveedor_nombre=prov.nombre if prov else proveedor_tel, **datos)
        self.pedidos[p.id] = p
        return p

    def lista_pedidos(self) -> list[Pedido]:
        return list(self.pedidos.values())

    def pedidos_de(self, proveedor_tel: str) -> list[Pedido]:
        return [p for p in self.pedidos.values() if p.proveedor_tel == proveedor_tel]

    def agregar_oferta(self, p: Pedido, oferta: Oferta) -> None:
        p.ofertas = [o for o in p.ofertas if o.chofer_tel != oferta.chofer_tel] + [oferta]
        if p.estado == "buscando":
            p.estado = "con_ofertas"
        if p.primera_oferta_s is None:
            p.primera_oferta_s = round(time.time() - p.creado, 1)

    def snapshot(self) -> dict:
        return {"usuarios": [u.model_dump() for u in self.usuarios.values()],
                "pedidos": [p.model_dump() for p in self.pedidos.values()],
                "chats": self.chats[-400:]}


store = Store()
