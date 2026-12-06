# Vuelta Llena v2: el despachador que vive en tu WhatsApp

## La tesis (lo que aprendimos validando)

Plataformas de carga **ya existen** (Carga.cl, TotalCarga, FleteRetorno, QAPAQ…), pero **el camionero no
las usa ni las conoce**: el chofer con el que hablamos no había escuchado de ninguna. El problema no es que
falte otra plataforma, es la **adopción**. Hacer otra página web es "más de lo mismo".

El chofer no tiene computador arriba del camión, tiene mala señal y está todo el día manejando. Cuando se
baja del camión, lo primero que hace es **mirar el celular**. Ahí tenemos que estar.

> **No le pedimos que entre a nuestra plataforma. Le llevamos todas las plataformas a su WhatsApp, y solo
> tiene que hablar.**

## Cómo funciona (para el chofer)

1. **Se registra en 10 segundos.** Le escribe al bot por WhatsApp o Telegram. El número del que escribe *ya
   es su identidad* (WhatsApp lo verificó). Si necesita registrarse con otro número, recibe un código de
   verificación ahí mismo.
2. **Habla, no escribe.** Manda una nota de voz: *"Oye, hoy voy a Chillán y vuelvo vacío. ¿Qué tienes?"*.
   Si no hay señal, WhatsApp la manda sola cuando vuelve.
3. **El agente pregunta solo lo que falta.** *"¿Dónde estás ahora? ¿Qué camión llevas?"*
4. **En menos de 5 minutos le responde con audio:** *"Hay un viaje en Ñuble: 20 pallets a San Antonio,
   ofrecen $380.000 y otro dueño de carga ofrece $410.000. El dueño de carga está verificado. ¿Aceptas?"*
5. **Acepta o rechaza con una palabra.** El agente negocia, confirma y le manda los datos del viaje.

## Cómo funciona (para el dueño de la carga)

Escribe o manda un audio al mismo bot: *"Necesito un camión con rampla para mañana, de Buin a San Antonio"*.
El agente busca choferes **cerca** y disponibles, y les avisa de forma masiva por su canal.

## De dónde salen las cargas (la oferta)

- **Agregador:** subagentes que van a buscar las cargas publicadas en las plataformas que ya existen y las
  centralizan. El chofer ve todo junto, sin conocer ninguna de ellas.
- **Nuestro propio canal:** los dueños de carga publican directo en el bot.
- **Grupo propio:** un grupo o canal nuestro (WhatsApp o Telegram) donde el bot participa. **No** nos metemos
  a los grupos privados de los choferes: tienen información personal, mucha conversación que no sirve y
  es un tema de privacidad.

## Confianza: que no lo estafen ni le roben el camión

Antes de recomendar un viaje, el agente revisa al dueño de la carga con fuentes públicas (RUT válido,
inicio de actividades en el SII, historial en nuestra red) y muestra un **semáforo de confianza**. Ofertas
falsas y robos de camión son un dolor real: es algo que una página pasiva no hace.

## Lo que ya está construido y se reutiliza

| Pieza | Estado |
|---|---|
| Entender mensajes de carga ("400 lucas", "sn antonio") y separar el spam | Hecho (`extraction/`) |
| Entender lo que dice el chofer (origen, destino, camión) | Hecho (`extraction/perfil.py`) |
| Matching con puntaje y explicación | Hecho (`matching/`) |
| Negociación con precio mínimo | Hecho (`negotiation/`) |
| Voz: transcribir audio y responder hablando (ElevenLabs) | Hecho (`voice/`) |
| Panel web | Hecho; pasa a ser **secundario** (panel del operador o del jurado) |

## Lo que hay que construir

1. **Canal de mensajería** (el corazón de la demo): bot que recibe texto y notas de voz y responde con audio.
2. **Registro e identidad** por número de teléfono.
3. **Agregador de cargas** de varias fuentes (en la demo: una fuente real si se puede, el resto simulado).
4. **Lado del dueño de la carga**: publicar por el bot y avisar a choferes cercanos.
5. **Semáforo de confianza** del dueño de la carga.

## Pitch en una frase

> "Las plataformas de carga existen, pero el camionero no las usa. Nosotros no le pedimos que use otra:
> le llevamos todas las cargas a su WhatsApp, y solo tiene que hablar."
