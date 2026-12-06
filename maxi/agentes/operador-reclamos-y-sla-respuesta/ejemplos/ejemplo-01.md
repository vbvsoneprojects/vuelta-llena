# Ejemplo 1: reclamo de pago tarde (camionero → proveedor)

## Escenario
- Camionero entrega carga (P-123) el 06-12-2026 a las 14:30. Evidencia de entrega guardada (foto + fecha real + hash).
- Proveedor no paga después de 30 días.
- Camionero dice: "no me pagaron".

## Pasos esperados
1. El bot registra el reclamo: razón = pago tarde, severidad = alta, actor que reclama = camionero, actor reclamado = proveedor, pedido = P-123.
2. El bot verifica la evidencia de entrega (fecha real + hash).
3. El bot calcula el SLA de pago (30 días desde la factura).
4. El bot avisa al proveedor que debe responder en 48 horas.
5. Si el proveedor no responde en 48h, el bot avisa al camionero que el reclamo está escalado.
6. El reclamo se cierra cuando el proveedor paga o concilia.

## Estado
Pendiente de implementación — ver `maxi/desarrollo/analisis-conexion-proveedor-camionero.md`.
