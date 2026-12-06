# Reglas de negocio — qué es real, qué es simulado, qué es pendiente

**Fecha:** 2026-12-06 | **Estado:** en investigación — pendientes del usuario

## Real (implementado y verificado)
- **RUT**: dígito verificador (módulo 11) — `bot/confianza.py`.
- **Registro de camión**: medidas, peso, tipo — `bot/nlu.py` + `bot/motor.py`.
- **Publicación de carga**: origen, destino, peso, volumen, pallets, precio, fecha, descripción, frío — `bot/nlu.py` + `bot/motor.py`.
- **Verificación de cabida**: peso + m³ + tipo + exclusivo + desvío — `bot/consolidacion.py`.
- **Oferta con desglose**: diésel, peajes, operación, costo, ganancia, mínimo, dedicado, ahorro — `bot/tarifas.py`.
- **Aceptación/rechazo/negociación**: sí/no/precio — `bot/motor.py`.
- **Notificación al proveedor + confirmación**: quién aceptó, quién lleva la carga — `bot/motor.py`.
- **Semáforo de confianza**: RUT real, patente simulada, historial simulado — `bot/confianza.py`.

## Simulado (no es real, así se indica)
- **Patente**: "sin encargo por robo (consulta simulada)".
- **SII**: consultas a SII simuladas.
- **Historial**: viajes y calificación simulados.
- **Consultas a fuentes públicas**: Croma/Poder Judicial simuladas.
- **Scraping web**: Firecrawl real si hay clave; simulado si no.

## Pendiente (no existe)
- **Captura de evidencia** (foto/audio) de recepción y entrega.
- **Almacenamiento de evidencia** (fecha, foto, carga, ruta, camionero, proveedor).
- **Envío ordenado de evidencia al proveedor**.
- **Acuse de recibo** del proveedor.
- **Pago del flete** (¿cuándo paga? ¿cómo?).
- **Chat automático camionero↔proveedor** (mensaje inicial "Hola. Soy el Camionero que le llevará su carga").
- **Desglose completo del gasto del viaje** en el mensaje al camionero (diésel, peajes, operación, tag, otros gastos).
- **Gremios grandes**: legalidad, autorización, contratos.
- **Validaciones de cajas**: modelo de unidad (cajas, sacos, bultos, palets).

## Reglas de negocio (actual)
- **El LLM conversa, la política fija el piso**: nunca baja del mínimo.
- **El bot pregunta lo que falta**: nunca asume datos que no tiene.
- **Los datos ficticios**: todos los nombres, empresas, RUT, patentes y teléfonos son ficticios (+56 9 0000 xxxx).
- **El semáforo de confianza**: RUT real, patente simulada, historial simulado — el texto lo dice.

## Preguntas pendientes
1. ¿Cuándo paga el proveedor? (día, 30 días, factura)
2. ¿Se negocia la tarifa? (¿el camionero negocia? ¿el bot negocia?)
3. ¿Qué validaciones? (¿hacia el proveedor? ¿hacia el camionero?)
4. ¿Gremio independiente o grande? ¿Ambos?
5. ¿Qué pasa con la evidencia? (¿legal? ¿almacenamiento? ¿envío?)
