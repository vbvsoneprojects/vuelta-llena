# 04 · 10 ideas más allá del matching

**Vuelta Llena · hackathon 24 h · diciembre 2026.** Todo se demuestra con el simulador y datos ficticios. "(supuesto)" = estimación de mercado, no dato verificado.

## Las 10 ideas

**1. Vuelta Anticipada.** El chofer dice "mañana llevo cemento a San Antonio y vuelvo vacío"; el agente pre-reserva la vuelta antes de que salga. **Novedad:** Fleteretorno y SubCargo son bolsas pasivas; nadie pre-reserva la vuelta de un independiente desde WhatsApp con voz (supuesto). **Valor:** chofer (menos km vacío), shipper (capacidad). **Reutiliza:** perfil, extracción, matching, negociación, voz, SSE, mapa, SQLite. **Construir:** 4-5 h (modo planificación y timeline). **Wow:** una frase y el mapa muestra "reservada 17:00, $780.000, 0 km vacío". **Riesgo:** reserva simulada.

**2. Vuelta Compartida.** El agente consolida dos cargas parciales de distintos dueños en un camión y reparte el flete. **Novedad:** Flock Freight lo hace en EE.UU. con red propia; en Chile nadie lo hace sobre WhatsApp (supuesto). El giro: negocia con dos shippers y reparte el ingreso. **Valor/modelo:** chofer llena capacidad; shipper paga menos; comisión. **Reutiliza:** extracción, matching multi-carga, negociación, SSE, mapa, SQLite. **Construir:** 6-8 h (pares, pool y split). **Wow:** dos cargas de 10 pallets se deslizan a un camión: "ingreso $720.000 vs $400.000". **Riesgo:** horarios y confianza; mensajes curados.

**3. Despachador Telefónico.** El chofer no instala nada: llama, habla, y el agente lee el grupo, negocia y confirma en la misma llamada. **Novedad:** HeyBubba y Vooma venden a flotas con TMS; no hay un "número Vuelta Llena" para independientes que además lea WhatsApp (supuesto). **Valor:** chofer (adopción cero), shipper (respuesta inmediata). **Reutiliza:** STT/TTS, agente, negociación, extracción, SSE. **Construir:** 3-5 h (Twilio o "modo llamada" simulado). **Wow:** un jurado llama y el agente le ofrece una carga. **Riesgo:** telefonía/ngrok y latencia.

**4. Cobro Hoy.** Cada viaje confirmado por voz genera un historial verificable; el agente ofrece cobrar el flete el mismo día y baja la comisión cuando sube la reputación. **Novedad:** SureLoadr y Factoright puntúan brokers, no choferes informales; el giro es usar voz + geocerca + historial WhatsApp como colateral y hacer la reputación portable. **Valor/modelo:** chofer (liquidez), factor/banco (menos riesgo); comisión 1,5-3%. **Reutiliza:** confirmación, SQLite de viajes, contadores, voz, dashboard. **Construir:** 3-4 h (score, oferta y pasaporte). **Wow:** "cobra $415.000 hoy, comisión 2,8%; la próxima baja a 2,1%". **Riesgo:** regulación; partner simulado.

**5. Sello de Entrega.** El chofer dice "entregado" y el agente valida geocerca y hora, arma un comprobante con audio y libera el pago. **Novedad:** el ePOD con foto/firma es estándar (DispatchTrack); el giro es voz + WhatsApp + liberación automática para cargas informales. **Valor/modelo:** dueño de carga (prueba), chofer (cobra rápido), aseguradora (evidencia y microseguro por viaje). **Reutiliza:** voz, geo, SSE, SQLite, contadores. **Construir:** 3-4 h (intent "entregado", recibo y pago). **Wow:** "llegué y entregué" y aparece un recibo con pin, hora, audio y "pago liberado". **Riesgo:** GPS simulado; poco espectacular.

