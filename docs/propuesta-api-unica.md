# Propuesta: una API única para el cerebro del bot

Estado: **borrador para discutir con el equipo** (Álvaro, fleonnn). No hay código escrito ni merge hecho.
Base analizada: rama `origin/pipejo` (carpeta `bot/`, `voice/`, `whatsapp/twilio_wa.py`, `app/main.py`, `tests/test_bot.py`). Solo lectura: no ejecuté nada.
Supuesto: "el bot de Álvaro" es la carpeta `bot/` (el test usa `nombre="Álvaro"`). Corríjanme si no.

## Objetivo
Que WhatsApp, Telegram y una app con voz usen el mismo motor: entra un mensaje o un audio del chofer, sale la respuesta.

## Cómo está hoy
**Lo bueno:** `motor.recibir(tel, texto, nombre, es_audio, audio)` solo necesita un identificador y un texto. La conversación vive en el servidor (`Usuario.pendiente`) y hay un lock por usuario, así que los clientes pueden ser muy delgados.

**Lo que acopla el motor a WhatsApp:**
1. **La salida es un efecto secundario.** `recibir()` no devuelve nada. `_decir()` llama a `canal.enviar()`, que guarda en `store.chats`, publica en el bus y manda por Twilio. Nadie puede "recoger" la respuesta de su turno.
2. **Hay mensajes a terceros.** Cuando un chofer ofrece, el motor le escribe al proveedor; cuando entra una carga, avisa a choferes cercanos. Una API pura de pregunta y respuesta no alcanza: hacen falta *pushes*.
3. **El audio está duplicado.** El STT vive en el webhook de Twilio y en `/api/wa/audio`; el TTS está dentro de `canal.enviar`. El audio sale como `/audio/x.mp3` relativo y solo WhatsApp lo convierte en URL pública.
4. **La identidad es el teléfono.** `Usuario.telefono` es la clave en todo (pedidos, ofertas, locks) y lo verificó WhatsApp. Telegram no entrega teléfono; una app tampoco.
5. **El formato es de WhatsApp:** emoji y `*negrita*`. Existe `para_voz()` para el audio.

## Propuesta: un punto de entrada, `atender()`

```python
# bot/gateway.py
class Entrada(BaseModel):
    canal: Literal["whatsapp", "telegram", "app"]
    usuario_id: str             # id propio del canal: +569..., chat_id, uuid de la app
    nombre: str = ""
    texto: str | None = None
    audio: bytes | None = None  # el adaptador lo baja; el core hace el STT
    audio_mime: str = ""
    mensaje_id: str = ""        # MessageSid / update_id, para no procesar reintentos dos veces
    quiere_voz: bool | None = None

class MensajeSalida(BaseModel):
    para: str                   # usuario destino (puede ser otro, si es un aviso)
    texto: str                  # para pantalla
    texto_voz: str              # salida de para_voz()
    audio_url: str | None       # TTS ya generado
    sugerencias: list[str] = [] # botones: ["Sí","No"], ["1","2","3"] (salen de u.pendiente)

class Salida(BaseModel):
    mensajes: list[MensajeSalida]   # respuestas para quien escribió
    estado: dict                    # rol, qué espera el bot

async def atender(e: Entrada) -> Salida: ...
```

`atender()` resuelve o crea el usuario, transcribe el audio si viene (con `audio_no_entendido` de respaldo) y llama a `motor.recibir`.

**Idea clave para no reescribir los `_decir`:** una variable de contexto (`contextvar`) recoge, durante el turno, lo que el motor le dice a quien escribió. Todo lo dirigido a otro usuario, o enviado fuera de turno (por ejemplo las respuestas simuladas con `sleep`), se entrega como push al canal de ese usuario. En la práctica, `canal.enviar` pasa de "mandar por Twilio" a "entregar al router". Las ~40 llamadas a `_decir` no cambian.

```python
class Canal(Protocol):          # un adaptador por canal
    async def enviar(self, usuario: Usuario, msg: MensajeSalida) -> None: ...
```
El router elige el canal por el prefijo de `usuario_id` o por `Usuario.canal_preferido`.

## Superficie HTTP

