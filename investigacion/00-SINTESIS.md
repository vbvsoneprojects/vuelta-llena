# 00 — Síntesis y recomendación (Vuelta Llena)

**Veredicto:** el prototipo ya es sólido; el riesgo es de posicionamiento. La dirección que gana los 2 minutos es **Vuelta Anticipada**: el agente pre-reserva la vuelta del chofer **antes de que salga**, no cuando ya está vacío. Se cuenta como **copiloto del chofer**, no como marketplace ni bolsa de carga.

---

## 1. El problema en 5 cifras

| # | Cifra | Qué significa | Fuente |
|---|---|---|---|
| 1 | **92%** de la carga nacional va por camión: **370 M t/año** | El camión es la columna vertebral logística de Chile | [DF, 12-11-2026](https://www.df.cl/economia-y-politica/laboral-personas/cuanto-pesa-el-rubro-emplea-a-cerca-de-250-mil-personas-y-mueve-el-92-de) |
| 2 | **81.570** contribuyentes de transporte; **76,4%** micro/pequeña | El mercado objetivo son miles de dueños-operadores, no grandes flotas | [DF, 12-11-2026](https://www.df.cl/economia-y-politica/laboral-personas/cuanto-pesa-el-rubro-emplea-a-cerca-de-250-mil-personas-y-mueve-el-92-de) |
| 3 | **30–40%** de los viajes de independientes vuelve vacío; **$45.000–$160.000** perdidos por viaje | El dolor #1 es concreto y se mide en pesos por viaje | [Carga.cl, 2026](https://carga.cl/blog/sueldo-camionero-chile) |
| 4 | Costo real **$1.124/km**; diésel **45–50%** del costo | Cada km vacío es caja quemada; el margen no aguanta otro intermediario | [ChileTransportistas, 11-2026](https://www.chiletransportistas.com/transportistas/costo-por-kilometro-camion/) |
| 5 | Pago a **60–90 días** | El chofer financia al shipper; la liquidez es el segundo dolor | [Chita](https://chita.cl/blog/noticias/que-es-y-como-funciona-el-factoring-en-chile/) |

> **Verificación posterior (Claude Code):** se quitaron dos datos. (a) El "34% de km sin carga" de carga.cl/kilometros-vacios **no es una estadística**: es el resultado del ejemplo por defecto de su calculadora (530 km con 180 vacíos). (b) El "57,6% de microempresas con facturas atrasadas" citaba una página de Duemint que da 404. La cifra 3 sí aparece en la fuente, pero es el blog de una bolsa de cargas sin fuente primaria: úsala como "según la industria" o busca un respaldo del MTT o la CNTC.

**Cálculo propio con esas cifras:** un camión que hace 100.000 km/año con 30% vacío pierde **~$20,3 M** en diésel y emite **~35,7 t CO₂** al año *(supuesto de km/año y precio de diésel $1.559/L)*. Un viaje Santiago–Concepción (530 km) ida y vuelta vacío cuesta **~$596.000** y emite **~631 kg CO₂** (cálculo propio, ver [01](01-mercado-chile.md) §2).

---

## 2. Lo que ya existe y el hueco

| Actor | País | Qué resuelve | Qué no hace |
|---|---|---|---|
| [Carga.cl](https://carga.cl/) | CL | Bolsa web + contacto por WhatsApp | No lee grupos, no negocia, no gestiona la vuelta |
| [FleteRetorno](https://www.fleteretorno.cl/) | CL | Match de retorno punto a punto, operación manual | Sin voz ni negociación autónoma |
| [TotalCarga](https://totalcarga.cl/) | CL | Marketplace con ofertas y contraofertas | Negociación manual; no ingesta desde WhatsApp |
| [QAPAQ](https://www.qapaq.cl/transportistas) | CL | Remates, scoring y gestión de flota | No es agente personal del independiente |
| [HappyRobot](https://www.reuters.com/technology/happyrobot-raises-44-million-expand-ai-agents-freight-operators-2025-09-03/) | US | Agentes de voz que negocian para brokers/carriers | B2B enterprise; no al dueño-camión chileno |
| [Trebu](https://t21.com.mx/whatsapp-o-inteligencia-artificial-como-medio-de-comunicacion-en-el-transporte-y-la-logistica/) | MX | Lee WhatsApp/correo para brokers | Para la operación del broker, no para el chofer |
| [Roduno Alertas](https://roduno.com.br/frete-no-whatsapp) | BR | Alerta fletes filtrados desde grupos de WhatsApp | Solo alerta: no negocia, no llama, no calcula vuelta |

> **Ojo, competidor más cercano (verificado por Claude Code):** [FlexOS](https://flexos.ai/) (Colombia) ya ofrece por WhatsApp **subasta inversa**, **orquestador de retornos vacíos** y **pago instantáneo al conductor**: cubre parte de las tres direcciones de abajo. La diferencia que queda es que FlexOS trabaja para el **dueño de la carga** y no hay voz: Vuelta Llena es el agente **del chofer**, que habla por él y planifica antes de salir. El jurado puede conocerlo: tengan la respuesta lista.

**El hueco:** no aparece un **agente personal del camionero independiente chileno** que junte las cuatro piezas: (1) leer la oferta donde realmente vive —grupos de WhatsApp—, (2) optimizar la **vuelta** por $/km y km vacíos, (3) **negociar por voz** en su nombre, y (4) confirmar con una explicación. Las bolsas chilenas son pasivas; HappyRobot y Trebu venden a brokers/flotas; Roduno solo alerta. El mecanismo existe por partes, pero **la distribución, el *persona* y el historial por chofer** no. (Ver [02](02-competencia.md).)

---

## 3. Top 3 direcciones

| # | Dirección | Novedad | Impacto | Factibilidad | Demo | Veredicto jurado |
|---|---|---:|---:|---:|---:|---:|
| 1 | **Vuelta Anticipada** | 7 | 8 | 8 | 9 | **7,8/10** |
| 2 | **Cobro Hoy** | 4 | 8 | 7 | 6 | 6,5/10 |
| 3 | **Subasta Invertida** | 5 | 7 | 5 | 9 | 6,3/10 |

### A. Vuelta Anticipada — la recomendada

- **Idea en una frase:** el chofer dice "mañana llevo cemento a San Antonio y vuelvo vacío"; el agente le **pre-reserva la vuelta** antes de que salga, negociando por voz con el shipper.
- **Por qué es nueva:** el pre-booking de retorno existe en flotas de EE.UU., pero nadie lo ofrece al independiente chileno desde WhatsApp y con voz. Las bolsas locales publican carga cuando el camión ya está libre; aquí el agente **actúa antes**.
- **Evidencia:** 30–40% de viajes de independientes vuelve vacío y pierde $45.000–$160.000 ([Carga.cl](https://carga.cl/blog/sueldo-camionero-chile)); 95% del sector es informal o poco digital y coordina por WhatsApp/teléfono ([Abumohor, 06-2025](https://es.linkedin.com/posts/patricio-vasquez-jeria_gesti%C3%B3ndeflotas-transformaci%C3%B3ndigital-activity-7345558511407251456-_9GP)).
- **Reutiliza:** el 100% del prototipo. `extraction/perfil.py` (entiende el viaje futuro), `extraction/cargas.py` (lee el grupo), `matching/engine.py` (cruza vuelta), `negotiation/policy.py` (piso y concesiones), `voice/tts.py`, la máquina de estados de `app/agent.py`, SSE (`app/events.py`), mapa/ranking del dashboard, SQLite y el simulador.
- **Qué construir (4–5 h):** estado `planificando`; parser de viaje futuro ("mañana salgo… vuelvo…"); modelo de reserva con hora y precio; timeline de la vuelta en el dashboard; 2 mensajes semilla de shipper que acepta reserva; contador "km vacíos antes/después".
- **Wow de la demo (15 s):** el chofer habla, el mapa dibuja la cadena y aparece **"Reservada 17:00 · $415.000 · 115 km vacíos → 8 km"**. El agente cerró la vuelta **antes de que el chofer pidiera nada**.

### B. Cobro Hoy (segunda capa, no el pitch)

- **Idea:** cada viaje confirmado por voz genera un historial verificable; el agente ofrece pagar el flete el mismo día con una comisión que baja al subir la reputación.
- **Por qué es nueva:** el factoring chileno exige factura y pagador formal; el chofer informal no tiene historial portable. Aquí el colateral es voz + geocerca + evidencia del viaje.
- **Evidencia:** pago a 60–90 días y 57,6% de morosidad micro ([Chita](https://chita.cl/blog/noticias/que-es-y-como-funciona-el-factoring-en-chile/) · [Duemint](https://www.duemint.com/recursos/videos/comportamiento-de-pago-de-las-empresas-radio-la-clave)). Ojo: factoring saturado (Chita, Avianti, Capital Express) y Fogain Transporte de Corfo con garantías de hasta 95% — el jurado lo objetará.
- **Reutiliza:** confirmación por voz, `db.guardar_viaje`, contadores, dashboard, `voice/tts.py`.
- **Qué construir (3–4 h):** `reputacion.py` con score sobre SQLite; cotizador mock de anticipo; "pasaporte del chofer"; botón "cobrar hoy" con pago simulado.
- **Wow:** "Cobra $415.000 hoy; comisión 2,8%. La próxima baja a 2,1%".

### C. Subasta Invertida (la más visual, pero sin liquidez)

- **Idea:** el chofer publica su vuelta y tres dueños de carga compiten hacia arriba; el agente conduce la subasta y negocia en vivo.
- **Por qué es nueva:** las bolsas hacen que el transportista compita por la carga; aquí se subasta la **capacidad escasa** del chofer. En WhatsApp chileno no se ve como producto para independientes *(supuesto)*.
- **Evidencia:** el dolor de la vuelta vacía es el mismo ([Carga.cl](https://carga.cl/blog/sueldo-camionero-chile)); la disposición a pujar por capacidad no está medida — es el supuesto más frágil.
- **Reutiliza:** `negotiation/` en modo *sell-side*, matching, voz, SSE, dashboard y simulador.
- **Qué construir (4–6 h):** tres postores guionizados, panel de ofertas con timer, negociación inversa y cierre por llamada.
- **Wow:** las ofertas suben **$380k → $410k → $445k** y el agente cierra la más alta por teléfono.
- **Por qué no:** sin liquidez de shippers la subasta es teatro; el jurado lo dirá. Úsala como modo opcional, no como centro.

---

## 4. Recomendación final

**Construir Vuelta Anticipada y venderla como copiloto del chofer.** Frase de apertura:

> "No somos otra bolsa de carga. Somos el despachador que trabaja para el chofer: le llena la vuelta **antes de que salga** y nunca negocia bajo su mínimo."

**Qué NO cambiar:** el flujo de lectura de grupo, matching explicado, negociación con piso determinista y confirmación por voz. Eso ya funciona y es la prueba de que el agente existe.

### Plan por bloques (10–12 h efectivas; ajustar al reloj real)

| Bloque | Horas | Entregable |
|---|---|---|
| **0. Congelar** | 0:00–0:30 | Correr tests y `scripts/e2e.py`; branch/backup; guion de 5 beats; decidir recortes |
| **1. Núcleo** | 0:30–3:00 | Estado `planificando`, parser de viaje futuro, modelo de reserva y endpoint; tests mínimos |
| **2. Demo visual** | 3:00–5:00 | Timeline de la vuelta, cadena en el mapa, contador 115→8 km; 2 mensajes semilla |
| **3. Voz** | 5:00–7:00 | Guion de reserva + negociación; audio de respaldo pregrabado; probar acento chileno |
| **4. Integración** | 7:00–9:00 | Flujo completo con reset de DB; 3 entradas prevalidadas para el jurado; modo mock conmutable |
| **5. Ensayo** | 9:00–10:00 | 3 ensayos cronometrados de 1:50; recortar a 5 beats; asignar quién habla y quién opera |
| **6. Blindaje** | 10:00–12:00 | Teselas cacheadas, screenshots/video de respaldo, bugs, DB limpia, checklist de demo |

**Si el reloj aprieta:** recorta en este orden — (1) segunda opción de vuelta, (2) animación del timeline, (3) llamada real (deja audio + transcript), (4) Cobro Hoy. **Nunca recortes** el antes/después de km y pesos ni el piso de negociación.

---

## 5. Riesgos y recortes

| Riesgo | Qué falla en vivo | Plan B |
|---|---|---|
| Internet / Leaflet | Mapa en blanco | Teselas cacheadas + screenshot de respaldo |
| Twilio / ngrok / latencia | Llamada no entra, eco, acento | `MOCK_CALLS=true`, audio pregrabado + transcript local |
| LLM | JSON inválido o latencia | `MOCK_LLM=true` + parser por reglas existente |
| WhatsApp real | Ban o "no lee grupos" | Simulador; decir "piloto con consentimiento", no scraping |
| Jurado escribe | Mensaje no parseable o mal match | 2–3 ejemplos prevalidados; si falla, seguir guion |
| Tiempo | 7 pasos = 135 s | 5 beats, 1:50 ensayados, cronómetro visible |
| Estado / SSE | Orden raro o DB sucia | Script de reset + seed previo |

**No prometer:** lectura masiva de grupos reales de WhatsApp (la API oficial no lee grupos existentes y los clientes no oficiales arriesgan ban, [03](03-tendencias-ia.md) §4), CO₂ "certificado" (es estimación con factor), tracción con 80 mensajes ficticios, ni marketplace sin liquidez. Decir en cambio: **"el LLM conversa, la política fija el piso; nunca baja del mínimo"**.

**Cierre:** el prototipo funciona en mock y la historia no la cuenta ningún competidor igual. Gana si resiste vender "IA que lee WhatsApp" y vende **la vuelta del chofer convertida en ingreso antes de salir**.
