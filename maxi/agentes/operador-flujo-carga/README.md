# Agente: operador del flujo de carga

Implementa y valida el flujo de punta a punta del despachador (registro de camión exacto → publicación de carga → verificación de cabida → oferta → aceptación/negociación → confirmación → evidencia de recepción y entrega → acuse de recibo).

## Alcance
- Camionero: registro exacto de camión (medidas, peso, m³) por voz o texto.
- Proveedor: publicación de carga con datos exactos.
- Bot: verificación de cabida, oferta con desglose, aceptación/rechazo/negociación, confirmación con chat automático entre camionero y proveedor.
- Evidencia: recepción y entrega con fecha + evidencia guardada y enviada al proveedor.

## Fuentes
- Código: `bot/motor.py`, `bot/nlu.py`, `bot/consolidacion.py`, `bot/tarifas.py`, `bot/confianza.py`, `bot/canal.py`, `bot/store.py`.
- Investigación: `investigacion/06-concepto-v2.md`, `investigacion/00-SINTESIS.md`.
- Flujo solicitado por Maxi: ver `maxi/desarrollo/flujo-carga.md` (pendientes marcados).

## Estado
**BORRADOR — en entrenamiento.** Las instrucciones y la investigación a usar están pendientes del usuario. No marcar como completo hasta que Maxi confirme.

## Ejemplos de evaluación
Ver `ejemplos/ejemplo-01.md`.
