# 05 — Veredicto del jurado (abogado del diablo)

**Veredicto en una línea:** el prototipo es sólido; el riesgo no es técnico, es de posicionamiento. La mayoría de las 10 ideas son *features* de algo que ya existe por partes. Solo una dirección gana los 2 minutos: **Vuelta Anticipada**, contada como **copiloto del chofer**. Cobro Hoy y Subasta Invertida son capas futuras, no el pitch.

## 1. Puntajes (1–10)

Pesos: novedad 25%, impacto 25%, factibilidad 10–14 h 20%, wow demo 15%, negocio 15%. "Ya existe" se verificó en web el 5-dic-2026.

| # | Idea | ¿Ya existe? | Nov | Imp | Fact | Wow | Neg | **Total** |
|---|---|---|---:|---:|---:|---:|---:|---:|
| 1 | **Vuelta Anticipada** | Pre-booking de retorno en flotas US (OxMaint, Augie, Cargofy); no driver-side Chile | 7 | 8 | 8 | 9 | 7 | **7,8** |
| 4 | **Cobro Hoy** | Factoring saturado: Chita, Avianti, Capital Express, Fogain Transporte | 4 | 8 | 7 | 6 | 8 | **6,5** |
| 8 | **Subasta Invertida** | SubastaCargo (CL) y Traqo ya subastan por WhatsApp | 5 | 7 | 5 | 9 | 6 | **6,3** |
| 2 | Vuelta Compartida | Flock Freight (US); en CL nadie sobre WhatsApp *(supuesto)* | 7 | 7 | 4 | 6 | 7 | **6,3** |
| 9 | Ruta Triangular | TMS optimizan rutas; el giro es cargas sueltas de WhatsApp | 5 | 7 | 5 | 8 | 6 | **6,1** |
| 3 | Despachador Telefónico | Marina (Orla), DeltaX, Igara, HappyRobot ya negocian por voz | 4 | 7 | 6 | 8 | 6 | **6,1** |
| 7 | Copiloto de Descanso | Samsara/Motive con telemetría | 5 | 6 | 7 | 7 | 5 | **6,0** |
| 10 | Agente Compra la Carga | Uber Freight digitaliza brokerage; regulación y capital | 6 | 6 | 3 | 8 | 7 | **5,9** |
| 5 | Sello de Entrega | ePOD estándar (DispatchTrack/Beetrack) | 4 | 6 | 9 | 5 | 5 | **5,8** |
| 6 | Índice de Precio Justo | SIP Global ya publica índice dry van Chile; INE publica ICT | 3 | 7 | 7 | 6 | 6 | **5,7** |

**Features disfrazadas:** Sello de Entrega, Copiloto de Descanso, Despachador Telefónico e Índice. Cada una es una función de un producto adyacente, no una empresa. El Índice además es indefendible con 80 mensajes ficticios: SIP Global ya tiene 715 observaciones y API, e INE publica el ICT mensual.

## 2. Las 3 finalistas

### A. Vuelta Anticipada — 7,8 (ganadora)
**A favor:** ataca el dolor #1 con datos: 30–40% de viajes de independientes vuelve vacío y pierde $45.000–$160.000 por viaje [01]. Reutiliza el 100% del prototipo (perfil, matching, voz, mapa, SSE). El wow es de 15 segundos: "reservada antes de salir, 0 km vacío".
**Objeción letal:** "OxMaint, Augie, Cargofy y FlexOS ya pre-reservan retornos; eres una feature."
**Respuesta:** esos venden a flotas con TMS/telemetría/load board; el independiente chileno no tiene TMS y vive en WhatsApp (95% del sector informal o poco digital [01]). El mecanismo no es nuevo; la distribución y el *persona* sí. El moat real es el historial por chofer, que después habilita Cobro Hoy.

### B. Cobro Hoy — 6,5
**A favor:** segunda dolencia más caras: pago a 60–90 días y 57,6% de morosidad micro [01]; take rate claro 1,5–3%; convierte al agente de costo en ingreso.
**Objeción letal:** "Factoring de transporte está saturado en Chile — Chita, Avianti, Capital Express, Credifactoring — y Corfo lanzó Fogain Transporte en nov-2026 con $205 mil millones y garantías de hasta 95%. ¿Para qué tú?"
**Respuesta:** todos exigen factura y pagador formal; el chofer informal no tiene factura factorizable ni historial portable. Nuestro *underwriting* es voz + geocerca + evidencia WhatsApp. **Pero** es regulado, depende de un partner y el segmento informal puede ser pequeño o no bancable: es roadmap, no MVP de 14 h.

### C. Subasta Invertida — 6,3
**A favor:** la demo más visual (ofertas $380k→$410k→$445k) y reutiliza la negociación en modo *sell-side*; narrativa potente: "no mendigaste carga, vendiste tu capacidad".
**Objeción letal:** "SubastaCargo ya opera un marketplace con ofertas por WhatsApp en Chile; Traqo hace subastas inversas por WhatsApp; y tus tres postores están guionizados: eso es teatro, no un mercado."
**Respuesta:** ellos subastan la carga del shipper *hacia abajo*; nosotros subastamos la vuelta vacía del chofer *hacia arriba*. El problema es real: sin liquidez de shippers, la subasta es falsa. Por eso no debe ser el pitch principal.

