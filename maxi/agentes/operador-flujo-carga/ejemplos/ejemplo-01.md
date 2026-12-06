# Ejemplo 1: carga de zapatillas — flujo completo

## Escenario
- Camionero 1 (demo): registra camión seco 13,6 m, 28.000 kg, ~90 m³.
- Proveedor 1 (demo): publica 1.000 cajas de zapatillas, 4,5 m³, 6.000 kg, Rancagua → San Antonio, $1.000.000.

## Pasos esperados
1. El camionero habla: "tengo 13,6 metros, 2,5 de ancho, 2,6 de alto, 28 toneladas".
2. El bot registra el camión (volumen exacto: 13,6 × 2,5 × 2,6 = 88,6 m³, peso 28.000 kg).
3. El proveedor publica: "1.000 cajas de zapatillas, 6 toneladas, Rancagua a San Antonio, pago 1 millón".
4. El bot verifica: 6.000 kg ≤ 28.000 kg ✓, 4,5 m³ ≤ 88,6 m³ ✓, ruta ✓.
5. El bot envía la oferta al camionero con desglose de gasto del viaje.
6. Camionero dice "acepto".
7. El bot notifica al proveedor quién aceptó; camionero recibe confirmación; se crea el chat automático.
8. Camionero recibe la carga (evidencia + fecha guardadas).
9. Bot envía evidencia al proveedor.
10. Camionero llega con la carga (evidencia de entrega).
11. Proveedor acusa recibo.

## Estado
Pendiente de implementación — ver `maxi/desarrollo/flujo-carga.md`.
