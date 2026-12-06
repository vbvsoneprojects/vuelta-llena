# Skill: métricas del camionero

## Problema que resuelve
Mostrar las estadísticas del camionero por ventana temporal: entregas, ganancias, horas trabajadas, tasa a tiempo y tiempos de respuesta.

## Cuándo se activa
- Cuando el camionero pregunta "¿cuántos pedidos he entregado?", "¿cuánto he ganado?", "¿cuánto he trabajado?".
- Cuando el camionero pide un resumen de su actividad.

## Entradas
- Ventana temporal (hoy, 7 días, 30 días).
- Estado del camionero y sus pedidos (`store.lista_pedidos()`, `p.evidencias`, `p.acuse_en`, `p.precio_final`).

## Salidas
- Entregas en la ventana (estado = entregado o acuse_recibido).
- Ganancias en la ventana (suma de `precio_final`).
- Horas trabajadas (estimación: desde recepción hasta entrega).
- Tasa a tiempo (% de entregas a tiempo).
- Tiempos de respuesta (oferta → aceptación → entrega).
- Pendientes (agenda, incidencia, esperando acuse).

## Límites
- Nunca inventar métricas: si no hay datos, marcar como pendiente.
- Usar siempre fecha/hora real del sistema.
- Las ganancias son brutas (precio_final) — no descontar gastos a menos que el camionero lo pida.
- Las horas trabajadas son una estimación — marcar como estimado.
- Marcar siempre lo que es real vs estimado vs pendiente.

## Referencias
- `maxi/agentes/analista-metricas-camionero/`
- `maxi/desarrollo/analisis-conexion-proveedor-camionero.md`
- `bot/motor.py` (`_resumen_chofer`, `ocupacion`)
- `bot/modelos.py` (Pedido, Evidencia, acuse_en)