**Por qué no Vuelta Compartida:** empatada en 6,3, pero exige 6–8 h, dos shippers y reparto de responsabilidad; el jurado preguntará por horarios y confianza, y los mensajes serán curados.

## 3. Riesgos de demo

| Riesgo | Qué falla en vivo | Plan B obligatorio |
|---|---|---|
| Internet/Leaflet | Mapa en blanco | Teselas cacheadas + screenshot de respaldo |
| Twilio/ngrok/latencia | Llamada no entra, eco, acento | Audio pregrabado + transcript local; `MOCK_CALLS=true` |
| LLM | JSON inválido o latencia | `MOCK_LLM=true` + parser por reglas ya existente |
| WhatsApp real | Ban o "no lee grupos" | Simulador; decir "piloto con consentimiento", no scraping |
| Jurado escribe | Mensaje no parseable o mal match | 2–3 ejemplos prevalidados; si falla, seguir guion |
| Tiempo | 7 pasos = 135 s, se pasa | 5 beats, 1:50 ensayados, cronómetro visible |
| Estado/SSE | Orden raro o DB sucia | Script de reset + seed previo |

No se puede defender: "leemos grupos de WhatsApp" a escala (los términos de Meta prohíben clientes no oficiales y la API oficial no lee grupos existentes [03]); "CO₂ certificado" (es estimación con factor); "tracción" con 80 mensajes ficticios; "marketplace" si no hay liquidez.

## 4. Narrativa: qué historia gana

Gana **"copiloto del chofer"**, con una frase más filosa: *"No somos otra bolsa de carga. Somos el despachador que trabaja para el chofer: le llena la vuelta antes de que salga y nunca negocia bajo su mínimo."*

- **"Infraestructura de confianza"** es demasiado abstracta para 2 minutos; suena a escrow/blockchain y el jurado no la siente.
- **"Marketplace invertido"** implica liquidez de dos lados y despierta la objeción "eres broker/regulado".
- **"Copiloto"** justifica la voz, el piso de precio y el foco en el bolsillo del chofer. Es la única historia donde el agente es del chofer, no de la carga.

## 5. Recomendación y qué cambiar del pitch

**Dirección:** Vuelta Anticipada como *wrapper* narrativo del prototipo actual; Cobro Hoy como monetización futura; Subasta como modo opcional.

Cambios concretos:
1. Abrir con la pérdida en pesos, no con la tecnología: "$45.000–$160.000 por viaje que vuelve vacío" [01].
2. Nombrar al competidor más cercano y diferenciar en una línea (HappyRobot/Marina = brokers; bolsas chilenas = pasivas; nosotros = agente del chofer). Si no lo nombras, el jurado lo hará.
3. Mostrar *antes/después*: 115 km vacíos → 8 km; $0 → $415.000; CO₂ marcado como estimación.
4. Bajar de 7 a 5 beats y ensayar el cambio a mock en vivo, no en teoría.
5. Decir "el LLM conversa, la política fija el piso; nunca baja del mínimo". Es fortaleza, no debilidad.
6. No llamarlo marketplace ni broker; es SaaS/copiloto con fee por viaje o suscripción (supuesto).

## 6. Cinco preguntas que hará el jurado

1. **¿Ya existe?** "Por partes: voz para brokers (HappyRobot, Marina), lectura de WhatsApp para brokers (Trebu), alertas en Brasil (Roduno), bolsas pasivas en Chile. Nadie es el agente personal del independiente chileno que pre-reserva su vuelta."
2. **¿Cómo leen WhatsApp sin ban?** "Hoy simulador y piloto con consentimiento; la API oficial no lee grupos existentes. A escala necesitamos acuerdos o reenvío del chofer. No prometemos scraping masivo."
3. **¿La llamada es real?** "Sí, ElevenLabs+Twilio; el precio lo fija una política determinista, no el LLM. Si la red falla, mostramos la misma decisión en local con transcript."
4. **¿Por qué no los aplasta Carga.cl/SubastaCargo?** "Porque publican cargas o subastan hacia abajo; nosotros actuamos antes de que el camión salga y del lado del chofer."
5. **¿Cómo ganan plata?** "Suscripción baja por chofer o fee por viaje reservado (supuesto); costo variable ~US$0,08/min de voz + centavos de LLM [03]. Cobro Hoy es la segunda capa, 1,5–3%."

**Cierre honesto:** el equipo tiene un prototipo que funciona en mock y una historia que ningún competidor cuenta igual. Gana si resiste la tentación de vender "IA que lee WhatsApp" y vende, en cambio, **la vuelta del chofer convertida en ingreso antes de salir**.
