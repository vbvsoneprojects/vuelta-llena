# Agente: captura y entrega de evidencia

Captura la evidencia de recepción y entrega de carga (fecha, foto/audio), la guarda y la envía al proveedor.

## Alcance
- Recepción: camionero llega al lugar de la carga → saca evidencia → le habla al bot → el bot captura fecha + evidencia y la guarda.
- Entrega: camionero llega con la carga → mismo flujo → el bot envía la evidencia al proveedor.
- Acuse de recibo: proveedor confirma que recibió correctamente.

## Fuentes
- `bot/canal.py` (envío de mensajes), `bot/motor.py` (asignación y confirmación).
- Investigación del usuario sobre evidencia y legalidad.

## Estado
**BORRADOR — en entrenamiento.** Las instrucciones y la investigación a usar están pendientes del usuario.

## Ejemplos de evaluación
Ver `ejemplos/ejemplo-01.md`.
