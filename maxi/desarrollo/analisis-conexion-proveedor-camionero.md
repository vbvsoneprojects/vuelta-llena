# Análisis: conexión proveedor ↔ camionero

**Fecha:** 2026-12-06 | **Estado:** en entrenamiento — pendientes de verificación del usuario
**Alcance:** validaciones, cosas faltantes, cosas no tomadas en consideración, tiempos y respuesta entre actores, reclamos y estadísticas del camionero.

---

## 1. Objetivo

Entrenar los agentes y skills de `maxi/` para que la conexión proveedor ↔ camionero sea **trazable, verificable y con tiempos de respuesta claros**, y que el camionero tenga visibilidad de su trabajo (entregas, ganancias, horas). Esto es lo que hoy NO se está tomando en consideración.

---

## 2. Fuentes de conocimiento (verificadas hoy, 2026-12-06)

**Verificado (SERNAC, sernac.cl, 2026-12-06):**

- SERNAC recibió **~655.000 reclamos** en 2025 y **>250.000 consultas**.
- **Casi el 50%** de los reclamos fue resuelto de manera favorable.
- **Cinco mercados concentraron el 74%** de los reclamos: retail, mercado financiero, telecomunicaciones, servicios básicos y **transporte**.
- **Ley del Consumidor**: el consumidor puede reclamar dentro de **2 años**; la empresa debe responder en **hasta 18 días hábiles**; si el consumidor no está conforme, puede ir a **juzgado de policía local** (sin abogado) para multas e indemnizaciones.
- **4M+ consumidores compensados**, **>$30 mil millones** en compensaciones, **11 demandas colectivas**, **>1.000 demandas de interés general**, **~1.500 inspecciones**.
- Regiones: Biobío >47k, O'Higgins >28k, Antofagasta >22k, La Araucanía >22k, Metropolitana >12k.

**Verificado (Firecrawl, 2026-12-06):**

- **Paros de camioneros en Chile desde 1990**: 5 paros (1990-2004), 10 (2005-2014), 17 (2015-2026). Anuncios de paro: 2 (2000-2004), 13 (2020-2026).
- **Seguridad y combustibles** son los motivos más frecuentes: cada uno aparece en 10 de los 32 paros.
- **24 de 29 paros con fecha**: el diésel subió >2% en los 3 meses previos (mediana 10,2%).
- **Paro actual (Nov 2026)**: diésel +31,8% agosto-noviembre 2026, litro $1.559 (sobre bencina 93 a $1.529). Mayor variación en los 3 meses previos a un paro desde 1994.
- **4 querellas por Ley de Seguridad del Estado** (2014, 2022, 2024).
- **Paros más largos fueron locales**: forestales Constitución 2017 (46 días), frontera Perú 2016 (15 días), independientes San Antonio 2026 (10 días). Paros nacionales: 1 hora a 8 días.
- **Reintegro del impuesto al diésel** desde 2001 (dos cambios importantes tras movilizaciones: 80% en 2008, prórroga 2010).
- **Paro Nov 10, 2026**: 4.000+ camiones parados, cortes en Ruta 5 Norte/Sur y Ruta 68, CNTC y CNDC no adhieren, gobierno anunció $40/litro (en vez de $90) + proyecto de ley para tope de $20/litro por 90 días.
- **Impacto**: demoras, incertidumbre, costo por día de camión parado (~$380.000). Recomendación de Empliados: avisar hoy a cada destinatario que la entrega puede demorarse y acordar una ventana más amplia por escrito.

**NO verificado (rate-limited) — pendiente de verificación:**

- La fase A de Firecrawl se detuvo por rate-limit (`429 Too Many Requests`) después de 10 búsquedas (80 resultados). Las búsquedas restantes (12-22) y la fase B completa quedan pendientes.
- **Pendiente**: re-ejecutar las búsquedas pendientes y el scraping de páginas adicionales cuando el rate-limit se libere.

- Estadísticas específicas de reclamos de camioneros hacia proveedores y viceversa.
- Foros de camioneros (foros de carga, grupos de WhatsApp) con problemas reportados.
- Problemáticas concretas: pago tarde, carga incorrecta/incompleta, no entrega, daño, atraso, sin evidencia.
- Tiempos de respuesta reales entre actores (proveedor → camionero, camionero → proveedor).
- Consultas a SERNAC específicas de "transporte de carga" (los datos verificados son de transporte en general, mayoritariamente pasajeros).

