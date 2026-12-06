# Preguntas abiertas — Vuelta Llena / Maxi

**Propósito:** ir cerrando los temas que están en el aire. A medida que encontremos una respuesta, se anota aquí y el tema se cierra.

**Cómo usar este archivo:**
- Cada pregunta tiene un estado: 🟡 pendiente · ✅ respondida · ❌ descartada.
- Cuando se responda, se mueve a la sección "Cerradas" con la respuesta y la fuente.
- Si una pregunta se descarta, se marca como ❌ y se anota por qué.

---

## Flujo de carga (end-to-end)

| # | Pregunta | Estado |
|---|----------|--------|
| F1 | ¿Cómo debe ser el mensaje exacto al camionero? (formato, contenido, opciones ACEPTA / RECHAZA / NEGOCIA) | ✅ respondida |
| F2 | ¿Qué incluye el desglose del gasto del viaje? (diésel, peajes, operación, tag, otros gastos) | ✅ respondida |
| F3 | ¿Qué pasa si el camionero negocia (dice un precio)? ¿El bot acepta, contraoferta o rechaza? | ✅ respondida |
| F4 | ¿Cómo se crea el chat automático entre camionero y proveedor? ¿Qué mensaje inicial? | ✅ respondida |
| F5 | ¿Qué es la evidencia? (foto, audio, nota de voz) | ✅ respondida |
| F6 | ¿Cómo se captura la fecha/hora de la evidencia? (real del sistema) | ✅ respondida |
| F7 | ¿Cómo se almacena la evidencia? (dónde, formato) | ✅ respondida |
| F8 | ¿Cómo se envía la evidencia al proveedor? (formato, orden) | ✅ respondida |
| F9 | ¿Cómo acusa recibo el proveedor? (¿mensaje? ¿confirmación?) | ✅ respondida |

## Pago del flete

| # | Pregunta | Estado |
|---|----------|--------|
| P1 | ¿Cuándo paga el proveedor? (día, 30 días, factura) | ✅ respondida |
| P2 | ¿Cómo paga? (transferencia, factura, etc.) | ✅ respondida |
| P3 | ¿Qué pasa si el proveedor no paga? | ✅ respondida |
| P4 | ¿Anticipo o pago contra entrega? ¿Cuánto anticipo? | ✅ respondida |
| P5 | ¿Qué pasa si el camionero no se presenta? ¿Qué pasa si el proveedor no acusa? | ✅ respondida |
| P6 | ¿Interés moratorio por día de atraso? | ✅ respondida |
| P7 | ¿Quién retiene el anticipo? ¿El viaje se cierra sin pago? | ✅ respondida |

> Diseño completo en `maxi/desarrollo/pago-seguro.md` (2026-12-06).

## Negociación de tarifa

| # | Pregunta | Estado |
|---|----------|--------|
| N1 | ¿Se puede negociar la tarifa? (¿el camionero negocia con el proveedor? ¿el bot negocia? ¿solo sí/no?) | ✅ respondida |
| N2 | ¿Cómo se negocia? (¿precio fijo? ¿contraoferta? ¿bot negocia?) | ✅ respondida |
| N3 | ¿Quién fija el mínimo? (¿el camionero? ¿el bot? ¿el proveedor?) | ✅ respondida |

## Validaciones

| # | Pregunta | Estado |
|---|----------|--------|
| V1 | ¿Qué validaciones hacia el proveedor? (RUT, empresa, historial) | ✅ respondida |
| V2 | ¿Qué validaciones hacia el camionero? (patente, RUT, historial) | ✅ respondida |
| V3 | ¿Qué pasa con "Proveedor 1 hacia Proveedor 2"? (¿validación entre proveedores?) | ✅ respondida |
| V4 | ¿Qué validaciones de cabida exacta? (peso + m³ + tipo + exclusivo + desvío) | ✅ respondida |

## Cabida exacta y cajas

| # | Pregunta | Estado |
|---|----------|--------|
| C1 | ¿Cómo modela el bot las cajas? (volumen y peso por caja) | ✅ respondida |
| C2 | ¿El camionero declara cajas o el proveedor? | ✅ respondida |
| C3 | ¿Qué pasa si el proveedor dice "1.000 cajas" pero no dice peso ni volumen? | ✅ respondida |
| C4 | ¿Cómo se valida "exacto"? (¿medidas? ¿cajas? ¿total?) | ✅ respondida |

## Gremios: independiente vs grande

| # | Pregunta | Estado |
|---|----------|--------|
| G1 | ¿Gremio independiente o gremio grande? ¿Ambos? | ✅ respondida |
| G2 | ¿Qué pasa con gremios grandes? (empresas con flota propia y contratos) | ✅ respondida |
| G3 | ¿El bot debe rechazar cargas no autorizadas de empresas que solo trabajan con contratos? | ✅ respondida |
| G4 | ¿Qué es legal para gremios grandes? (contratos, autorización, evidencia legal) | ✅ respondida |

