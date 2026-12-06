# Demo oficial · Vuelta Llena (3 minutos)

URL pública: https://web-production-399ecf46.up.railway.app
Bot: @Vueltallena_demo_bot · Grupo de Telegram: "Cargas Zona Central"

## Roles

| Quién | Qué hace | Dónde |
|---|---|---|
| **Alvaro** | Presenta y habla todo el pitch | Al frente, con el control del PC |
| **Felipe** | Es el **cliente** (dueño de la carga) | Celular, grupo de Telegram |
| **Maximiliano** | Es el **chofer** | Celular, chat privado con el bot |
| **Cristóbal** | Opera el PC y es el plan B | PC con el dashboard (link de administrador) |

## Antes de subir al escenario (10 min antes)

1. Cristóbal abre el dashboard con el link de administrador, en pantalla completa (F11), y verifica **"Modo: grupo real"**.
2. Cristóbal pulsa **Reiniciar demo** para que la pantalla quede limpia.
3. Felipe y Maximiliano tienen los textos listos en las notas del celular, para copiar y pegar:
   - Felipe, carga: `Buin a San Antonio, 20 pallets de cerezas, refrigerado, hoy 17:00, pago 400 lucas`
   - Felipe, contraoferta: `le llego a 420`
   - Felipe, dirección: `Bodega 5, Buin`
   - Maximiliano: nota de voz diciendo *"Quedo libre en Santiago a las tres, vuelvo a San Antonio, refrigerado 24 pallets, mínimo 350 lucas, patente HJKL 23"* (o el mismo texto escrito si hay ruido).
4. Prueba de conexión: Maximiliano manda `/start` al bot y debe recibir respuesta.
5. Celulares con volumen alto y sin modo silencio (la respuesta del agente llega en audio).

## Guion (3:00)

**0:00–0:30 · El problema (Alvaro)**
"Un camionero descarga en Santiago y vuelve vacío a San Antonio. Las cargas para la vuelta existen, pero están enterradas en grupos de WhatsApp con cientos de mensajes. Para encontrarlas tiene que leer y negociar mientras maneja. Vuelta Llena es un despachador con IA que hace ese trabajo por él."
→ *Mientras habla, Felipe publica su carga en el grupo. En pantalla aparece "carga detectada".*

**0:30–2:00 · Demo en vivo (Alvaro narra, los demás actúan)**
1. "Felipe es un exportador que necesita camión; acaba de publicar su carga como lo haría en cualquier grupo."
2. "Maximiliano es el chofer; va manejando, así que solo manda un audio." → *Maximiliano manda la nota de voz.*
3. "El agente lo entendió, revisó el grupo y la web, verificó al cliente en el Poder Judicial y eligió la mejor carga." → *señalar mapa y ranking.*
4. "Ahora negocia solo: le pide 440 lucas a Felipe, en el grupo real." → *Felipe responde `le llego a 420` y luego `Bodega 5, Buin`.*
5. "420 está sobre el mínimo del chofer, así que acepta. Nunca baja de lo que el chofer pidió." → *a Maximiliano le llega un audio: "¿Confirmo?". Dice "sí".*
6. "Cierra con el cliente, le avisa quién llega y deja un comprobante de tarifa pactada con pago a 30 días." → *señalar el comprobante y los contadores.*

**2:00–2:40 · Por qué es distinto (Alvaro)**
"El camionero no instala nada ni aprende nada: habla por su chat. El agente no solo busca: negocia, verifica al cliente y deja la tarifa por escrito, que es lo que hoy le falta para cobrar y para que le paguen las horas de espera. Una vez que cierra un viaje, deja de buscar: no compromete al chofer dos veces."

**2:40–3:00 · Cierre (Alvaro)**
"Hoy lo mostramos en Telegram por las restricciones de prueba de WhatsApp; en producción es el mismo agente en un número oficial de WhatsApp Business. Está publicado y funcionando: escaneen el QR y sean el chofer."

## Si algo falla (Cristóbal)

- **Felipe no alcanza a responder:** el bot espera 2,5 minutos; Alvaro sigue narrando.
- **Internet o Telegram caído:** Cristóbal pulsa **"Modo: grupo real"** para volver a **simulado**, pulsa **Iniciar grupo** y luego el **micrófono** del celular dibujado en pantalla. El mismo flujo corre con datos de ejemplo.
- **Todo caído:** mostrar el video de respaldo (grabación de pantalla de una demo completa).

## Entrega (antes de las 13:00)

- [ ] Repositorio público: https://github.com/vbvsoneprojects/vuelta-llena (rama `alvaro`)
- [ ] URL pública funcionando
- [ ] Video de respaldo de 1–2 minutos (grabación de pantalla + celulares)
- [ ] Descripción corta del proyecto (ver README)
