# Análisis exhaustivo del estado — Vuelta Llena

**Fecha:** 2026-12-06
**Rama de trabajo:** `maxi`
**Proyecto:** Vuelta Llena — *Que el regreso rinda*

## 1. Veredicto

Vuelta Llena ya no es solo una idea: tiene un flujo demostrable de registro,
búsqueda, matching, negociación, agenda, estados operativos, evidencia y
acuse. La propuesta más sólida no es “una app que encuentra camiones”, porque
esa categoría ya existe. Es:

> **Un asistente de voz para el transportista independiente que convierte su
> regreso en una carga rentable, compatible y trazable.**

El alcance correcto para el jurado es un corredor concreto de carga general y
retorno. La arquitectura puede ser internacional, pero el primer despliegue
debe ser local, controlado y medible.

## 2. Qué existe hoy

### Landing

La landing ya comunica el problema del retorno vacío, presenta el concepto de
“Vuelta Anticipada”, explica registro → búsqueda → evaluación → negociación y
termina con llamada a probar el bot. También contiene señales de confianza:
RUT, patente, cabida, costos, evidencia y acuse.

Su debilidad no es de diseño, sino de concentración: hay más material del que
se puede narrar en cuatro minutos. Debe funcionar como apoyo visual, no como
guion para leer completo.

### Widget / asistente

El widget tiene una interacción defendible para la demo:

- frase de activación “Oye Vuelta Llena”;
- botón de voz y alternativa manual;
- respuesta de audio y confirmaciones Sí/No;
- entrada de texto y audio;
- enlace firmado asociado al camionero;
- consulta de estado y conexión con el flujo del agente.

El asistente coordina el proceso; no debe prometer que conduce, contrata,
asegura, paga o resuelve automáticamente cualquier incidente.

### Motor operativo

El repositorio tiene dos superficies que se complementan, pero todavía deben
consolidarse bajo un contrato común: el agente v1 (`app/agent.py`) y el motor
v2 (`bot/`). El v2 es el mejor candidato para el flujo que se muestra porque
modela pedido, oferta, evidencia, reclamo, agenda y estados.

Estados demostrables:

```text
planificando → buscando → con_ofertas → asignado → retirado
→ en_transito → entregado → acuse_recibido
```

Hay persistencia SQLite, evidencia con timestamp y SHA-256, restricciones de
peso/volumen/ruta, negociación y validaciones. La suite ejecutada con un
directorio temporal dentro del workspace quedó en **92 pruebas aprobadas**.

## 3. Evaluación contra la rúbrica

| Criterio | Peso | Diagnóstico | Qué mostrar |
|---|---:|---|---|
| Impacto | 35% | Fuerte | Menos retorno vacío, ingreso neto y menos coordinación por llamadas/grupos. |
| Creatividad | 25% | Buena si se acota | “Retorno primero” + voz + rentabilidad + evidencia, no un marketplace genérico. |
| Funcionalidad | 25% | Demostrable | Un flujo completo que termine en entrega, acuse y estado de pago visible. |
| Complejidad técnica | 15% | Sólida | NLU, audio, matching duro, negociación, persistencia, evidencia y estados. |

El mayor riesgo de puntuación no es técnico: es mostrar demasiadas promesas y
no cerrar el flujo. La demo debe ser una historia única, no un recorrido por
todo el repositorio.

## 4. Guion de cuatro minutos

| Tiempo | Mensaje | Acción |
|---:|---|---|
| 0:00–0:35 | Problema humano y económico | “El camión entrega y vuelve vacío.” Mostrar un solo dato y una ruta. |
| 0:35–1:00 | Solución | “Oye Vuelta Llena…”; el camionero declara ubicación, hora y regreso. |
| 1:00–2:20 | Funcionalidad | El agente filtra cabida/ruta, calcula costos, muestra ganancia y descarta una carga incompatible. |
| 2:20–3:10 | Confianza | Proveedor validado, negociación, aceptación bilateral, evidencia y acuse. |
| 3:10–3:40 | Pago | Mostrar `anticipo confirmado`, `compromiso de pago` o `protegido` sin confundirlos. |
| 3:40–4:00 | Diferencial y cierre | “No buscamos cualquier camión: llenamos el regreso que ya iba a hacer.” |

La landing debe respaldar esos seis momentos. No se debe leer el texto de las
secciones ni abrir varias rutas durante la presentación.

