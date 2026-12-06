# Ejemplo 1: métricas del camionero — últimos 7 días

## Escenario
- Camionero pregunta: "¿cuántos pedidos he entregado esta semana?"
- Ventana: últimos 7 días.

## Pasos esperados
1. El bot filtra los pedidos del camionero con estado = entregado o acuse_recibido en los últimos 7 días.
2. Cuenta las entregas: ej. 12 entregas.
3. Suma `precio_final`: ej. $3.400.000.
4. Estima horas trabajadas: desde recepción hasta entrega, ej. ~28 horas.
5. Calcula tasa a tiempo: ej. 11/12 = 92%.
6. Calcula tiempo promedio de respuesta: ej. aceptación en 15 min, entrega en 2h.
7. Muestra los pendientes: 1 carga en agenda, 0 en incidencia, 1 esperando acuse.

## Estado
Pendiente de implementación — ver `maxi/desarrollo/analisis-conexion-proveedor-camionero.md`.
