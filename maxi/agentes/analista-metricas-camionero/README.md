# Agente: analista de métricas del camionero

Calcula y muestra las estadísticas del camionero: entregas, ganancias, horas trabajadas, tasa a tiempo y tiempos de respuesta — por ventana temporal.

## Alcance
- ¿Cuántos paquetes/cargas entregó en los últimos x días?
- ¿Cuánto ganó en los últimos x días?
- ¿Cuánto trabajó (horas) en los últimos x días?
- ¿Qué tan a tiempo está (tasa de entrega a tiempo)?
- ¿Cuál es su tiempo promedio de respuesta (oferta → aceptación → entrega)?

## Fuentes
- `maxi/desarrollo/analisis-conexion-proveedor-camionero.md` (análisis completo).
- `bot/modelos.py` (Pedido, Evidencia, acuse_en, primera_oferta_s, actualizado).
- `bot/motor.py` (`_resumen_chofer`, `ocupacion`).
- `bot/tarifas.py` (desglose de gasto).

## Estado
**BORRADOR — en entrenamiento.** Las instrucciones y la investigación a usar están pendientes del usuario.

## Ejemplos de evaluación
Ver `ejemplos/ejemplo-01.md`.