## 5. Pago: decisión cerrada

El 50% es efectivo como mitigación, no como garantía. La regla queda así:

- **Piloto sin PSP:** 50% antes del retiro y saldo dentro de 24 horas desde la
  evidencia de entrega; se llama “anticipo + compromiso de pago”.
- **Proveedor de alto riesgo:** 100% antes del retiro o la carga no se ofrece.
- **Producto protegido:** el 100% del flete se reserva con un tercero de pagos
  habilitado y se libera por hitos; Vuelta Llena no custodia dinero.
- **Empresa con crédito:** puede usar plazo explícito de hasta 30 días y,
  posteriormente, factoring; el camionero debe conocer y aceptar esa modalidad.

El pago tendrá estado propio, separado del viaje:

```text
por_reservar → reservado → liberación_pendiente → pagado
                         ↘ reembolsado / en_disputa / vencido
```

No se debe escribir “pago garantizado” en la landing o el widget hasta tener
procesador, términos, reversos, reembolsos, disputas y conciliación probados.
La Ley Fintec y la CMF hacen necesario revisar el rol del proveedor de pagos;
el iniciador de pagos no puede mantener los fondos del cliente. Ver
[`pago-seguro.md`](pago-seguro.md).

## 6. Cabos sueltos que sí afectan la presentación

### P0 — cerrar antes del pitch

1. Unificar el relato en un corredor, un tipo de carga y un perfil de usuario.
2. Etiquetar todo lo simulado: RUT/historial, mapas, ahorro, verificación,
   WhatsApp y pagos.
3. Hacer que el comprobante muestre modalidad y estado de pago, aunque sea una
   simulación explícita.
4. Tener un plan B si falla el micrófono: texto precargado y botón manual.
5. Separar “evidencia de entrega” de “garantía de pago”.
6. Mostrar tres métricas finales: asignación, kilómetros vacíos evitados y
   tiempo hasta la primera oferta.

### P1 — cerrar para el piloto

1. Autenticación con expiración y revocación del enlace firmado del widget.
2. Contrato común para Telegram, web y futuro WhatsApp.
3. Persistencia multiusuario, auditoría por evento y almacenamiento de objetos
   con control de acceso para evidencias.
4. Reglas completas para no presentación, atraso, daño, cancelación y disputa.
5. Proveedor de pagos y términos de reserva/reembolso.
6. Operador humano para excepciones.

### P2 — cerrar para escalar

1. Adaptadores por país para identidad tributaria, facturación, seguros,
   moneda, impuestos, peajes y documentos de traslado.
2. Organizaciones, roles y permisos para gremios empresariales.
3. Integraciones de TMS, ERP, GPS, mapas, facturación y pagos.
4. WhatsApp Business sujeto a cuenta, consentimiento y políticas del canal.
5. Piloto de 10–20 viajes antes de afirmar impacto real.

## 7. Qué no debe decir el pitch

- “Garantizamos todos los pagos” mientras no exista un tercero que reserve y
  libere fondos.
- “Funciona para todos los camioneros y todos los gremios” sin pilotos por
  corredor y tipo de carga.
- “Es la primera plataforma de cargas” o “no existe competencia”.
- “La IA decide sola”: el camionero confirma, el proveedor acepta y las
  excepciones pasan a revisión.
- “La evidencia demuestra que la carga llegó sin daños”: prueba un evento,
  no sustituye seguro ni inspección.
- “WhatsApp ya está listo” si la demo actual usa Telegram.

## 8. Conclusión para el jurado

La frase final debe ser concreta:

> **Vuelta Llena escucha al camionero, encuentra una carga que realmente cabe
> en su regreso, calcula si conviene, coordina con el proveedor y deja el viaje
> verificable.**

El proyecto es innovador por la combinación centrada en el retorno y el
transportista independiente, no por inventar un marketplace. La validación
definitiva será operacional: viajes reales, menos kilómetros vacíos, mayor
ingreso neto y menos días de espera para cobrar.

Referencias operativas y regulatorias:

- [SII — pago de facturas y plazo de 30 días](https://www.sii.cl/servicios_online/1039-1041.html)
- [Ley 21.521 — iniciación de pagos](https://www.leychile.cl/leychile/Navegar?idNorma=1187323&idParte=10393566)
- [CMF — registro de prestadores Fintec](https://www.cmfchile.cl/educa/621/w3-article-69966.html)