**Consultas exactas para verificar (ejecutar con búsqueda web o Firecrawl una vez la clave funcione):**

- `"camioneros" reclamos proveedores Chile`
- `"camionero" "no me paga" proveedor Chile`
- `"SERNAC" "transporte de carga" reclamos`
- `"camioneros independientes" Chile problemas pago`
- `"flete" Chile reclamos proveedor`
- `"transporte de carga" Chile gremio problemas`

**Lo que se conoce por dominio (NO verificado — marcar como tal):**

- Los problemas reportados por camioneros independientes en Chile suelen ser: pago tarde (30 días es lo común, pero se atrasa), carga incorrecta o incompleta, sin evidencia de entrega, sin contrato claro, sin visibilidad del historial.
- Los problemas reportados por proveedores: no entrega, daño de carga, atraso, camionero desaparece.
- Los reclamos SERNAC de transporte son mayoritariamente pasajeros (autobuses, taxis), no carga.

---

## 3. Análisis

### 3.1 La relación es B2B, no consumidor-comercio

- La **Ley del Consumidor** protege al **consumidor final** (persona natural que compra un producto/servicio para uso personal).
- En la relación proveedor ↔ camionero, **ambos son comerciantes** (el proveedor compra carga; el camionero vende servicio de transporte). **La Ley del Consumidor casi no aplica directamente.**
- SERNAC procesa reclamos de **consumo**, no de conflictos comerciales B2B. Los reclamos de transporte que procesa SERNAC son mayoritariamente de **pasajeros**, no de carga.
- **Implicancia**: no existe un canal institucional rápido y accesible para resolver un conflicto entre proveedor y camionero. Los reclamos caen en acuerdos informales o en tribunales ordinarios (lento, costoso, adversarial).

### 3.2 Los tiempos y respuestas no están en el modelo

- El modelo actual (`bot/modelos.py`) tiene: `Pedido` con `evidencias`, `acuse_en`, `incidencia`, `primera_oferta_s`, `actualizado` — pero **no tiene timestamps de respuesta por parte de cada actor**, **no tiene SLA**, **no tiene estado de pago**, **no tiene métricas por período**.
- `primera_oferta_s` mide cuánto tardó en llegar la primera oferta (dato parcial, sin contexto).
- **Implicancia**: cualquier reclamo ("me pagaron tarde", "no me entregaron", "no me avisaron a tiempo") es **imposible de probar** sin timestamps. Y sin timestamps, el camionero no tiene prueba para negociar ni para escalar.

### 3.3 Los reclamos no están estructurados

- No existe un modelo de reclamo (`Reclamo`) en el código. `incidencia` es un string libre en `Pedido`.
- No hay razón de reclamo (pago tarde, carga incorrecta, daño, no entrega, atraso), ni severidad, ni evidencia requerida, ni SLA de respuesta, ni escalación.
- **Implicancia**: los reclamos son improvisados, no verificables, no escalables.

### 3.4 Las estadísticas del camionero no existen

- El resumen actual (`_resumen_chofer`) muestra pedidos confirmados y total del viaje — **sin ventana temporal**, sin histórico, sin cuánto ganó en los últimos x días, sin cuántos paquetes entregó, sin cuánto trabajó.
- **Implicancia**: el camionero no tiene visibilidad de su trabajo. No puede saber si está ganando, cuánto lleva, o si está sobrecargado.

### 3.5 La evidencia es el backbone — pero no se usa para reclamos

- `bot/evidencia.py` guarda evidencia con **fecha real del sistema + hash SHA256** — es la única prueba verificable que existe.
- No se usa para fundamentar un reclamo: no hay vínculo entre evidencia y reclamo, no hay SLA de entrega, no hay prueba de entrega para el proveedor.
- **Implicancia**: la evidencia es la única prueba real disponible — debe ser el backbone del proceso de reclamo.

### 3.6 Lo que SERNAC dice y por qué no basta

- SERNAC 2025: ~655k reclamos, ~50% favorable, 18 días hábiles de respuesta máxima, 2 años de plazo para reclamar.
- **Implicancia**: el canal institucional es lento y adversarial — inaceptable para un despachador operativo que necesita resolver en horas. El producto debe crear su propio proceso interno con SLA.

