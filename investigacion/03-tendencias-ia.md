# Tendencias IA 2025–2026 para "Vuelta Llena"

Consulta: 5 dic 2026. Precios y cuotas publicados esa fecha. "(supuesto)" = no verificable en fuentes públicas.

## Tabla de decisión

| Tema | Tecnología | Qué permite | Horas | Costo | Demo 2 min | Riesgo |
|---|---|---|---|---|---|---|
| Voz | ElevenLabs Agents + Twilio | Llamada saliente, barge-in, tools, es | 3–5 | US$0,08/min + LLM/telefonía; 15 min free | Sí | Acento chileno |
| Voz alt. | ConversationRelay / OpenAI Realtime | Pipeline propio o voz a voz | 6–12 | US$0,07/min o gpt-live ~US$0,05/min | Sí | Plomería/costo |
| Negociación | LLM + política determinista | Ancla, concesiones, BATNA | 2–3 | Centavos/llamada | Sí | Filtrar el mínimo |
| Docs/DTE | VLM + sandbox DTE | Foto→JSON; guía 52 | 2–3 lectura; 4–8 real | US$1,50/1k OCR; sandbox gratis | Sí/parcial | Certificados/folios |
| WhatsApp | Groups API oficial | Grupos ≤8, cuenta verificada; no lee existentes | 0 (simulador) | Gratis | No | Ban si no oficial |
| Rutas | Google Routes / ORS | ETA, tráfico, multiparada | 2–3 | 10k/mes; ORS 2k/día | Sí | Cuotas |
| Finanzas | Khipu/Fintoc/Flow | Link, transferencia, webhook | 2–4 | 0,69–2,89% | Sí | Onboarding |
| Protocolos | MCP / A2A | Exponer cargas a agentes | 2–3 | Gratis | Sí | Nicho |
| CO₂ | GLEC/ISO 14083 | Recibo de emisiones evitadas | 1 | Gratis | Sí | Certificar |

## 1. Voz en tiempo real

