# Central — Lo que tiene cada rama (2026-12-06)

**Propósito:** tener en un solo lugar todo lo que tiene cada rama, para que Maxi pueda decidir qué considerar y qué no.

**Para la demostración:** solo se consideran la **app mobile (bot)** y la **landing** ("Que tu camión no vuelva vacío"). La v2 WhatsApp simulator NO se considera para la demo.

## Resumen de ramas

| Rama | Estado | Qué tiene |
|---|---|---|
| `main` | ✅ En vivo (Railway) | Telegram, Railway/Render, grupo real, servicios reales, QR, vista pública con ADMIN_TOKEN |
| `pipejo` | ✅ Docs | Contexto y evidencia verificada en `investigacion/` |
| `alvaro` | ✅ Guía de demo | DEMO.md con roles, El cliente sabe quién es el chofer, Formatos guiados, Voz con ElevenLabs |
| `cristobal` | ✅ Borrador | Propuesta de API única para el motor del bot (`docs/propuesta-api-unica.md`) |
| `landing-3d` | ✅ Landing | Landing con escenas 3D (Three.js) en `/landing` |
| `maxi` | ✅ Espacio de trabajo | v2 (bot/), agentes/, skills/, desarrollo/, Preguntas.md |

## Lo que Maxi NO tiene pero debería considerar

### De `alvaro` (guía de demo)
- **DEMO.md con roles**: Alvaro chofer, Cristóbal voz del agente, Felipe y Maximiliano clientes
- **El cliente sabe quién es el chofer**: confirmación al dueño con ficha del chofer (nombre, camión, capacidad, patente)
- **Formatos guiados**: el agente pide los datos que faltan con un formato de ejemplo
- **Voz con ElevenLabs**: limpia emojis, no sintetiza textos largos
- **Tope de 12 s** para la búsqueda web

### De `cristobal` (propuesta de API)
- **Propuesta de API única**: `atender()` como punto de entrada — WhatsApp, Telegram y una app con voz usan el mismo motor
- **El audio está duplicado**: STT vive en el webhook de Twilio y en `/api/wa/audio`; TTS está dentro de `canal.enviar`
- **La identidad es el teléfono**: `Usuario.telefono` es la clave en todo; Telegram no entrega teléfono

### De `landing-3d` (landing)
- **Landing con escenas 3D**: página de presentación con el problema, cómo funciona, confianza y cómo probar la demo
- **Three.js incluido** en `dashboard/vendor`, funciona sin internet

### De `pipejo` (docs)
- **Contexto y evidencia verificada** en `investigacion/`
- **Diferenciación frente a webs de carga**

## Lo que Maxi tiene (v2)

### v2 — Bot de WhatsApp + plataforma del proveedor
- `bot/motor.py`: motor de conversación (608 líneas)
- `bot/nlu.py`: NLU por reglas en español chileno con LLM opcional
- `bot/consolidacion.py`: motor de asignación (camión lleno con varios pedidos)
- `bot/tarifas.py`: cotización con desglose (diésel, peajes, operación, ganancia)
- `bot/confianza.py`: semáforo de confianza (RUT real, patente simulada)
- `bot/store.py`: estado en memoria con datos de demo
- `bot/canal.py`: salida por WhatsApp real (texto + audio vía ElevenLabs)
- `bot/api.py`: webhook Twilio + simulador de dos celulares + plataforma del proveedor

### Espacio de trabajo de Maxi
- `agentes/`: operador-flujo-carga, validador-legal, captura-evidencia
- `skills/`: flujo-carga, cabida-exacta, evidencia-entrega
- `desarrollo/`: flujo-final.md, validaciones-cabida.md, legalidad-gremios.md, reglas-negocio.md, agenda-priorizacion.md, validaciones-flujo.md, flujo-bpmn.html
- `Preguntas.md`: 32 preguntas cerradas, 7 abiertas

## Lo que Maxi NO tiene pero debería considerar (de otros)

| Tema | De | Recomendación |
|---|---|---|
| DEMO.md con roles | alvaro | Considerar — la demo oficial con roles asignados (Alvaro chofer, Cristóbal voz del agente, Felipe y Maximiliano clientes) |
| API única para el bot | cristobal | Considerar — propuesta de API para el motor del bot (`atender()` como punto de entrada) |
| Landing 3D | landing-3d | Considerar — página de presentación con Three.js en `/landing` |
| Fichas del chofer | alvaro | Considerar — el cliente sabe quién es el chofer (ficha en confirmación) |
| Formatos guiados | alvaro | Considerar — el agente pide datos faltantes con formato de ejemplo |
| Voz con ElevenLabs | alvaro | Considerar — limpia emojis, no sintetiza textos largos |
| Contexto y evidencia | pipejo | Considerar — investigación verificada en `investigacion/` |
| Tope de 12 s para búsqueda web | alvaro | Considerar — límite de tiempo para la búsqueda web |
| El cliente sabe quién es el chofer | alvaro | Considerar — confirmación al dueño con ficha del chofer |

## Lo que Maxi tiene que las otras ramas NO tienen

| Tema | De | Recomendación |
|---|---|---|
| v2 (bot/) | maxi | El bot de WhatsApp + plataforma del proveedor — no está en main |
| Agentes propios | maxi | operador-flujo-carga, validador-legal, captura-evidencia |
| Skills propias | maxi | flujo-carga, cabida-exacta, evidencia-entrega |
| Preguntas.md | maxi | 32 preguntas cerradas, 7 abiertas |
| Flujo BPMN | maxi | flujo-bpmn.html — modelo visual del flujo |
| Agenda y priorización | maxi | Agenda automática, priorización por cercanía/atraso/urgencia |
| Validaciones y cabos sueltos | maxi | Validaciones en cada paso del flujo |
| Búsqueda inteligente | maxi | Solo cargas que quepan, con preguntas (¿cabe? ¿es conveniente? ¿cuánto gano? ¿cuánto pierdo?) |

## Decisiones del equipo

| # | Decisión | Estado |
|---|---|---|
| 1 | Scope: gremio independiente primero | ✅ Decidido |
| 2 | Canal: Telegram ahora, WhatsApp futuro | ✅ Decidido |
| 3 | Pago: 30 días desde la factura, transferencia bancaria | ✅ Decidido |
| 4 | Negociación: el camionero negocia, el bot acepta si es mayor que el mínimo | ✅ Decidido |
| 5 | Mínimo: el camionero fija, el bot nunca baja | ✅ Decidido |
| 6 | Evidencia: foto + fecha real del sistema | ✅ Decidido |
| 7 | Almacenamiento: SQLite + archivo local | ✅ Decidido |
| 8 | Envío: en orden (fecha, foto, carga, ruta, camionero, proveedor) | ✅ Decidido |
| 9 | Acuse de recibo: proveedor confirma con 'sí' o 'recibo' | ✅ Decidido |
| 10 | Validaciones: todo, breve y claro | ✅ Decidido |
| 11 | Cajas: el proveedor dice volumen y peso totales | ✅ Decidido |
| 12 | Gremios grandes: no aplica todavía | ✅ Decidido |
| 13 | Búsqueda inteligente: solo cargas que quepan | ✅ Decidido |
| 14 | Agenda automática: agrega al aceptar, ordena por cercanía, prioriza por atraso y urgencia | ✅ Decidido |
| 15 | Proveedor urgente: prioriza carga con más rapidez | ✅ Decidido |
