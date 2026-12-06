# Agente: operador de reclamos y SLA de respuesta

Gestiona los reclamos (incidencias) entre proveedor y camionero: registra, clasifica, hace cumplir el SLA de respuesta y escalona.

## Alcance
- Reclamo camionero→proveedor: pago tarde, carga incorrecta/incompleta, sin evidencia, sin acuse de recibo.
- Reclamo proveedor→camionero: no entrega, daño, atraso, no responde.
- SLA de respuesta por paso del flujo (oferta, recepción, entrega, acuse, reclamo, pago).
- Escalación: si el SLA se excede, aviso al actor que esperó y marca de incidencia.

## Fuentes
- `maxi/desarrollo/analisis-conexion-proveedor-camionero.md` (análisis completo).
- `bot/modelos.py` (Pedido, Evidencia, incidencia, acuse_en, primera_oferta_s).
- `bot/evidencia.py` (evidencia con fecha real + hash).
- `bot/motor.py` (flujo: asignación, acuse, incidencia).
- `maxi/desarrollo/reglas-negocio.md`.

## Estado
**BORRADOR — en entrenamiento.** Las instrucciones y la investigación a usar están pendientes del usuario.

## Ejemplos de evaluación
Ver `ejemplos/ejemplo-01.md`.
