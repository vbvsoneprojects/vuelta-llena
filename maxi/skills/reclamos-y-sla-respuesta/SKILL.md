# Skill: reclamos y SLA de respuesta

## Problema que resuelve
Registrar, clasificar y hacer cumplir los reclamos (incidencias) entre proveedor y camionero, con SLA de respuesta por paso del flujo y escalación si se excede.

## Cuándo se activa
- Cuando un actor reporta una incidencia (pago tarde, carga incorrecta, no entrega, atraso, no responde).
- Cuando un paso del flujo excede su SLA.
- Cuando un reclamo debe escalarse o cerrarse.

## Entradas
- Mensaje del actor con la incidencia.
- Estado del pedido (carga, camionero, proveedor, ruta, evidencia, SLA).
- Timestamps reales del flujo (oferta → aceptación → recepción → entrega → acuse → pago).

## Salidas
- Reclamo estructurado: razón, severidad, evidencia, actor, pedido, SLA, escalación.
- Confirmación de registro.
- Escalación si el SLA se excede.
- Cierre del reclamo con resolución.

## SLA de respuesta (propuesta — pendiente de confirmación de Maxi)
| Paso | SLA | Actor que responde |
|------|-----|-------------------|
| Proveedor acepta oferta | 2 horas | Proveedor |
| Camionero confirma recepción | 4 horas | Camionero |
| Camionero entrega + evidencia | fecha/hora real | Camionero |
| Proveedor acusa recibo | 24 horas | Proveedor |
| Proveedor responde a reclamo | 48 horas | Proveedor |
| Proveedor paga | 30 días | Proveedor |

## Límites
- Nunca inventar evidencia ni fechas.
- La evidencia es el backbone: sin evidencia, marcar como pendiente — no simular.
- El reclamo es estructurado, no un string libre.
- Si el SLA se excede, escalar — nunca esperar indefinidamente.
- Marcar siempre lo que es real vs simulado vs pendiente.

## Referencias
- `maxi/agentes/operador-reclamos-y-sla-respuesta/`
- `maxi/desarrollo/analisis-conexion-proveedor-camionero.md`
- `bot/modelos.py` (Pedido, Evidencia, incidencia, acuse_en)
- `bot/evidencia.py` (evidencia con fecha real + hash)