**6. Índice de Precio Justo.** El agente aprende de miles de mensajes el precio mediano por ruta y tonelada, le dice al chofer si le pagan bien y vende el índice a bancos y aseguradoras. **Novedad:** Freightos, Xeneta y MSAI cubren contenedores o datos declarados; nadie publica un índice de carga terrestre chilena desde WhatsApp (supuesto). **Valor/modelo:** chofer (no lo engañan), shipper (benchmark), banco (datos); suscripción o API. **Reutiliza:** extracción histórica, SQLite, matching, negociación, dashboard. **Construir:** 3-4 h (percentiles, gráfico y frase en la negociación). **Wow:** "San Antonio→Santiago hoy +7%"; el agente rechaza una oferta baja citando el índice y consigue +8%. **Riesgo:** pocos datos; simular seis meses.

**7. Copiloto de Descanso.** El agente cuenta las horas de manejo, avisa cuándo parar y suma alertas del grupo (controles, paros, clima) al plan. **Novedad:** Samsara y Motive lo hacen con telemetría de flota; el giro es voz + alertas comunitarias de WhatsApp para independientes. **Valor:** chofer (salud/seguridad), aseguradora (menos siniestros). **Reutiliza:** extracción de riesgos, voz, SSE, mapa, geo. **Construir:** 4-5 h (parser, capa de riesgo, timer y check-in). **Wow:** "llevas 5 h; te paro en Casablanca, la carga espera hasta 18:30" y el mapa muestra controles y paro. **Riesgo:** responsabilidad legal.

**8. Subasta Invertida.** El chofer publica su vuelta y varios dueños de carga ofertan; el agente conduce la subasta y negocia en vivo. **Novedad:** las bolsas hacen que el transportista oferte por la carga; el giro invierte el poder y subasta la capacidad escasa. Nadie lo hace en WhatsApp chileno (supuesto). **Valor/modelo:** chofer (mejor precio), shipper (capacidad); spread o comisión 3-5%. **Reutiliza:** negociación invertida, matching, voz, SSE, dashboard, simulador. **Construir:** 4-6 h (subasta, tres postores, timer y llamada). **Wow:** las ofertas suben ($380k→$410k→$445k) y el agente cierra la más alta por teléfono. **Riesgo:** mercado de dos lados; postores guionizados.

**9. Ruta Triangular.** El agente encadena dos o tres cargas en triángulo (o un relevo entre choferes) para que el camión no vuelva vacío y negocia cada tramo; también sirve para logística inversa (pallets retornables). **Novedad:** los TMS optimizan rutas de flotas; el giro es armarlo con cargas sueltas de WhatsApp y voz, para un independiente. **Valor:** chofer (2-3 fletes/día), shipper (cobertura), sostenibilidad (menos km/CO2). **Reutiliza:** matching, geo, negociación, mapa, SSE, contadores. **Construir:** 5-7 h (optimizador con ventanas de tiempo e ingresos/km). **Wow:** el mapa dibuja un triángulo con tres cargas: "2,3x ingreso, 0 km vacío". **Riesgo:** factibilidad horaria; puede parecer un dibujo.

**10. El Agente Compra la Carga.** (loca) El agente toma posición: compra la carga a precio fijo y la revende al chofer; si no la coloca, pierde. **Novedad:** los brokers humanos toman posición y Uber Freight digitaliza el brokerage; el giro es un agente autónomo con presupuesto, reglas de riesgo y P&L visible. **Valor/modelo:** chofer (precio instantáneo), shipper (capacidad); spread. **Reutiliza:** negociación, pricing, matching, SQLite, dashboard, SSE. **Construir:** 4-6 h (posiciones, límites y P&L). **Wow:** "compro a $400.000 y coloco a $445.000; margen $45.000", y el P&L se mueve. **Riesgo:** regulación; sandbox con límites.

## Tabla resumen

