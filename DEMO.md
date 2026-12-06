# Demo oficial · Vuelta Llena (3 minutos)

URL pública: https://web-production-399ecf46.up.railway.app
Bot: @Vueltallena_demo_bot · Grupo de Telegram: "Cargas Zona Central"

## Roles

| Quién | Rol | Dónde |
|---|---|---|
| **Alvaro** | **El chofer** y quien cuenta la historia en primera persona | Su celular, chat privado con el bot |
| **Cristóbal** | **La voz del agente**: explica en la pantalla lo que el agente hace por dentro, y es el plan B | PC proyectando el dashboard (link de administrador, F11) |
| **Felipe** | **Cliente 1**: exportador con una buena carga | Su celular, grupo de Telegram |
| **Maximiliano** | **Cliente 2**: publica incompleto y paga poco | Su celular, grupo de Telegram |

La idea: Alvaro vive el problema como camionero, Cristóbal muestra el "cerebro" del agente en pantalla, y Felipe y Maximiliano son el mercado real.

## Textos listos (copiar en las notas del celular)

- **Maximiliano**, 1er mensaje (incompleto a propósito): `necesito camión quilicura a san antonio`
- **Maximiliano**, cuando el bot le pida datos: `18 pallets de vino, hoy 16:30, pago 300 lucas`
- **Felipe**, su carga: `Buin a San Antonio, 20 pallets de cerezas, refrigerado, hoy 17:00, pago 400 lucas`
- **Felipe**, cuando el bot le ofrezca precio: `le llego a 420`
- **Felipe**, cuando le pida la dirección: `Bodega 5, Buin`
- **Alvaro**, nota de voz: *"Quedo libre en Santiago a las tres, vuelvo a San Antonio, refrigerado de 24 pallets, mínimo 350 lucas, patente HJKL 23"*
- **Alvaro**, cuando le pregunte si confirma: *"sí"*

La carga de Maximiliano paga 300, bajo el mínimo del chofer, así que el agente la descarta y explica por qué. La de Felipe es la que se negocia.

## 10 minutos antes

1. Cristóbal: dashboard en **"Modo: grupo real"** → **Reiniciar demo** → F11.
2. Alvaro manda `/start` al bot: debe responder.
3. Celulares con volumen alto (el agente responde en audio).

## Guion (3:00)

**0:00–0:25 · Alvaro (como camionero)**
"Soy camionero. Hoy descargué en Santiago y tengo que volver a San Antonio. Si vuelvo vacío, pierdo plata y el día. Las cargas existen, pero están perdidas en grupos con cientos de mensajes, y yo voy manejando."
→ *Mientras habla: Maximiliano manda su mensaje incompleto y Felipe publica su carga.*

**0:25–0:45 · Cristóbal (pantalla)**
"Este es el grupo de cargas, real, en vivo. Maximiliano publicó algo incompleto: el agente le pidió los datos que faltan, con un formato. Felipe publicó una carga completa: detectada."
→ *Maximiliano responde con los datos.*

**0:45–1:50 · La demo**
1. Alvaro: "Yo no leo nada. Solo le hablo a mi despachador." → *manda la nota de voz, en vivo.*
2. Cristóbal: "El agente entendió el audio, revisó el grupo y la web, y verificó a los clientes en el Poder Judicial. Descartó la carga de Maximiliano porque paga bajo el mínimo del chofer, y eligió la de Felipe." → *señalar mapa y ranking.*
3. Cristóbal: "Ahora negocia solo, en el grupo real: le pide 440." → *Felipe responde `le llego a 420` y luego `Bodega 5, Buin`.*
4. Cristóbal: "420 está sobre el mínimo, así que acepta. Nunca baja de lo que pidió el chofer."
5. A Alvaro le llega el audio "¿Confirmo?" → Alvaro levanta el celular y dice **"sí"**.
6. Cristóbal: "Cierra con el cliente, le dice quién llega y con qué patente, y deja un comprobante de tarifa pactada con pago a 30 días." → *señalar el comprobante y los contadores.*

**1:50–2:35 · Alvaro (por qué es distinto)**
"Yo no instalé nada ni aprendí nada: hablé por mi chat. El agente no solo busca: negocia, verifica al cliente y deja la tarifa por escrito, que es lo que hoy me falta para cobrar a tiempo y para que me paguen la espera. Y cuando cierra un viaje, deja de buscar: no me compromete dos veces."

**2:35–3:00 · Cierre (Alvaro)**
"Hoy lo mostramos en Telegram por las restricciones de prueba de WhatsApp. En producción es el mismo agente en un número oficial de WhatsApp Business, donde ya estamos los camioneros. Está publicado y funcionando: escaneen el QR y sean el chofer."

## Si algo falla (Cristóbal)

- **Felipe no alcanza a responder:** el bot espera 2,5 minutos; Cristóbal sigue explicando la pantalla.
- **Se cae internet o Telegram:** Cristóbal cambia a **"Modo: simulado"**, pulsa **Iniciar grupo** y luego el **micrófono** del celular dibujado en pantalla. Corre el mismo flujo con datos de ejemplo.
- **Todo caído:** mostrar el video de respaldo.

## Entrega (antes de las 13:00)

- [ ] Repositorio: https://github.com/vbvsoneprojects/vuelta-llena
- [ ] URL pública funcionando
- [ ] Video de respaldo de 1–2 minutos
- [ ] Descripción corta del proyecto