---

## 4. Decisión: el mejor camino

**Fase 1 (inmediato) — Trazabilidad + SLA + Reclamo estructurado + Métricas del camionero**

1. **Trazabilidad**: timestamps reales en cada paso del flujo (oferta → aceptación → recepción → entrega → acuse → pago). Usar `actualizado`, `creado`, `acuse_en`, `evidencias[].creada_en` ya existentes + agregar timestamps de respuesta por actor.
2. **SLA de respuesta**: definir ventanas claras por paso:
   - Proveedor acepta oferta: **2 horas** (o el camionero sigue esperando).
   - Camionero confirma recepción: **4 horas**.
   - Camionero entrega + evidencia: **fecha/hora real**.
   - Proveedor acusa recibo: **24 horas**.
   - Proveedor responde a reclamo: **48 horas**.
   - Proveedor paga: **30 días** (decisión de Maxi).
3. **Reclamo estructurado**: modelo `Reclamo` con: razón (pago tarde, carga incorrecta, daño, no entrega, atraso), severidad, evidencia requerida, SLA de respuesta, escalación. Ambas direcciones (camionero→proveedor y proveedor→camionero).
4. **Métricas del camionero**: entregados en últimos x días, ganados en últimos x días, horas trabajadas, tasa a tiempo, tiempos de respuesta. Ventana temporal (hoy, 7 días, 30 días).

**Fase 2 — Pagos y acuse de recibo como SLA**

- Pago a 30 días (decisión de Maxi) con estado (pendiente, pagado, atrasado).
- Acuse de recibo como SLA (24h) con aviso al camionero si el proveedor no confirma.

**Fase 3 — Gremios grandes y legalidad**

- Investigación legal, contratos, autorización. No antes de Fase 1 y 2.

---

## 5. Argumentos a prueba de destrucción

1. **SERNAC no resuelve B2B en horas.** Datos verificados: ~655k reclamos/año, ~50% favorable, 18 días hábiles de respuesta máxima, 2 años de plazo. Un canal institucional lento y adversarial no puede resolver un conflicto operativo en horas. → El producto debe crear su propio proceso interno con SLA.
2. **La evidencia es la única prueba verificable.** `bot/evidencia.py` guarda fecha real + hash SHA256. Sin evidencia, cualquier reclamo es imposible de probar. → La evidencia debe ser el backbone del proceso de reclamo.
3. **Sin timestamps, no hay reclamo.** El modelo actual no tiene timestamps de respuesta por actor. Sin ellos, "me pagaron tarde" o "no me avisaron" son imposibles de probar. → Trazabilidad es el prerequisito.
4. **El camionero necesita visibilidad.** El resumen actual no da ventanas temporales ni histórico. El camionero no puede saber si está ganando o sobrecargado. → Métricas del camionero son necesarias.
5. **Ambos deben ganar (regla de negocio).** El SLA de respuesta protege al camionero (pago puntual) y al proveedor (entrega puntual). Sin SLA, ambos pierden. → SLA es la regla de negocio, no un detalle técnico.
6. **El modelo de datos existe — falta conectarlo.** `evidencias`, `acuse_en`, `incidencia`, `primera_oferta_s`, `actualizado` ya existen. Lo que falta es conectarlos en un flujo de trazabilidad y reclamo, no reinventarlos.

---

## 6. Lo que NO se hace (todavía)

- **Gremios grandes**: no ahora. Requiere investigación legal.
- **Integración con SERNAC**: no aplica (B2B).
- **Pagos automáticos**: no ahora. El pago sigue siendo manual (30 días).
- **Contrato legal**: no ahora. Requiere abogado.

---

## 6.1 Hallazgos clave de la investigación (Nov 2026)

- **Paros de camioneros** son recurrentes y aumentan (5 → 10 → 17 desde 1990). Motivos: combustible y seguridad.
- **El paro actual (Nov 2026)** es el mayor desde 1994: diésel +31,8%, litro $1.559.
- **Impacto**: demoras, incertidumbre, costo por día parado (~$380.000).
- **Recomendación operativa**: avisar hoy a cada destinatario que la entrega puede demorarse y acordar una ventana más amplia por escrito.
- **Implicancia para el producto**: el bot debe (a) registrar incidencias con lugar y motivo, (b) avisar proactivamente al proveedor/camionero cuando hay una incidencia, (c) reordenar salidas según cortes, (d) mostrar ETA y notificación proactiva.

