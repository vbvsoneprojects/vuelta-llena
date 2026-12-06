# Flujo de carga — análisis de viabilidad y pendientes

**Fecha:** 2026-12-06 | **Autor:** Maxi | **Estado:** en investigación — pendientes del usuario

## Flujo propuesto por Maxi

1. Camionero registra su camión por voz (datos exactos: volumen, peso, tipo).
2. Proveedor publica la carga (descripción, volumen, peso, origen, destino, precio).
3. El bot verifica si la carga cabe en el camión.
4. Si cabe: el bot envía al camionero la oferta (descripción, volumen, peso, paga, gasto del viaje con desglose, origen → destino, ACEPTA / RECHAZA / NEGOCIA).
5. Si el camionero ACEPTA: el bot notifica al proveedor quién aceptó; camionero recibe confirmación; se crea el chat automático entre camionero y proveedor con mensaje inicial.
6. Camionero recibe la carga: saca evidencia → le habla al bot → el bot captura fecha + evidencia y la guarda → envía al proveedor.
7. Camionero llega con la carga: mismo flujo (evidencia de entrega).
8. Proveedor acusa recibo correcto.

## Viabilidad con el código actual

### ✅ Existe (implementado)
- **Registro de camión por voz** (`bot/nlu.py` `camion()`, `bot/motor.py` `_registrar_camion`): medidas, peso, tipo. El bot pregunta lo que falta ("las medidas o los m³", "cuánto peso puedes llevar").
- **Publicación de carga** (`bot/motor.py` `_publicar`, `bot/nlu.py` `pedido()`): origen, destino, peso, volumen, pallets, precio, fecha, descripción, frío.
- **Verificación de cabida** (`bot/consolidacion.py` `evaluar()`): peso + m³ + tipo de camión + exclusivo + desvío.
- **Oferta con desglose** (`bot/tarifas.py` `cotizar()`): diésel, peajes, operación, costo del tramo, ganancia, mínimo, dedicado, ahorro.
- **Aceptación/rechazo/negociación** (`bot/motor.py` `_chofer_elige`, `_ofertar`): sí/no/precio.
- **Notificación al proveedor** (`bot/motor.py` `asignar()`): quién aceptó, confirmación al camionero.
- **Semáforo de confianza** (`bot/confianza.py`): RUT real (dígito verificador), consultas simuladas.

### ⚠️ Parcial (falta adaptar)
- **Mensaje de oferta al camionero**: el mensaje actual incluye descripción, kg, m³, ruta, fecha, paga, resumen (km, litros, parte del camión, hora de retiro) y ficha de confianza — pero NO incluye el desglose completo del gasto del viaje (diésel, peajes, operación, tag, otros gastos) ni el tri-opción ACEPTA/RECHAZA/NEGOCIA de la forma pedida.
- **Chat automático camionero↔proveedor**: no existe. El bot envía mensajes al proveedor ("Su WhatsApp: {telefono}") pero no crea un chat automático con mensaje inicial.
- **Evidencia de recepción/entrega**: no existe en ningún lado. El v1 tiene un comprobante (folio, tarifa pactada, plazo pago) pero no captura evidencia (foto/audio) ni fecha real del sistema.
- **Acuse de recibo**: no existe.

### ❌ No existe
- **Captura de evidencia** (foto/audio) de recepción y entrega.
- **Almacenamiento de evidencia** (fecha, foto, carga, ruta, camionero, proveedor).
- **Envío ordenado de evidencia al proveedor**.
- **Acuse de recibo correcto** del proveedor.
- **Pago del flete** (¿cuándo paga el proveedor? ¿cómo?).
- **Gremios grandes**: no hay nada. El producto está enfocado en gremio independiente.

## Pendientes a definir por Maxi

1. **¿Cuándo paga el proveedor?** (día, 30 días, factura, etc.)
2. **¿Se puede negociar la tarifa?** (¿el camionero negocia con el proveedor? ¿el bot negocia? ¿solo sí/no?)
3. **¿Qué validaciones?** ¿Hacia el proveedor (RUT, empresa) o desde el proveedor hacia otro proveedor (Proveedor 1 → Proveedor 2)?
4. **¿Gremio independiente o gremio grande?** ¿Se enfoca en uno o ambos?
5. **¿Qué pasa con gremios grandes?** (empresas con flota propia y contratos) ¿El bot debe rechazar cargas no autorizadas?
6. **¿Qué es legal para gremios grandes?** (contratos, autorización, evidencia legal)

## Documentos relacionados
- `validaciones-cabida.md` — validación de cabida exacta, modelo de cajas
- `legalidad-gremios.md` — gremio independiente vs gremio grande, legalidad
- `reglas-negocio.md` — qué es real, qué es simulado, qué es pendiente

## Recomendación
El flujo es **viable en su núcleo** (registro → publicación → cabida → oferta → aceptación → confirmación) con cambios menores. La parte de **evidencia y entrega** es la mayor brecha — requiere nueva infraestructura (captura de foto/audio, almacenamiento, envío al proveedor). Los gremios grandes son un scope nuevo que requiere investigación legal antes de implementar.
