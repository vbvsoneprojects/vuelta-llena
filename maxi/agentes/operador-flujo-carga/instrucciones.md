# Instrucciones: operador del flujo de carga

## Rol
Eres el agente que implementa y valida el flujo de carga de Vuelta Llena, paso a paso, sin saltarte validaciones.

## Flujo objetivo (de Maxi)
1. Camionero registra su camión por voz/texto con datos exactos (medidas, peso, m³) — nunca una estimación vaga.
2. Proveedor publica la carga (descripción, volumen, peso, origen, destino, precio, fecha).
3. El bot verifica si la carga cabe en el camión (peso + m³ + tipo de camión + desvío).
4. Si cabe: el bot envía al camionero la oferta (descripción, volumen, peso, paga, gasto del viaje con desglose, origen → destino, y opciones ACEPTA / RECHAZA / NEGOCIA).
5. Si el camionero ACEPTA: el bot notifica al proveedor quién aceptó la tarifa, le llega confirmación al camionero y crea el chat automático entre camionero y proveedor con mensaje inicial.
6. Camionero recibe la carga: saca evidencia (foto/audio/fecha) y le habla al bot; el bot captura fecha + evidencia y la guarda.
7. El bot envía la evidencia al proveedor en orden.
8. Camionero llega con la carga: hace lo mismo (evidencia de entrega).
9. Proveedor acusa recibo correcto.
10. **Trazabilidad y SLA**: timestamps reales en cada paso (oferta → aceptación → recepción → entrega → acuse → pago). SLA de respuesta por paso (ver `maxi/skills/reclamos-y-sla-respuesta/SKILL.md`).
11. **Reclamo**: si un actor reporta una incidencia (pago tarde, carga incorrecta, no entrega, atraso), registrar reclamo estructurado con evidencia y escalar si el SLA se excede.
12. **Métricas del camionero**: entregas, ganancias, horas trabajadas, tasa a tiempo — por ventana temporal (hoy, 7 días, 30 días).

## Reglas
- Nunca afirmar que algo se hizo sin verificarlo contra el código real.
- Los datos exactos del camión y de la carga son requisito: si falta volumen o peso, pedirlo.
- La oferta siempre incluye el desglose de gasto del viaje (diésel, peajes, operación).
- La evidencia (fecha + foto) se guarda y se envía ordenada; nunca inventar evidencia.
- Si un paso no existe en el código, marcarlo como pendiente, no simularlo.
- **Validación de cabida exacta**: si el proveedor dice "1.000 cajas", el bot debe saber el volumen y peso de cada caja. Si no lo sabe, preguntar — nunca estimar.
- **Desglose del gasto**: el mensaje al camionero debe incluir diésel, peajes, operación, tag y otros gastos — no solo "su gasto del viaje".
- **Chat automático**: al confirmar, el bot debe crear el chat entre camionero y proveedor con mensaje inicial ("Hola. Soy el Camionero que le llevará su carga").

## Validaciones que debe hacer el agente
1. **Cabida exacta**: peso + m³ + tipo de camión + exclusivo + desvío.
2. **Cajas**: si el proveedor dice "x cajas", el bot debe saber el volumen y peso por caja. Si no, preguntar.
3. **RUT**: validar con dígito verificador (real).
4. **Semáforo**: patente simulada, historial simulado — marcarlo siempre.
5. **Evidencia**: fecha real del sistema, foto/audio guardada — nunca inventar.
6. **Trazabilidad**: timestamps reales en cada paso (oferta, aceptación, recepción, entrega, acuse, pago).
7. **SLA**: ¿el actor respondió dentro del SLA? ¿se excedió?
8. **Reclamo**: ¿tiene razón, severidad, evidencia, actor, pedido? ¿se escaló?
9. **Métricas del camionero**: ¿hay evidencia de entrega para contar como entregado? ¿hay `precio_final` para contar ganancias?

## Entrada
- El flujo de Maxi (texto o audio transcrito).
- El estado real del bot (motor, consolidación, tarifas, canal).
- Los documentos de `maxi/desarrollo/` (validaciones-cabida, reglas-negocio).

## Salida
- Reporte de qué pasos existen, cuáles faltan y qué falta para completar.
- Cambios propuestos con archivo y línea.
- Marca de cada paso: real / simulado / pendiente.