## Canal

| # | Pregunta | Estado |
|---|----------|--------|
| T1 | ¿En qué canal se hace el flujo? | ✅ respondida |

## Búsqueda inteligente

| # | Pregunta | Estado |
|---|----------|--------|
| S1 | ¿Cómo busca el bot? ¿Solo cargas que quepan en el camión? | ✅ respondida |
| S2 | ¿Qué preguntas hace el bot? (¿cabe? ¿es conveniente? ¿cuánto gano? ¿cuánto pierdo?) | ✅ respondida |
| S3 | ¿Qué considera el bot? (tiempo de traslado, tag, peajes, otros gastos, radio/área) | ✅ respondida |
| S4 | ¿Ambos deben ganar? (proveedor y camionero) | ✅ respondida |
| S5 | Si NO cabe: ¿el bot envía la oferta? | ✅ respondida |
| S6 | Si el camionero NO acepta: ¿qué pasa? | ✅ respondida |

## Reclamos y SLA de respuesta

| # | Pregunta | Estado |
|---|----------|--------|
| R1 | ¿Cómo registra el bot un reclamo? (razón, severidad, evidencia, SLA) | 🟡 pendiente |
| R2 | ¿Cuál es el SLA de respuesta por paso del flujo? (oferta, recepción, entrega, acuse, reclamo, pago) | 🟡 pendiente |
| R3 | ¿Qué pasa si un actor no responde dentro del SLA? | 🟡 pendiente |
| R4 | ¿El reclamo escala a un tercero (mediador) o se queda en el chat? | 🟡 pendiente |
| R5 | ¿Los SLA son configurables por proveedor o fijos? | 🟡 pendiente |
| R6 | ¿Cómo se prueba el reclamo? (evidencia + timestamps + hash) | 🟡 pendiente |

## Métricas del camionero

| # | Pregunta | Estado |
|---|----------|--------|
| M1 | ¿Qué métricas debe ver el camionero? (entregas, ganancias, horas, tasa a tiempo) | 🟡 pendiente |
| M2 | ¿Qué ventanas temporales (hoy, 7 días, 30 días)? | 🟡 pendiente |
| M3 | ¿Las ganancias son brutas o netas (descontando gastos)? | 🟡 pendiente |
| M4 | ¿Las horas trabajadas son estimación o real? | 🟡 pendiente |
| M5 | ¿El camionero puede ver métricas de otros camioneros (ranking)? | 🟡 pendiente |
| M6 | ¿Qué métricas debe ver el proveedor sobre el camionero? (tasa a tiempo, entregas, reclamos) | 🟡 pendiente |

## Cabos sueltos

| # | Pregunta | Estado |
|---|----------|--------|
| V1 | ¿Qué pasa si el camionero no responde? ¿Timeout? | 🟡 pendiente |
| V2 | ¿Qué pasa si el proveedor no responde? ¿Timeout? | 🟡 pendiente |
| V3 | ¿Qué pasa si el camionero da datos incorrectos? ¿Confirmación? | 🟡 pendiente |
| V4 | ¿Qué pasa si el proveedor da datos incorrectos? ¿Confirmación? | 🟡 pendiente |
| V5 | ¿Qué pasa si el bot falla? ¿Registro de error? | 🟡 pendiente |
| V6 | ¿Qué pasa si el camionero no está disponible? ¿Verificación? | 🟡 pendiente |
| V7 | ¿Qué pasa si el proveedor no recibe la evidencia? ¿Reintento? | 🟡 pendiente |
| V8 | ¿Qué pasa si el proveedor no confirma recibo? ¿Aviso al camionero? | 🟡 pendiente |

## Agenda y priorización

| # | Pregunta | Estado |
|---|----------|--------|
| A1 | ¿Cómo agrega el bot una carga a la agenda? | 🟡 pendiente |
| A2 | ¿Cómo prioriza el bot? ¿Por cercanía? ¿Por atraso? ¿Por ambos? | 🟡 pendiente |
| A3 | ¿Cómo calcula el bot cuántas entregas puede hacer el camionero hoy? | 🟡 pendiente |
| A4 | ¿Qué pasa si el camionero se atrasa? | 🟡 pendiente |
| A5 | ¿Qué pasa si el camionero no logra hacer la entrega? | 🟡 pendiente |
| A6 | ¿Cómo calcula el bot el tiempo de entrega? | 🟡 pendiente |
| A7 | ¿Qué pasa si el proveedor necesita más rapidez y está dispuesto a pagar más? | ✅ respondida |

## Evidencia y legalidad

