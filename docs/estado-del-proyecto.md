# Estado del proyecto: todas las ramas en un solo lugar

Recopilado el 6 de diciembre de 2026, ~03:00, a partir de las ramas `main`, `pipejo`, `alvaro`, `cristobal`, `landing-3d` y `maxi`. Los datos de mercado y su estado de verificación están en `docs/contexto-y-evidencia.md`; la investigación de mercado e ideas del equipo está en `investigacion/`.

Lo que dice este documento sale de leer los archivos de cada rama. **No se ejecutó ningún servicio real** (Twilio, ElevenLabs, Telegram, Croma, Firecrawl): lo único que se corrió fue la suite de pruebas (52 pasan, todas en modo simulado) y la importación de la app.

Plazo de entrega según el prompt del hackathon: **domingo 6 de diciembre a las 13:00**. Publicar el post con evidencia a las 11:00 y entregar a las 12:00.

---

## 1. Resumen en cinco líneas

1. Hay **un producto con dos motores** que conviven en el mismo repo: el **agente V1** (dashboard, grupo de Telegram, negociación) y el **bot V2** (WhatsApp, plataforma del proveedor, consolidación de cargas). Hoy no comparten cotización ni identidad.
2. La **demo oficial** ya está escrita y asignada por roles (`DEMO.md`): Alvaro es el chofer, Cristóbal la voz del agente, Felipe y Maximiliano los clientes.
3. Hay **tres relatos distintos** del producto en el repo (sección 4). Conviene fijar uno antes del pitch.
4. Dos modelos de **precio** se contradicen: el chofer fija su mínimo (decisión de Maxi) contra el agente que cotiza por costos y el cliente no pone precio (cambio de Alvaro, 02:54).
5. Lo que **falta** para llegar bien: video de respaldo, post público, cifras de la landing y la calculadora con supuestos revisados, y cerrar los cabos sueltos de la agenda y los atrasos.

---

## 2. Mapa de ramas

| Rama | Autor | Último cambio | Qué aporta | Estado |
|---|---|---|---|---|
| `main` | equipo | 01:14 | Base en vivo en Railway: Telegram, grupo real, Render/Railway, vista pública con `ADMIN_TOKEN` | Es la que despliega la URL pública, según `DEMO.md`. No verifiqué qué rama tiene conectada Railway |
| `alvaro` | Alvaro | 02:54 | Demo oficial, formatos guiados, carga tomada, voz ElevenLabs, el cliente sabe quién es el chofer, cotización por costos, botón de voz (`/boton`) | La más avanzada: 6 commits sobre `main` y ya incluye la landing |
| `pipejo` | Felipe | | Todo `main` + `alvaro` + documentos de contexto, evidencia y este estado | Local, 22 commits sin subir. Ver sección 8 |
| `landing-3d` | cuenta `fleonnn` | 02:10 | Landing con escenas 3D (Three.js) en `/landing` | **Ya está integrada** vía `alvaro`. Solo falta un arreglo menor de `document.fonts.ready` en `landing.js` |
| `cristobal` | Cristóbal | 02:17 | Borrador `docs/propuesta-api-unica.md` (un solo punto de entrada para el bot) | Solo documento, sin código. Parte de `main`, no tiene el bot V2 |
| `maxi` | Maxi | 02:55 | Espacio propio: bot V2 y plataforma del proveedor, agentes, skills, flujo BPMN, 32 decisiones cerradas y 7 pendientes | Su README pide integrar con `main` después, con revisión del equipo. Su `central.md` está desactualizado (describe `pipejo` como "solo docs") |

---

## 3. Qué hay construido

### Agente V1 (dashboard y grupo de Telegram)
| Módulo | Qué hace |
|---|---|
| `extraction/` | Mensaje a carga y chofer a perfil. LLM con respaldo por reglas. `formatos.py`: pide los datos que faltan con un formato guiado |
| `matching/engine.py` | Filtros duros + puntaje 0 a 100 con explicación de cada descarte |
| `matching/costos.py` | Cotiza el flete con km, petróleo, peajes (TAG), desgaste y tiempo del chofer; nunca baja del costo ni del mínimo |
| `negotiation/` | Política de precio y negociación por Telegram con el dueño de la carga |
| `channels/telegram.py` | Canal del chofer y lectura del grupo real de Telegram |
| `channels/boton.py` | Enlace personal firmado: página con un botón gigante para hablar, instalable en la pantalla de inicio; responde con voz y botones SÍ / NO |
| `sources/web.py` | Avisos de carga de la web abierta (Firecrawl), solo páginas públicas |
| `verification/croma.py` | Antecedentes del dueño de la carga en el Poder Judicial (Croma) |
| `voice/` | Transcribir y sintetizar con ElevenLabs; quita emojis y no sintetiza textos largos |
| `dashboard/` | Panel de 3 columnas con mapa, ranking y llamada; landing 3D en `/landing` |