---

## 7. Preguntas abiertas (para el usuario)

- ¿Los SLA deben ser configurables por proveedor o fijos?
- ¿El reclamo debe escalar a un tercero (mediador) o quedarse en el chat?
- ¿Las métricas deben mostrar ingresos netos (descontando gastos) o brutos?
- ¿El camionero debe poder ver métricas de otros camioneros (ranking)?
- ¿El reclamo debe tener un límite de tiempo (ej. 7 días) o es indefinido?

---

## 8. Estado

**En entrenamiento — pendiente de verificación del usuario.** No marcar como completo hasta que Maxi confirme.

---

## 8.1 Hallazgos de QA funcional (2026-12-06)

### Corregidos
- **`/qr.svg` → 500**: falta el módulo `qrcode` (estaba en requirements.txt pero no instalado). Instalado → ahora responde 200.
- **NLU camión**: "13,6x2,5x2,6" se parseaba como ancho=2.6, alto=2.5 (orden invertido por `sorted(reverse=True)`). Corregido a orden posicional (largo × ancho × alto).
- **NLU "buscar"**: el regex `\bbusca\b` no coincidía con "buscar". Corregido a `busca(r|me)?`.
- **Reclamo no persistido**: `registrar_reclamo` creaba el `Reclamo` y lo descartaba. Ahora se guarda en el store (persistido en SQLite vía snapshot) y se expone por API.
- **"sí" no entendido**: el pendiente `seguir_buscando` solo se fijaba para choferes reales. Ahora siempre se fija — el chofer demo ahora entiende "sí" y dispara la búsqueda.

### Regla de negocio nueva
- **Precio bajo**: si el precio del proveedor es < 80% del precio sugerido (estimado por `estimar_costo`), el bot manda el aviso con el desglose de gastos (diésel, peajes, operación, costo total) y el precio sugerido. Ejemplo: "⚠️ Ojo: tu precio de $50.000 está muy por debajo del costo real... Estimado: 129 km · diésel $50.000 · peajes $6.000 · operación $84.000 · costo total ~$140.000 (tu parte ~40%) · precio sugerido ~$80.000. ¿Quieres ajustarlo?"

### Endpoints nuevos cableados
- `POST /api/pedidos/{pid}/reclamos` — crear reclamo.
- `GET /api/pedidos/{pid}/reclamos` — listar reclamos.
- `GET /api/metricas/{tel}?ventana=hoy|7d|30d` — métricas del camionero.

### Tests
- 85 tests pasan (63 originales + 22 QA exhaustivo).
- e2e completo funciona: `esperando_confirmacion` → `confirmado`, contadores (111.2 km evitados, $415.000, 89 kg CO₂, 1 viaje).

### Pendientes
- Push de 3cdd180 bloqueado por clasificador (el commit está en local).
- Servidor corriendo (PID 32288, puerto 8000).
- 2 reclamos de prueba en la demo DB.
- Firecrawl fase A pendientes (rate-limit).

---

## 9. Script de investigación (Firecrawl)

`maxi/desarrollo/research_firecrawl.py` — script de investigación exhaustiva con Firecrawl.

- **Fase A** (búsquedas): `python maxi/desarrollo/research_firecrawl.py --phase A` — 22 búsquedas sobre reclamos, problemas, tiempos y SERNAC. Guarda resultados en `maxi/desarrollo/research/raw/searches.json`.
- **Fase B** (scraping): `python maxi/desarrollo/research_firecrawl.py --phase B --urls <url1> <url2> ...` — scrapea páginas seleccionadas, guarda markdown en `maxi/desarrollo/research/raw/page-NN.md`.
- La clave se lee desde `.env` (`FIRECRAWL_API_KEY`) — nunca hardcodeada ni mostrada.
- **Estado (2026-12-06)**: 10 búsquedas exitosas (80 resultados), luego rate-limit (`429`). 3 páginas scraped. Pendiente: re-ejecutar las 12 búsquedas restantes cuando el rate-limit se libere.