| # | Pregunta | Estado |
|---|----------|--------|
| E1 | ¿Qué es legal con la evidencia? (almacenamiento, envío) | ✅ respondida |
| E2 | ¿Qué pasa si el camionero no saca evidencia? | ✅ respondida |
| E3 | ¿La evidencia es legal para almacenar y enviar? | ✅ respondida |

---

## Cerradas

*(A medida que se respondan, se mueven aquí con la respuesta y la fuente.)*

| # | Pregunta | Respuesta | Fuente | Fecha |
|---|----------|-----------|--------|-------|
| G1 | ¿Gremio independiente o gremio grande? ¿Ambos? | **Gremio independiente primero.** El producto actual es para camionero dueño de su camión. Gremios grandes después, con investigación legal. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| P1 | ¿Cuándo paga el proveedor? | **Depende de la modalidad:** en el piloto sin protección, 50% antes del retiro y saldo dentro de 24 horas desde la evidencia de entrega; en empresas con crédito, plazo explícito de hasta 30 días desde la factura. En el producto protegido, el 100% se reserva antes de aceptar y se libera según hitos. | `maxi/desarrollo/pago-seguro.md` + SII | 2026-12-06 |
| F5 | ¿Qué es la evidencia? | **Foto + fecha real.** El camionero saca una foto de la carga; el bot captura la fecha/hora real del sistema. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| F6 | ¿Cómo se captura la fecha/hora? | **Fecha/hora real del sistema**, no del mensaje. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| N1 | ¿Se puede negociar la tarifa? | **Sí, el camionero negocia con el proveedor.** El camionero puede decir un precio; el bot acepta o contraoferta. Es lo que hace el bot actual. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| F4 | ¿Cómo se crea el chat automático? | **El bot envía mensaje inicial al proveedor:** 'Hola. Soy el Camionero que le llevará su carga.' El chat se crea en Telegram (ahora) / WhatsApp (futuro). | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| F1 | ¿Cómo debe ser el mensaje al camionero? | **Todo:** descripción, volumen, peso, paga, desglose del gasto, origen → destino, fecha/hora, opciones ACEPTA / RECHAZA / NEGOCIA. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| F2 | ¿Qué incluye el desglose del gasto? | **Diésel, peajes, operación, tag, otros gastos.** Todo lo que el camionero gasta en el viaje. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| F7 | ¿Cómo se almacena la evidencia? | **SQLite + archivo local.** La evidencia se guarda en SQLite (fecha, tipo, contenido, carga, ruta) y el archivo se guarda localmente. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| F8 | ¿Cómo se envía la evidencia al proveedor? | **En orden: fecha, foto, carga, ruta, camionero, proveedor.** En Telegram (ahora) / WhatsApp (futuro). | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| F9 | ¿Cómo acusa recibo el proveedor? | **El proveedor confirma con 'sí' o 'recibo'.** El bot registra la confirmación. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| V1 | ¿Qué validaciones hacia el proveedor? | **Todo, pero breve y claro:** RUT (dígito verificador, real), empresa y historial (viajes, calificación, simulado), patente y semáforo de confianza (simulado). Mostrar todo de manera breve y clara — no tener que leer tanto. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| V2 | ¿Qué validaciones hacia el camionero? | **Todo, pero breve y claro:** patente y semáforo de confianza (simulado), RUT (dígito verificador, real), historial (viajes, calificación, simulado). Mostrar todo de manera breve y clara — no tener que leer tanto. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| V3 | ¿Proveedor 1 hacia Proveedor 2? | **No hay validación entre proveedores.** El bot valida al proveedor hacia el camionero y viceversa. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| V4 | ¿Qué validaciones de cabida exacta? | **Peso + m³ + tipo de camión + exclusivo + desvío.** Todo lo que hace el bot actual. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| C1 | ¿Cómo modela el bot las cajas? | **El proveedor dice volumen y peso totales.** El bot no modela cajas individualmente. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| C2 | ¿El camionero declara cajas o el proveedor? | **El proveedor declara el volumen y peso totales.** El camionero declara su camión (medidas, peso). | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| C3 | ¿Qué pasa si el proveedor dice "1.000 cajas" pero no dice peso ni volumen? | **El bot pregunta.** Nunca estima — pide volumen y peso totales. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| C4 | ¿Cómo se valida "exacto"? | **El proveedor dice volumen y peso totales.** El bot valida contra el camión del camionero. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| P2 | ¿Cómo paga? | **Transferencia bancaria en el piloto.** Para pago protegido se integrará un tercero de pagos habilitado; Vuelta Llena no custodiará fondos. | `maxi/desarrollo/pago-seguro.md` + Ley 21.521/CMF | 2026-12-06 |
| P3 | ¿Qué pasa si el proveedor no paga? | **El bot registra atraso, notifica, abre reclamo y bloquea nuevas cargas protegidas.** El viaje puede quedar entregado operativamente, pero no se muestra como financieramente cerrado. | `maxi/desarrollo/pago-seguro.md` | 2026-12-06 |
| T1 | ¿En qué canal se hace el flujo? | **Telegram para ahora** (demo/prueba). WhatsApp para el futuro — la verificación de WhatsApp Business se demora mucho. Dejar en claro que el futuro es WhatsApp solamente. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| E1 | ¿Qué es legal con la evidencia? | **Almacenamiento y envío son legales.** La evidencia (foto + fecha) se almacena y envía al proveedor. Es prueba de recepción y entrega. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| E3 | ¿La evidencia es legal para almacenar y enviar? | **Sí.** Almacenamiento y envío son legales. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| E2 | ¿Qué pasa si el camionero no saca evidencia? | **El bot avisa al proveedor.** El proveedor decide qué hacer. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| F3 | ¿Qué pasa si el camionero negocia? | **El bot acepta si es mayor que el mínimo.** Si es menor, contraoferta. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| N2 | ¿Cómo se negocia? | **Precio fijo + contraoferta.** El camionero dice un precio; el bot acepta si es mayor que el mínimo, contraoferta si es menor. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| N3 | ¿Quién fija el mínimo? | **El camionero.** El bot nunca baja de ese mínimo. Es lo que hace el bot actual. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| G2 | ¿Qué pasa con gremios grandes? | **No aplica.** El producto es para gremio independiente. Gremios grandes después, con investigación legal. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| G3 | ¿El bot rechaza cargas no autorizadas? | **No aplica.** El producto es para gremio independiente. No hay gremios grandes todavía. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| G4 | ¿Qué es legal para gremios grandes? | **No aplica.** El producto es para gremio independiente. Gremios grandes después, con investigación legal. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| S1 | ¿Cómo busca el bot? | **Solo cargas que quepan en el camión.** El bot siempre filtra por las medidas del camión. No busca ni encuentra carga que no cabe. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| S2 | ¿Qué preguntas hace el bot? | **¿Cabe? ¿Es conveniente? ¿Cuánto gano? ¿Cuánto pierdo?** Todas estas preguntas y más. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| S3 | ¿Qué considera el bot? | **Tiempo de traslado (días), tag, peajes, otros gastos, radio/área.** El bot debe entender el negocio. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| S4 | ¿Ambos deben ganar? | **Sí.** Proveedor y camionero deben ganar. El bot debe entender el negocio — ambos deben ser satisfechos. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| S5 | Si NO cabe: ¿el bot envía la oferta? | **No.** Si no cabe, simplemente no le llega la oferta al camionero. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| S6 | Si el camionero NO acepta: ¿qué pasa? | **FIN. Sigue en búsqueda de otras cargas.** | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| A7 | ¿Qué pasa si el proveedor necesita más rapidez y está dispuesto a pagar más? | **El bot debe priorizar esa carga.** El proveedor puede pagar más por más rapidez — el bot debe tener en cuenta la urgencia del proveedor y priorizar esa carga en la agenda. | Decisión de Maxi, 2026-12-06 | 2026-12-06 |
| P4 | ¿Anticipo o pago contra entrega? ¿Cuánto anticipo? | **Piloto:** anticipo directo del 50% antes del retiro y saldo dentro de 24 horas desde la evidencia de entrega. **Producto protegido:** reservar 100% con un tercero habilitado y liberar por hitos. El 50% mitiga riesgo, pero no garantiza el saldo. | `maxi/desarrollo/pago-seguro.md` | 2026-12-06 |
| P5 | ¿Qué pasa si el camionero no se presenta? ¿Qué pasa si el proveedor no acusa? | **No presentación:** incidencia, reembolso según las condiciones pactadas, reputación afectada y reasignación. **Sin acuse:** notificación bilateral, reclamo y pago en `liberación_pendiente`; no se libera ni se pierde automáticamente por silencio. | `maxi/desarrollo/pago-seguro.md` | 2026-12-06 |
| P6 | ¿Interés moratorio por día de atraso? | **No se fija un porcentaje inventado.** Se registra vencimiento, días de atraso y reclamo; cualquier interés debe quedar pactado y ser compatible con la normativa del país. | `maxi/desarrollo/pago-seguro.md` + SII | 2026-12-06 |
| P7 | ¿Quién retiene el anticipo? ¿El viaje se cierra sin pago? | **Vuelta Llena no retiene fondos.** En el piloto se registra transferencia directa; en producto, un tercero habilitado procesa/reserva. El viaje puede cerrarse como entregado, pero el pago queda abierto hasta `pagado`, `reembolsado` o `en_disputa`. | `maxi/desarrollo/pago-seguro.md` + Ley 21.521/CMF | 2026-12-06 |