### Bot V2 (WhatsApp y plataforma del proveedor, lo construyó Maxi)
| Módulo | Qué hace |
|---|---|
| `bot/motor.py` | Máquina de conversación (608 líneas) |
| `bot/nlu.py` | Entiende español chileno por reglas, LLM opcional |
| `bot/consolidacion.py` | Verifica cabida (peso, m³, tipo, exclusivo, desvío) y arma camiones llenos con varios pedidos |
| `bot/tarifas.py` | Cotización con desglose (diésel, peajes, operación, ganancia) |
| `bot/confianza.py` | Semáforo de confianza: RUT real, patente e historial simulados |
| `bot/canal.py`, `bot/api.py` | Salida por WhatsApp con voz; webhook de Twilio; simulador de dos celulares; plataforma del proveedor |

### Real y simulado (según `maxi/desarrollo/reglas-negocio.md`)
- **Real:** dígito verificador del RUT, registro de camión, publicación de carga, verificación de cabida, oferta con desglose, aceptación o negociación, notificación al proveedor.
- **Simulado y declarado como tal:** patente, consultas al SII, historial y calificación, parte de las consultas a fuentes públicas. Firecrawl y Croma son reales solo si hay clave; sin ella son simulados.
- **No existe todavía:** captura y envío de evidencia (foto y fecha), acuse de recibo, pago del flete, chat automático camionero a proveedor, validaciones de unidad (cajas, sacos, bultos).

---

## 4. Tres relatos del producto en el repo

| Dónde | Relato | Qué dice el chofer |
|---|---|---|
| `README.md`, landing, `investigacion/05` | **"Copiloto del chofer"**: el agente lee grupos de cargas, elige, negocia y confirma por voz. Foco en la vuelta vacía (Vuelta Anticipada) | "No instalo nada, hablo" |
| `investigacion/06-concepto-v2.md` | **"Llevamos todas las plataformas a tu WhatsApp"**: agregador de cargas y registro por teléfono, sin grupos privados | "No usaba ninguna plataforma" |
| `maxi/desarrollo/flujo-final.md` | **Despacho de punta a punta con evidencia**: camionero registra camión, proveedor publica, bot verifica cabida, oferta, negociación, foto de recepción y entrega, acuse del proveedor | Dos lados: camionero y proveedor |

Son compatibles si se cuentan como capas (antes, durante y después del viaje), pero hoy el pitch, la landing y el demo mezclan las tres.

**Contradicción que hay que resolver:** la landing y el README dicen "lee los grupos de WhatsApp... todo por WhatsApp", pero:
- el demo oficial usa un grupo de **Telegram**, y `DEMO.md` lo explica por las restricciones de prueba de WhatsApp;
- `investigacion/05` advierte que "leemos grupos de WhatsApp a escala" **no se puede defender**, porque la API oficial no lee grupos existentes;
- `investigacion/06` dice que no se entra a grupos privados de choferes, por privacidad.

La frase que sí se sostiene en el demo es: *"el agente lee el grupo de cargas, hoy en Telegram; el siguiente paso es WhatsApp Business"*.

---

## 5. Tensiones y datos que no cuadran

| # | Tema | Qué dice cada lado | Qué hacer |
|---|---|---|---|
| 1 | **Quién fija el precio** | Maxi (N3): "el camionero fija el mínimo; el bot nunca baja de ahí". Alvaro (02:54): "el cliente ya no pone precio; el agente cotiza con costos y nunca baja del costo del viaje ni del mínimo del chofer" | Decidir un solo modelo. Las dos reglas pueden convivir (piso = mayor entre costo y mínimo), pero hay que decirlo explícito |
| 2 | **Dos cotizadores** | `matching/costos.py` (petróleo 1.050/L, 2,6 km/L, TAG 140/km, desgaste 380/km, hora chofer 18.000, margen 25%) y `bot/tarifas.py` (operación 650/km, peaje 45/km). Dan números distintos para el mismo viaje | Elegir uno para el demo, o unificarlos. En `app/config.py` se separaron los nombres (`PEAJE_TAG_CLP_KM`) para no pisarse |
| 3 | **Precio del diésel** | El código usa **$1.050/L** como referencia. `investigacion/01` usa **$1.559/L** (ChileTransportistas, 11-2026) y el INE reporta +53,5% en combustibles a octubre de 2026 | Actualizar el supuesto o declarar que es antiguo. Con $1.050 se subestima el costo del viaje |
| 4 | **Rendimiento** | El código usa 2,6 km/L cargado. Un informe del Observatorio Logístico (2020, antiguo) da 2 a 2,3 km/L | Marcar como supuesto editable |
| 5 | **Dos webhooks de Twilio** | `/webhooks/whatsapp` (V1) y `/whatsapp/webhook` (V2). Twilio apunta a una sola URL | Decidir cuál queda activo (pregunta abierta de Cristóbal) |
| 6 | **Dos identidades** | El bot V2 usa el teléfono como clave de todo; Telegram no entrega teléfono | Propuesta de Cristóbal: clave opaca por canal (`wa:+569…`, `tg:123`) |
| 7 | **Estado en memoria** | `bot/store.py` guarda usuarios y pedidos en memoria; se pierden al reiniciar | Persistir en SQLite o asegurar que el demo no reinicie |
| 8 | **Sin autenticación en el bot V2** | Según Cristóbal, `/api/wa/mensaje` acepta cualquier teléfono y se puede suplantar a otro usuario. Esto es lo que leyó él en `pipejo`; no lo verifiqué | Revisar antes de exponer la URL pública a más gente |
| 9 | **Cifras de la landing** | 92% de la carga por camión (DF), +53,5% combustibles (INE): coinciden con fuentes. El 30–40% de vuelta vacía y los $45.000–$160.000 por viaje vienen de un blog de una bolsa de cargas (Carga.cl) y están **atribuidos**, no son estadística oficial | Mantener la atribución en pantalla y en el pitch |
| 10 | **"Pago a 30 días"** | Maxi lo cerró como decisión (P1) porque es lo más común. Es una decisión de diseño, no un dato verificado | No presentarlo como hecho de mercado |

