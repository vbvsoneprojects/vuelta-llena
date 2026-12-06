# Skill: flujo de carga (end-to-end)

## Problema que resuelve
Implementar y validar el flujo de carga de Vuelta Llena: registro de camión exacto → publicación → verificación de cabida → oferta → aceptación/negociación → confirmación → evidencia → acuse de recibo → trazabilidad y SLA → reclamo → métricas del camionero.

## Cuándo se activa
- Cuando se implemente o valide cualquier paso del flujo de carga.
- Cuando se agregue un nuevo campo (cajas, volumen exacto, evidencia).

## Entradas
- El flujo solicitado por Maxi.
- El estado real del bot (motor, consolidación, tarifas, canal).

## Salidas
- Reporte de pasos existentes vs pendientes.
- Cambios propuestos con archivo y línea.
- Marca de cada paso: real / simulado / pendiente.

## Límites
- No inventar pasos que no existen.
- No simular evidencia ni fechas.
- No afirmar legalidad sin fuente.
- **Validación de cabida exacta**: si el proveedor dice "x cajas", el bot debe saber el volumen y peso por caja. Si no, preguntar.
- **Desglose del gasto**: el mensaje al camionero debe incluir diésel, peajes, operación, tag y otros gastos.
- **Chat automático**: al confirmar, el bot debe crear el chat entre camionero y proveedor con mensaje inicial.
- **Evidencia**: fecha real del sistema, foto/audio guardada — nunca inventar.
- **Trazabilidad y SLA**: timestamps reales en cada paso (oferta → aceptación → recepción → entrega → acuse → pago). SLA de respuesta por paso — ver `maxi/skills/reclamos-y-sla-respuesta/SKILL.md`.
- **Reclamo**: si un actor reporta una incidencia, registrar reclamo estructurado con evidencia y escalar si el SLA se excede.
- **Métricas del camionero**: entregas, ganancias, horas trabajadas, tasa a tiempo — por ventana temporal. Ver `maxi/skills/metricas-camionero/SKILL.md`.

## Referencias
- `maxi/agentes/operador-flujo-carga/`
- `maxi/skills/reclamos-y-sla-respuesta/`
- `maxi/skills/metricas-camionero/`
- `maxi/desarrollo/validaciones-cabida.md`
- `maxi/desarrollo/reglas-negocio.md`
- `maxi/desarrollo/analisis-conexion-proveedor-camionero.md`
- `bot/motor.py`, `bot/consolidacion.py`, `bot/tarifas.py`, `bot/canal.py`