ElevenLabs Agents cuesta US$0,08/min (STT+TTS; LLM y telefonía aparte), da 15 min gratis y se conecta nativo a Twilio; soporta tools, interrupciones y workflows ([pricing](https://elevenlabs.io/pricing/agents), [docs](https://elevenlabs.io/docs/agents-platform/overview)). Twilio ConversationRelay cobra US$0,07/min; en OpenAI, gpt-live cuesta ~US$0,05/min activo y gpt-realtime se factura por token ([Twilio](https://www.twilio.com/en-us/products/conversational-ai/pricing), [OpenAI](https://developers.openai.com/api/docs/pricing)). Alternativas: Retell US$0,07–0,31/min, Vapi desde US$0,05, Bland US$0,14 ([Bland](https://www.bland.ai/blog/retell-vs-vapi)). El TTS ronda 75–100 ms y la llamada completa 0,5–1 s (supuesto: medir en Santiago). `es-CL` existe en dubbing, pero el acento del agente depende de la voz: clonar 30 s de chileno y probar "cuatrocientas lucas" ([dubbing](https://elevenlabs.io/docs/overview/capabilities/dubbing)).

**Hackathon:** 3–5 h con ElevenLabs nativo; API con free tier; riesgo: acento y latencia de red.

## 2. Negociación autónoma

PNAS analizó 180.000 negociaciones: la calidez cierra más y la dominancia reclama valor ([PNAS](https://www.pnas.org/doi/10.1073/pnas.2521774123)). Arquitectura híbrida: LLM para el diálogo, ofertas deterministas. Ancla = objetivo, BATNA = mínimo, concesiones 40/30/20/10, plazo y paquete precio+hora. Medir cierre, excedente, rondas y resistencia a inyección.

**Hackathon:** 2–3 h reusando `negotiation/policy.py`; centavos por llamada; el LLM nunca fija el precio; riesgo: filtrar el mínimo o aceptar instrucciones del interlocutor.

## 3. Documentos y DTE

La guía de despacho electrónica es obligatoria desde 2020; el SII exige origen, destino y transportista, y actualizó validaciones en 2025–26 ([SII](https://www.sii.cl/factura_electronica/factura_mercado/guia_prov_felect.htm)). Hay sandbox de proveedores como Tupana y FacturaLibre para emitir de prueba; producción desde ~0,5 UF/mes (supuesto) ([Tupana](https://www.tupana.ai), [FacturaLibre](https://facturalibre.cl)). Para fotos: el VLM del proveedor LLM existente o Document AI (US$1,50/1k OCR; US$0,10/factura) ([Google](https://cloud.google.com/products/document-ai/pricing)). Pipeline: imagen→JSON→regex RUT/patente/folio→confianza→revisión humana. `LLM_VISION_MODEL` ya está en config.

**Hackathon:** 2–3 h lectura; 1 h DTE mock; 4–8 h emisión real; riesgo: certificados y folios.

## 4. WhatsApp y confianza

La Groups API oficial solo crea grupos nuevos invite-only (máx. 8, cuenta verificada) y **no lee grupos existentes** ([Meta](https://developers.facebook.com/docs/whatsapp/cloud-api/guides/send-messages/groups)); hacerlo con librerías no oficiales arriesga ban. KYC con Incode/RUT (supuesto: cobertura Chile) ([Incode](https://incode.com)); SITCOMEX no tiene API pública documentada (supuesto); firma avanzada exige OTP y trámite. Blockchain: descartar; usar log hash+HMAC y reputación simple.

**Hackathon:** 0 h (el simulador ya existe); integrar 2–3 h; riesgo: prometer lectura de grupos reales.

## 5. Rutas y predicción

Google Routes da 10.000 llamadas gratis/mes; ORS 2.000 direcciones y 500 matrices/día ([Google](https://developers.google.com/maps/billing-and-pricing/pricing), [ORS](https://staging.openrouteservice.org/plans)). Sin historial, no entrenar ML: CLP/km por tipo de camión, descuento por retorno y ETA = ruta + tráfico + tiempo de carga, con intervalo. Datos abiertos: Observatorio Logístico (puertos, fronteras, parque vehicular) ([Observatorio](https://www.observatoriologistico.cl)). Multiparada con waypoints; VRP es sobreingeniería.

**Hackathon:** 2–3 h ETA; 3–5 h predictor heurístico; riesgo: cuotas y falsa precisión.

## 6. Finanzas embebidas

Khipu 0,69% + IVA y abono al día hábil; Fintoc 1,35% ([Khipu vs Fintoc](https://paymentreview.com/comparisons/khipu-vs-fintoc/)); Flow ofrece API con ~2,89% en tarjetas (supuesto) ([Flow](https://www.flow.cl)). Los tres tienen API y modo test. Factoring instantáneo no tiene API self-serve: cotizar con DTE + reputación + concentración de cliente y mostrar descuento. Seguro por viaje sin API pública (supuesto).

**Hackathon:** 2–4 h link de pago; el onboarding real toma días; riesgo: mover dinero real; la demo solo cotiza.

## 7. Sostenibilidad

GLEC/ISO 14083 calcula CO₂e = tonelada-km × intensidad del vehículo ([Shipzero](https://www.shipzero.com/downloads/white-paper-book-and-claim-implementation-guide-logistics)). "Book & Claim" permite monetizar reducciones, pero exige registro y verificación externa.

**Hackathon:** 1 h recibo con factor, método y disclaimer + reporte Scope 3; riesgo: llamarlo certificado; no hay ingreso real en 24 h.

## 8. Tendencias 2026

MCP está estable (spec 2026-07-28) y A2A llegó a v1.0 (mar-2026), ambos bajo Agentic AI Foundation; el comercio agéntico sigue fragmentado (UCP v2026-08-25, ACP beta, AP2 v0.2) ([protocolos](https://eseospace.com/blog/ai-agent-protocols-compared)). Lo útil aquí es voz como interfaz para terreno y agentes con límites verificables, no computer use.

**Hackathon:** 2–3 h servidor MCP con `buscar_cargas` y `negociar`; gratis; riesgo: nicho, pero se ve 2026.

## 5 tecnologías que darían un wow en la demo

1. **Llamada saliente real en español chileno** (ElevenLabs + Twilio): el jurado escucha negociar, con interrupción y tool call que fija el precio. 3–5 h.
2. **Foto de guía → JSON en <5 s**, con confianza por campo y validación de RUT/folio. 2 h.
3. **Negociación agente-contra-agente en split-screen**, con ancla, concesiones y piso determinista. 2 h.
4. **Recibo de CO₂ evitado estilo GLEC** con QR al log de auditoría. 1 h.
5. **Servidor MCP de cargas** para que otro agente consulte y negocie. 2–3 h.

**Evitar:** leer grupos reales de WhatsApp (prohibido o ban), emitir DTE real sin certificados, montar OpenAI Realtime desde cero, blockchain y onboarding real de factoring/seguros. Consumen el día y pueden romper la demo.
