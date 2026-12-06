# Skill: evidencia de recepción y entrega

## Problema que resuelve
Capturar, guardar y enviar la evidencia de recepción y entrega de carga (fecha, foto/audio) al proveedor.

## Cuándo se activa
- Cuando un camionero recibe una carga (recepción).
- Cuando un camionero llega con la carga (entrega).

## Entradas
- Mensaje del camionero (audio/texto) con evidencia.
- Estado del pedido (carga, camionero, proveedor, ruta).

## Salidas
- Registro de evidencia: fecha/hora, tipo, contenido, carga, ruta, camionero, proveedor.
- Envío ordenado al proveedor (chat de WhatsApp): fecha, evidencia, carga, ruta, camionero, proveedor.
- Acuse de recibo del proveedor.

## Límites
- Nunca inventar evidencia ni fechas.
- La fecha/hora es real del sistema, no del mensaje.
- Si la evidencia no se puede capturar, marcarlo como pendiente.
- **Almacenamiento**: la evidencia debe guardarse con todos los datos (fecha, tipo, contenido, carga, ruta, camionero, proveedor).
- **Envío**: el bot envía al proveedor en orden — nunca simular el envío.

## Referencias
- `maxi/agentes/captura-evidencia/`
- `maxi/desarrollo/reglas-negocio.md`
- `bot/canal.py` (envío de mensajes)
