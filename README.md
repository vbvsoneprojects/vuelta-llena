# Vuelta Llena

Despachador con IA para camioneros independientes: escucha al chofer, lee los grupos de cargas,
elige la que calza con su vuelta, negocia el precio por teléfono y le confirma por voz.

## v2: el despachador vive en WhatsApp

Las plataformas de carga existen, pero el camionero no las usa. Por eso no hay app: **todo pasa por WhatsApp,
hablando**. El número de quien escribe ya es su identidad (WhatsApp lo verificó).

- **Camionero:** manda una nota de voz con las medidas y el peso de su camión, dice dónde está y adónde va,
  y recibe las cargas que **caben en su camión y en su ruta**. Elige con una palabra ("la 1", "todas").
  Pregunta "¿cuántos pedidos tengo?" y el bot le dice cuánto lleva, cuánto le queda libre (kg y m³) y si
  sigue buscando para llenarlo.
- **Proveedor:** describe su carga ("5 toneladas de fertilizante de Rancagua a San Antonio, pago 400 lucas").
  El bot le dice cuántos camioneros pueden llevarla, les avisa al tiro y le manda las ofertas a medida que
  llegan. Elige con un número o pide "busca más". También tiene una **plataforma web** para gestionar varias
  cargas.
- **Confianza:** el RUT se valida de verdad (dígito verificador) y cada oferta trae un semáforo
  (consultas a SII y a vehículos con encargo por robo: simuladas en esta versión).

| Página | Para qué |
|---|---|
| `http://localhost:8000/landing` | Landing de presentación con escenas 3D (Three.js incluido en `dashboard/vendor`, funciona sin internet) |
| `http://localhost:8000/whatsapp` | Simulador: dos celulares (camionero y proveedor) + actividad en vivo y camiones |
| `http://localhost:8000/proveedor` | Plataforma del proveedor: sus cargas, ofertas en vivo, aceptar y buscar más |
| `http://localhost:8000/` | Dashboard v1 (grupo de WhatsApp + negociación por teléfono) |

### Conectar WhatsApp real (Twilio Sandbox, ~15 min)

1. En Twilio: *Messaging → Try it out → Send a WhatsApp message*. Cada celular del equipo manda el código
   `join <palabra>` al número del sandbox.
2. `ngrok http 8000` y copia la URL https en `PUBLIC_BASE_URL` del `.env`.
3. En el sandbox, *When a message comes in* = `<PUBLIC_BASE_URL>/whatsapp/webhook` (método POST).
4. En `.env`: `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_FROM=whatsapp:+14155238886`.
5. Para notas de voz (entrada y respuesta hablada): `MOCK_VOICE=false`, `ELEVENLABS_API_KEY` y
   `ELEVENLABS_VOICE_ID`.

Los mensajes reales aparecen también en el simulador (se eligen en el selector de cada celular). Los
camioneros y proveedores simulados de la demo (+56 9 0000 xxxx, ficticios) nunca reciben WhatsApp real.
Limitaciones del sandbox: solo responde a números que hicieron `join`, y fuera de 24 h desde el último
mensaje del usuario WhatsApp exige plantillas aprobadas.

Estado en memoria: reiniciar el servidor (o el botón *Reiniciar demo*) vuelve a los datos de ejemplo.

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
