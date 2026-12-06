# Pitch de 4 minutos: Vuelta Llena

Arma el relato con lo que ya existe en las ramas: la demo de `DEMO.md` (rama `alvaro`), la evidencia de `docs/contexto-y-evidencia.md`, el análisis de jurado de `investigacion/05-jurado.md` y la visión del flujo completo de `maxi/`. Cada cifra lleva su atribución. Lo que no está verificado no se dice como hecho.

**Principio:** en la fase de mesas el jurado compara con otro equipo en poco tiempo. Gana quien muestra el problema, hace funcionar el flujo en vivo y es honesto con lo que es simulado.

## Reparto de roles (de `DEMO.md`)

| Quién | Rol |
|---|---|
| Alvaro | El chofer. Cuenta la historia en primera persona y usa el botón de voz |
| Cristóbal | La voz del agente: explica en pantalla lo que pasa por dentro. Plan B si algo falla |
| Felipe | Cliente 1: publica la carga que se negocia, en el grupo de Telegram |
| Maximiliano | Cliente 2: publica una carga incompleta y que va en dirección contraria |

## Guion minuto a minuto

| Tiempo | Quién | Qué se dice y se muestra |
|---|---|---|
| **0:00 a 0:35** | Alvaro | **El problema, con una persona.** "Un transportista nos contó que el problema no es mover la carga, es coordinarse: el camión llega y la carga no está, o al revés. Y cuando descarga, vuelve vacío." Un dato: el 92% de la carga en Chile va en camión (DF, nov 2026) y los combustibles acumulan +53,5% en el año (INE). *Mientras habla, Maximiliano y Felipe publican en el grupo.* |
| **0:35 a 1:05** | Alvaro | **Por qué lo que existe no alcanza.** "Hay plataformas de carga, pero piden que el chofer se siente a usar una web o una app. Y no negocian por él. Nosotros vamos a donde él ya está." Se nombra a la competencia antes de que pregunten: Fleteretorno, SubCargo, Carga.cl. |
| **1:05 a 2:50** | Alvaro y Cristóbal | **La demo en vivo** (la de `DEMO.md`, recortada). Ver abajo. |
| **2:50 a 3:25** | Cristóbal | **Qué hay por dentro y qué es de mentira.** Reglas propias: el agente descarta con explicación, cotiza con costos del viaje y nunca baja del costo ni del mínimo del chofer. Se señala la franja de **supuestos** en pantalla. Se dice sin que pregunten: el diésel es un promedio estimado, los clientes del demo son ficticios, y el canal de hoy es Telegram. |
| **3:25 a 3:50** | Alvaro | **Lo que sigue.** WhatsApp Business (donde ya están los camioneros), evidencia de entrega con foto, cobro del flete, y avisar y reprogramar cuando hay atrasos. |
| **3:50 a 4:00** | Alvaro | **Cierre.** "No somos otra bolsa de carga. Somos el despachador que trabaja para el chofer, y solo tiene que hablar." |

### La demo en 1:45 (recorte de `DEMO.md`)
1. **(15 s)** Cristóbal muestra el grupo en vivo. Maximiliano ya publicó algo incompleto y el agente le pidió los datos que faltan.
2. **(30 s)** Alvaro toca el botón de su pantalla de inicio y habla: *"Quedo libre en Santiago a las tres, vuelvo a San Antonio, refrigerado de 24 pallets, patente HJKL 23"*.
3. **(30 s)** Cristóbal señala el mapa y el ranking: el agente entendió el audio, revisó el grupo y la web, descartó la carga de Maximiliano (dirección contraria) y cotizó el flete de Felipe por costos.
4. **(20 s)** El agente negocia con Felipe en el grupo: él responde `le llego a 320` y la dirección. El agente acepta porque cubre el costo.
5. **(10 s)** Suena "¿Confirmo?" en el botón de Alvaro; él dice "sí". Aparece el comprobante y se mueven los contadores.

## Qué problemas resolvemos (frente a lo que pide el hackathon)

| Criterio | Peso | Lo que mostramos |
|---|---|---|
| **Impacto** | 35% | Usuario concreto (camionero independiente) y dolor respaldado por fuentes públicas. Contadores de km y plata en pantalla, **marcados como estimados y con sus supuestos visibles** |
| **Creatividad** | 25% | El agente actúa solo: lee el grupo, descarta, cotiza, negocia, verifica al cliente y confirma por voz |
| **Funcionalidad** | 25% | Flujo completo de punta a punta en Telegram con voz de ElevenLabs. Modo simulado de respaldo |
| **Complejidad técnica** | 15% | Lógica propia: matching con puntaje, política de precio con piso, cotización por costos y consolidación de cargas. Señales reales si hay claves: grupo de Telegram, Firecrawl y Croma |
| **Track 4** | | Sin computador ni teclado (voz), para el independiente (superpoderes al chico), agente de principio a fin |

## Respuestas a las preguntas probables

1. **¿Esto ya existe?** "Hay bolsas de carga y plataformas, pero piden que el chofer venga a ellas y ninguna negocia el precio por él. Nosotros vamos a su chat y trabajamos de su lado."
2. **¿Leen grupos de WhatsApp?** "Hoy leemos un grupo de Telegram. WhatsApp no permite leer grupos existentes con la API oficial, así que en producción serían grupos propios o reenvío del chofer. Lo decimos desde ya."
3. **¿Es real la negociación?** "El precio lo fija una política determinista, no el modelo de lenguaje: nunca baja del costo del viaje ni del mínimo del chofer. Felipe, que es una persona, responde en vivo."
4. **¿Cómo ganan plata?** "Suscripción baja por chofer o comisión por viaje, todavía sin validar. Más adelante, cobrar el flete el mismo día." *(es una hipótesis, decirlo como tal)*
5. **¿Lo validaron con transportistas?** "El problema nos lo contó un transportista y la evidencia pública lo respalda en parte. No medimos todavía su efecto; es lo siguiente."

## Lo que NO se dice
- "Leemos grupos de WhatsApp" a escala.
- Horas de espera concretas en San Antonio: no hay medición reciente.
- "Nave a la gira y camión esperando" como dato: es el relato de un transportista.
- Que el 30 a 40% de viajes vacíos es una estadística oficial: viene del blog de una bolsa de cargas, y se dice "según Carga.cl".
- Que está validado con el rubro.

## Antes de subir al escenario
- [ ] Ensayar el recorrido completo dos veces seguidas, con cronómetro.
- [ ] Video de respaldo grabado.
- [ ] Alvaro con el botón de voz en la pantalla de inicio y probado.
- [ ] Volumen alto en los celulares (el agente responde en audio).
- [ ] Cristóbal con el dashboard en modo grupo real, reiniciado y en pantalla completa.
- [ ] Confirmar que Railway despliega la rama con lo último, y que `DIESEL_CLP_LITRO` no quedó en el valor viejo (1050).
- [ ] Si Telegram o internet fallan: cambiar a "Modo: simulado" y seguir con los mismos pasos.