---

## 6. Qué falta (de las ramas y del hackathon)

### Entrega (según el prompt y `DEMO.md`)
- [ ] Video de respaldo de 1 a 2 minutos.
- [ ] Post público con evidencia (publicar 11:00, entregar 12:00).
- [ ] Descripción corta del proyecto.
- [ ] URL pública funcionando, y confirmar qué rama tiene desplegada Railway.
- [ ] Ensayo completo de la demo de 3 minutos, dos veces seguidas.
- [ ] Verificar que el repositorio tiene la versión que se va a mostrar (`main` o la rama elegida).

### Producto (cabos sueltos de `maxi/Preguntas.md`)
- **Sin respuesta (7 grupos):** qué pasa si el camionero o el proveedor no responden (tiempo de espera), si dan datos incorrectos, si el bot falla, si no llega la evidencia, si el proveedor no confirma el recibo.
- **Agenda y atrasos (A1 a A6):** agenda automática, prioridad por cercanía y por atraso, cuántas entregas puede hacer hoy, qué pasa si se atrasa. Esto es en la práctica la idea "Synchro" (reprogramar ante un retraso) y hoy no existe en el código.
- **Evidencia, pago y chat camionero a proveedor:** marcados como "pendiente" en `reglas-negocio.md`.

### Validación con personas reales
Sigue sin hacerse. Las decisiones de Maxi (32 cerradas) están marcadas como "decisión de Maxi", no como validadas con transportistas. Con 3 llamadas se confirman la espera, el costo por hora y si el flujo les sirve (ver sección 8 de `contexto-y-evidencia.md`).

### Riesgos de demo (de `investigacion/05`)
Internet y mapa, telefonía y latencia, el LLM, WhatsApp real, que el jurado escriba un mensaje que no se parsee, tiempo de 3 minutos, estado sucio entre ensayos. Plan B ya previsto en `DEMO.md`: cambiar a "Modo: simulado" y tener el video.

---

## 7. Qué decidir como equipo (en orden de impacto)

1. **Qué relato se cuenta** (sección 4). Propuesta: copiloto del chofer en el pitch; el flujo con evidencia y el proveedor como "lo que sigue".
2. **Un solo modelo de precio** y un solo cotizador para el demo (tensiones 1 y 2).
3. **Qué motor se demuestra:** V1 (Telegram, dashboard, botón de voz) como dice `DEMO.md`, con el V2 como visión, o integrar el V2 en la demo.
4. **Qué rama es la oficial:** hoy `alvaro` tiene lo más nuevo y `main` es lo desplegado. Falta decidir cuándo y quién integra.
5. **Qué se dice sobre WhatsApp y los grupos** (contradicción de la sección 4).
6. **Qué supuestos de costo se muestran en pantalla** y con qué etiqueta (tensiones 3 y 4).

## 8. Estado del repositorio

- `pipejo` local contiene todo `main`, todo `alvaro` (incluida la landing) y los documentos de `docs/`. Pasan las 52 pruebas en Python 3.10; el proyecto pide 3.12 y no se probó con esa versión.
- Hubo conflictos al unir ramas, resueltos a mano: `.env.example`, `app/agent.py` (el `await` a `twilio_wa.enviar` y el bloque de Telegram), `dashboard/index.html`, `voice/stt.py`, `voice/tts.py` y `app/config.py` (se renombró `PEAJE_CLP_KM` de Alvaro a `PEAJE_TAG_CLP_KM`). Conviene que cada autor revise su parte.
- `maxi` y `cristobal` **no** están integradas en `pipejo`, a propósito (ver sección 2).
- La rama `pipejo` del repo del proyecto no tiene estos merges todavía.
