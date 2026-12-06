# Skill: flujo de carga (end-to-end)

## Problema que resuelve
Implementar y validar el flujo de carga de Vuelta Llena: registro de camión exacto → publicación → verificación de cabida → oferta → aceptación/negociación → confirmación → evidencia → acuse de recibo.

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

## Referencias
- `maxi/agentes/operador-flujo-carga/`
- `maxi/desarrollo/validaciones-cabida.md`
- `maxi/desarrollo/reglas-negocio.md`
- `bot/motor.py`, `bot/consolidacion.py`, `bot/tarifas.py`, `bot/canal.py`
