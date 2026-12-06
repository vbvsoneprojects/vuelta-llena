# Ejemplo 1: prueba de voz del camionero

## Escenario
- Camionero manda una nota de voz: "Quedo libre en Santiago a las 15:00, vuelvo a San Antonio, rampla refrigerada de 24 pallets".

## Pasos esperados
1. Telegram recibe la nota de voz.
2. `descargar_archivo` descarga el audio.
3. `transcribir` transcribe (STT en español) — texto limpio, sin comillas.
4. El agente procesa el texto → genera respuesta.
5. `hablar` sintetiza la respuesta (TTS) → nota de voz + texto.
6. El camionero recibe la respuesta.

## Métricas a medir
- Tiempo desde la nota de voz recibida hasta el texto transcrito.
- Tiempo desde el texto procesado hasta la respuesta.
- Total: ¿el camionero espera demasiado?

## Estado
Pendiente de implementación — ver `maxi/desarrollo/`.