| Ruta | Para qué |
|---|---|
| `POST /api/v1/mensaje` | JSON `Entrada` con texto → `Salida` (app y pruebas) |
| `POST /api/v1/audio` | multipart con el audio del chofer → `Salida` con `audio_url` (app con voz: un viaje, audio entra y audio sale) |
| `GET /api/v1/eventos` | SSE o WebSocket con los pushes del usuario (reusa el bus) |
| `POST /canales/whatsapp` | webhook de Twilio: valida firma, baja el media, arma `Entrada`, responde 200 y procesa en segundo plano |
| `POST /canales/telegram` | webhook de Telegram: valida el secreto `X-Telegram-Bot-Api-Secret-Token`, baja el `voice`, responde con botones desde `sugerencias` |

Las rutas actuales (`/api/wa/*`, `/whatsapp/webhook`) pasan a ser envoltorios finos del mismo `atender()`, así que el simulador y los tests siguen funcionando.

WhatsApp y Telegram necesitan responder rápido al webhook y contestar después; la app puede esperar la respuesta síncrona. `quiere_voz` evita pagar ElevenLabs cuando un cliente no lo necesita.

## Identidad (lo más delicado)
1. **Corto plazo:** `telefono` pasa a ser una clave opaca con prefijo (`wa:+569…`, `tg:123`, `app:uuid`). Casi todo el motor la trata como texto.
2. **Donde sí debe ser un teléfono real:** `asignar()` comparte el teléfono entre chofer y proveedor, y `twilio_wa.enviar` lo necesita. Hace falta `Usuario.contacto`: el teléfono real si se conoce, o "escríbele por este chat".
3. **Largo plazo:** vincular canales con un código OTP por WhatsApp o con "compartir contacto" de Telegram. El lock por usuario debe ser por usuario unificado, para que dos canales no procesen en paralelo.

## Riesgos observados al leer el código
- **Sin autenticación en lo nuevo:** `/api/wa/mensaje` acepta cualquier `tel`, así que cualquiera puede hacerse pasar por otro. Una API pública necesita firma de Twilio, secreto de Telegram y token en la app.
- **Se perdió la cola del Sandbox de Twilio:** en `main`, `twilio_wa.py` encola con 3,1 s entre mensajes; en `pipejo` el envío es directo y `canal.enviar` manda texto y nota de voz seguidos. Con el Sandbox (1 mensaje cada 3 s) el segundo puede fallar.
- **Dos webhooks en `pipejo/app/main.py`:** `/webhooks/whatsapp` (V1, `agente`) y `/whatsapp/webhook` (V2, `bot`). Twilio apunta a una sola URL: hay que decidir cuál manda.
- **Estado solo en memoria** (`Store`): usuarios y pedidos se pierden al reiniciar. Convendría persistir en SQLite (`app/db.py` ya existe).
- **Reintentos:** Twilio y Telegram reenvían mensajes; hay que deduplicar por `mensaje_id`.
- **Contacto compartido:** `asignar()` entrega el teléfono de cada parte a la otra; con más canales conviene que sea con consentimiento.

## Orden de implementación
1. `gateway.atender()`, captura de turno con `contextvar` y `/api/v1/mensaje`, con el webhook de WhatsApp migrado. Sin cambio de comportamiento: los tests de `test_bot.py` deberían seguir pasando.
2. `/api/v1/audio` con el STT unificado y SSE de pushes (ya sirve para la app con voz).
3. Adaptador de Telegram, con botones desde `sugerencias`.
4. Identidad unificada, autenticación, persistencia y deduplicación.

## Para acordar antes de tocar código
1. **Dónde vive el trabajo.** `main` no tiene `bot/`; vive solo en `pipejo`. Cristóbal trabaja en la rama `cristobal` (sale de `main`). Para implementar esto hay que traer `pipejo`, con un merge que resolverá `sources/web.py`, `app/agent.py` y la falta de `scripts/check.py` y `tests/conftest.py`.
2. **Quién edita `bot/` ahora.** Álvaro y fleonnn siguen modificándolo; hay que definir quién toca `motor.py` y `canal.py` para no pisarse (el paso 1 modifica `canal.py` y agrega `gateway.py`).
3. **Qué webhook de Twilio queda activo** (V1 o V2) y si el dashboard V1 sigue siendo parte de la demo.
4. **Si se persiste el estado** antes o después de sumar Telegram y la app.
5. **Alcance de la app con voz:** si es web (el navegador graba) o móvil, porque cambia el formato de audio que llega.