| # | Idea | Novedad | Impacto | Factibilidad | Demo | Reuso | Total |
|---|---|---:|---:|---:|---:|---:|---:|
| 1 | Vuelta Anticipada | 5 | 5 | 4 | 5 | 5 | **24** |
| 4 | Cobro Hoy | 4 | 5 | 4 | 4 | 5 | **22** |
| 8 | Subasta Invertida | 5 | 4 | 3 | 5 | 5 | **22** |
| 6 | Índice de Precio Justo | 4 | 5 | 4 | 3 | 5 | **21** |
| 3 | Despachador Telefónico | 2 | 5 | 3 | 5 | 5 | **20** |
| 9 | Ruta Triangular | 3 | 4 | 3 | 5 | 5 | **20** |
| 10 | Agente Compra la Carga | 5 | 4 | 2 | 5 | 4 | **20** |
| 2 | Vuelta Compartida | 4 | 4 | 3 | 4 | 4 | **19** |
| 5 | Sello de Entrega | 3 | 4 | 5 | 3 | 4 | **19** |
| 7 | Copiloto de Descanso | 3 | 4 | 4 | 4 | 3 | **18** |

Escala 1-5. "Impacto" = para el chofer; "Reuso" = cuánto código actual se aprovecha. El total no premia la idea más "loca", sino la que se puede mostrar mañana.

## Top 3 y por qué

1. **Vuelta Anticipada (24).** Extensión natural del flujo; encarna el agente que actúa antes, reutiliza todo y se entiende en 15 segundos.
2. **Cobro Hoy (22).** Ata viaje, plata y reputación; abre un modelo de ingresos real con factoring.
3. **Subasta Invertida (22).** La demo más visual; invierte la narrativa y reutiliza la negociación en modo "sell-side".

*(El Índice de Precio Justo queda cuarto: es la mejor idea de datos, pero necesita una demo más larga para lucirse.)*

## Guiones de demo (2 minutos cada uno)

### A. Vuelta Anticipada
- **0:00-0:15** "La vuelta se decide cuando el camión ya está vacío; nosotros antes de salir."
- **0:15-0:35** El chofer: "Mañana salgo a San Antonio con cemento, vuelvo vacío, mínimo 350 lucas."
- **0:35-0:55** El agente: "Te armé la vuelta: Rancagua 17:00 y Santiago 18:30; te reservo la primera." El mapa dibuja la cadena.
- **0:55-1:20** Llama al shipper, negocia 440→415 y deja la reserva en el timeline.
- **1:20-1:40** Segunda opción; km vacíos bajan de 115 a 8.
- **1:40-2:00** Confirma por voz; "+$780.000, -107 km, -86 kg CO2". Cierre: "trabajó antes de que el chofer pidiera nada".
- **Construir:** estado `planificando`, parser de viaje futuro, timeline y dos mensajes semilla.
- **Simular:** fecha futura, calendario del shipper y reserva.

### B. Cobro Hoy
- **0:00-0:15** "El chofer espera 30-60 días y los factores no ven su historial (supuesto)."
- **0:15-0:35** Se confirma el viaje con voz, geocerca y transcript.
- **0:35-0:55** El agente arma el pasaporte: 12 viajes, 96% puntual, cero disputas, score 78.
- **0:55-1:15** "Puedes cobrar $415.000 hoy; comisión 2,8%". El jurado pulsa "cobrar hoy".
- **1:15-1:35** Pago simulado; score 82; próxima comisión 2,1%.
- **1:35-2:00** Compara con chofer sin historial (4,5%). Cierre: "reputación portable = crédito más barato".
- **Construir:** `reputacion.py`, score sobre SQLite, cotizador y tarjeta.
- **Simular:** 40 viajes, liquidación y partner.

### C. Subasta Invertida
- **0:00-0:15** "El chofer compite por cargas y regala su vuelta. Hoy la vuelta se subasta."
- **0:15-0:30** "Libre en San Antonio a las 16:00, vuelvo a Santiago, mínimo 350."
- **0:30-0:50** El agente publica; tres ofertas: $380k, $395k, $410k.
- **0:50-1:15** Llama al postor A; B y C suben hasta $445k.
- **1:15-1:35** Cierra con C en $445.000 (+27% sobre el mínimo).
- **1:35-2:00** Confirma por voz; "+$95.000 vs. base". Cierre: "no mendigó carga: vendió su capacidad".
- **Construir:** subasta, panel de postores, timer y negociación "sell-side".
- **Simular:** tres shippers con urgencia y techo.

---

**Nota:** cifras, empresas y teléfonos son ficticios; nada mueve dinero ni llama a personas reales.
