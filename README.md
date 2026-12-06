# Vuelta Llena

**Que el regreso rinda.**

Despachador con IA para camioneros independientes: escucha al chofer, lee los grupos de cargas,
elige la que calza con su vuelta, negocia el precio por teléfono y le confirma por voz.

## Cómo funciona

- **Camionero:** se registra una vez en el bot de Telegram (`/registro`): nombre, RUT validado, licencia
  profesional (se exige A5 para rampla o cama baja), patente, camión, capacidad y rendimiento. Al terminar
  recibe su **botón de voz** y su **asistente directo** para la pantalla de inicio. Después solo dice dónde
  queda libre y adónde vuelve.
- **Asistente de voz:** escucha «Oye Vuelta Llena» de forma continua en el navegador (sin tocar nada) y
  actúa sobre lo que dices. También funciona sin abrir la aplicación: en Telegram, una nota de voz o un
  texto «Oye Vuelta Llena, quiero una carga a San Antonio» ya activa al asistente.
- **Cliente (dueño de la carga):** se registra con empresa y RUT, o los escribe en su aviso. Publica en el
  grupo de cargas; si falta un dato, el bot se lo pide citando el aviso.
- **Agente:** lee el grupo y la web, descarta lo que no calza (con el motivo), verifica a la empresa (RUT +
  fallos judiciales y tributarios vía Croma), cotiza con costos reales (diésel CNE, peajes Ruta 78),
  regatea sin bajar del costo del chofer, le pregunta "¿confirmo?" y deja un comprobante.

| Página | Para qué |
|---|---|
| `/landing` | Presentación del producto (escenas 3D) |
| `/` | Dashboard en vivo (con `?admin=CLAVE` muestra los controles) |
| `/registros?admin=CLAVE` | Choferes y clientes registrados |
| `/boton?t=...` | Botón de voz del chofer (cada chofer lo recibe por el bot) |
| `/asistente?t=...` | Asistente directo: escucha «Oye Vuelta Llena» y actúa sobre lo que dices |

Datos: SQLite en `data/vuelta_llena.db`. En Railway, montar un volumen en `/app/data` para que los
registros no se borren con cada versión nueva.

## Correrlo (1 comando)

```bash
python -m venv .venv && .venv\Scripts\pip install -r requirements.txt   # solo la primera vez
cp .env.example .env                                                     # solo la primera vez
.venv\Scripts\python run.py                                              # abre http://localhost:8000
```

Con `MOCK_LLM=true`, `MOCK_VOICE=true` y `MOCK_CALLS=true` (valores por defecto), **todo funciona sin
internet ni claves**, salvo las teselas del mapa. Este es el plan B de la demo.

Tests: `.venv\Scripts\python -m pytest -q`  ·  Prueba de punta a punta con el servidor arriba: `python scripts/e2e.py`

## Módulos

| Carpeta | Qué hace |
|---|---|
| `app/` | FastAPI, contratos Pydantic (`models.py`), bus SSE, orquestador (`agent.py`), geografía, SQLite |
| `extraction/` | mensaje → carga y chofer → perfil. LLM compatible con OpenAI, con respaldo automático por reglas (`mock_parser.py`) |
| `matching/` | motor determinista: filtros duros + puntaje 0–100 con explicación |
| `negotiation/` | política de precios (nunca baja del mínimo) + contraparte simulada; fase 3: agente de voz ElevenLabs |
| `voice/` | STT y TTS de ElevenLabs (fase 2) |
| `simulator/` | 80 mensajes semilla ficticios + reproductor en vivo |
| `sources/` | fuente 2: avisos de carga en la web abierta (Firecrawl Search + Scrape), mismo extractor |
| `verification/` | antecedentes del dueño de la carga en el Poder Judicial (Croma) |
| `whatsapp/` | canal WhatsApp del chofer vía Twilio (Sandbox en la demo) |
| `dashboard/` | página de 3 columnas (HTML/JS/CSS, Leaflet) |

## Configurar servicios reales

- **LLM**: `MOCK_LLM=false`, `LLM_BASE_URL`, `LLM_API_KEY`, `LLM_MODEL`. Si el LLM falla o devuelve JSON inválido, se usa el parser por reglas.
- **ElevenLabs** (fase 2/3): `ELEVENLABS_API_KEY`, `ELEVENLABS_VOICE_ID`, `ELEVENLABS_AGENT_ID`.
- **Firecrawl** (scraping web): `FIRECRAWL_API_KEY`, `MOCK_SCRAPING=false`. Solo páginas públicas; se excluyen redes sociales y sitios con sesión.
- **Croma**: `CROMA_API_KEY`, `MOCK_CROMA=false`.
- **Twilio + ngrok** (fase 3/4): `ngrok http 8000`, copiar la URL en `PUBLIC_BASE_URL`. Las llamadas reales solo van a los celulares del equipo (`TEAM_PHONE_*`).

## Guion de demo (2 minutos)

1. **(15 s) El problema.** "Un chofer descarga en Santiago y vuelve 115 km vacío a San Antonio. Las cargas existen, pero están en grupos de WhatsApp con 300 mensajes que no puede leer manejando."
2. **(15 s) Grupo en vivo.** Pulsar *Iniciar grupo*. Se ve cómo la IA separa cargas, spam y duplicados, y entiende "400 lucas" o "sn antonio".
3. **(20 s) El chofer habla.** Pulsar *Grabar audio del chofer*. El agente arma su perfil y lee el resto del grupo de corrido.
4. **(20 s) Matching.** Mostrar el mapa y el ranking: cada carga trae puntaje y explicación. Abrir "ver descartadas": "requiere cama baja", "dirección contraria".
5. **(30 s) Negociación.** El agente llama al dueño de la carga, pide 440 y cierra en 415. Nunca baja del mínimo.
6. **(10 s) Confirmación.** El agente le habla al chofer, el chofer dice "sí" y suben los contadores: km evitados, plata y CO₂.
7. **(10 s) Truco para el jurado:** pedirle a alguien del jurado que escriba una carga en el campo del grupo (por ejemplo "necesito reefer buin a sn antonio 20 pallets 450 lucas hoy 17:00") y mostrar cómo entra al ranking.

Todos los nombres, empresas y teléfonos del simulador son ficticios.
