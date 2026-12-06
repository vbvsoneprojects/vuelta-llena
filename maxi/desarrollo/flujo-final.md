# Flujo final — Vuelta Llena

**Fecha:** 2026-12-06 | **Estado:** en revisión — para decidir entre los integrantes

## Visión general

Vuelta Llena es un despachador con IA para camioneros independientes en Chile. El chofer habla (nota de voz), el bot lee las ofertas de carga, las cruza con su camión y su ruta, negocia el precio y le confirma. El proveedor publica su carga y recibe ofertas de camioneros cercanos.

**Para la demostración:** solo se consideran dos cosas — la **app mobile (bot)** y la **landing** ("Que tu camión no vuelva vacío"). La v2 WhatsApp simulator NO se considera para la demo.

**Canal:** Telegram para ahora (demo/prueba). WhatsApp para el futuro — la verificación de WhatsApp Business se demora mucho. Dejar en claro que el futuro es WhatsApp solamente.

**Scope:** gremio independiente primero. Gremios grandes después, con investigación legal.

## Los actores

| Actor | Qué hace | Cómo se identifica |
|---|---|---|
| **Camionero** | Registra su camión, dice dónde está y adónde va, recibe cargas, acepta o negocia, recibe la carga, entrega la carga | Número de teléfono (verificado por el canal) |
| **Proveedor** | Publica una carga, recibe ofertas, elige, recibe la evidencia, acusa recibo | Número de teléfono (verificado por el canal) |
| **Bot** | Entiende, valida, matchea, cotiza, negocia, confirma, guarda evidencia | Número del canal |

## El flujo completo

```
┌─────────────────────────────────────────────────────────────────┐
│ 1. CAMIONERO registra su camión (por voz o texto)               │
│    "13,6 metros, 2,5 de ancho, 2,6 de alto, 28 toneladas"       │
│    Bot: "Anoté tu camión seco: 88,6 m³ y 28.000 kg"             │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ 2. CAMIONERO dice dónde está y adónde va                        │
│    "Estoy en Chillán y vuelvo a Santiago"                       │
│    Bot: "Anotado. ¿Dónde estás ahora y para dónde vas?"         │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ 3. PROVEEDOR publica su carga                                   │
│    "1.000 cajas de zapatillas, 6.000 kg, 4,5 m³, Rancagua →     │
│     San Antonio, $1.000.000, hoy 15:00"                         │
│    Bot: "📦 Publiqué tu carga P-XXX: ..."                       │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ 4. BOT verifica cabida (peso + m³ + tipo + exclusivo + desvío)  │
│    ¿Cabe en el camión? ¿Está en la ruta?                        │
│    Si NO: "No cabe en tu camión"                                │
│    Si SÍ: continúa                                              │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ 5. BOT envía oferta al camionero                                │
│    "🔔 Nueva carga en tu ruta: 1.000 cajas de zapatillas,        │
│     6.000 kg, 4,5 m³, Rancagua → San Antonio, hoy 15:00         │
│     Paga: $1.000.000                                            │
│     Gasto del viaje: $100.000 (diésel $48.000, peajes $15.000,   │
│     operación $37.000)                                          │
│     Origen: Rancagua → Destino: San Antonio                     │
│     ACEPTA / RECHAZA / NEGOCIA"                                 │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ 6. CAMIONERO responde                                           │
│    "acepto" → continúa                                          │
│    "no" → "Ok, la dejo pasar"                                   │
│    "$900.000" → negocia (bot acepta si es mayor que el mínimo)  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ 7. BOT notifica al proveedor                                    │
│    "🚛 Juan Pérez aceptó tu carga P-XXX por $900.000           │
│     Hola. Soy el Camionero que le llevará su carga."           │
│    (chat automático se crea en Telegram)                        │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ 8. BOT confirma al camionero                                    │
│    "✅ ¡Confirmado! Juan Pérez aceptó: 1.000 cajas de           │
│     zapatillas, 6.000 kg, Rancagua → San Antonio, por $900.000"│
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ 9. CAMIONERO recibe la carga                                    │
│    Camionero saca foto + le habla al bot                        │
│    Bot captura: fecha/hora real, foto, carga, ruta              │
│    Bot guarda en SQLite + archivo local                         │
│    Bot envía al proveedor: fecha, foto, carga, ruta,            │
│    camionero, proveedor                                         │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ 10. CAMIONERO entrega la carga                                  │
│     Camionero saca foto + le habla al bot                       │
│     Bot captura: fecha/hora real, foto, carga, ruta             │
│     Bot guarda en SQLite + archivo local                        │
│     Bot envía al proveedor: fecha, foto, carga, ruta,           │
│     camionero, proveedor                                        │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│ 11. PROVEEDOR acusa recibo                                      │
│     Proveedor responde "sí" o "recibo"                         │
│     Bot registra la confirmación                                │
└─────────────────────────────────────────────────────────────────┘
```

## La máquina de estados

```
idle
  │
  ▼
escuchando (camionero habla)
  │
  ▼
registro (camión + ubicación + destino)
  │
  ▼
buscando (proveedor publica o carga existente)
  │
  ▼
cabida (¿cabe la carga?)
  │
  ├── NO → esperando_cargas
  │
  └── SÍ → oferta (bot envía al camionero)
            │
            ▼
          aceptacion (camionero responde)
            │
            ├── RECHAZA → esperando_cargas
            │
            ├── NEGOCIA → bot acepta o contraoferta
            │
            └── ACEPTA → confirmacion
                            │
                            ▼
                          evidencia (camionero saca foto)
                            │
                            ▼
                          entrega (camionero llega con carga)
                            │
                            ▼
                          acuse_recibo (proveedor confirma)
                            │
                            ▼
                          confirmado
```

## Qué es real vs simulado vs pendiente

### Real (implementado y verificado)
- Registro de camión por voz (medidas, peso, tipo)
- Publicación de carga (origen, destino, peso, volumen, pallets, precio, fecha, descripción, frío)
- Verificación de cabida (peso + m³ + tipo + exclusivo + desvío)
- Oferta con desglose (diésel, peajes, operación, costo, ganancia, mínimo, dedicado, ahorro)
- Aceptación/rechazo/negociación (sí/no/precio)
- Notificación al proveedor + confirmación
- Semáforo de confianza (RUT real, patente simulada, historial simulado)

### Simulado (no es real, así se indica)
- Patente: "sin encargo por robo (consulta simulada)"
- SII: consultas a SII simuladas
- Historial: viajes y calificación simulados
- Croma/Poder Judicial: consultas simuladas
- Scraping web: Firecrawl real si hay clave; simulado si no

### Pendiente (no existe)
- Captura de evidencia (foto + fecha real)
- Almacenamiento de evidencia (SQLite + archivo local)
- Envío ordenado de evidencia al proveedor
- Acuse de recibo del proveedor
- Chat automático camionero↔proveedor
- Desglose completo del gasto en el mensaje al camionero
- Gremios grandes (no aplica todavía)
- Validaciones de cajas (no aplica — proveedor dice volumen y peso totales)

## Las decisiones del equipo

| # | Decisión | Estado |
|---|---|---|
| 1 | Scope: gremio independiente primero | ✅ Decidido |
| 2 | Canal: Telegram ahora, WhatsApp futuro | ✅ Decidido |
| 3 | Pago: 30 días desde la factura, transferencia bancaria | ✅ Decidido |
| 4 | Negociación: el camionero negocia, el bot acepta si es mayor que el mínimo | ✅ Decidido |
| 5 | Mínimo: el camionero fija, el bot nunca baja | ✅ Decidido |
| 6 | Evidencia: foto + fecha real del sistema | ✅ Decidido |
| 7 | Almacenamiento: SQLite + archivo local | ✅ Decidido |
| 8 | Envío: en orden (fecha, foto, carga, ruta, camionero, proveedor) | ✅ Decidido |
| 9 | Acuse de recibo: proveedor confirma con 'sí' o 'recibo' | ✅ Decidido |
| 10 | Validaciones: todo, breve y claro | ✅ Decidido |
| 11 | Cajas: el proveedor dice volumen y peso totales | ✅ Decidido |
| 12 | Gremios grandes: no aplica todavía | ✅ Decidido |

## El roadmap

### Fase 1: Construir el flujo (lo que falta)
1. Captura de evidencia (foto + fecha real)
2. Almacenamiento de evidencia (SQLite + archivo local)
3. Envío ordenado de evidencia al proveedor
4. Acuse de recibo del proveedor
5. Chat automático camionero↔proveedor
6. Desglose completo del gasto en el mensaje al camionero

### Fase 2: Validar con el equipo
1. Revisar el flujo con los integrantes
2. Probar con datos reales (camionero demo + proveedor demo)
3. Ajustar el formato del mensaje

### Fase 3: WhatsApp (futuro)
1. Verificación de WhatsApp Business
2. Migrar de Telegram a WhatsApp
3. Dejar en claro que el futuro es WhatsApp solamente

## Preguntas para el equipo

1. ¿El flujo es claro? ¿Algo falta?
2. ¿El formato del mensaje es correcto?
3. ¿La máquina de estados es correcta?
4. ¿El roadmap es viable?
5. ¿Qué priorizar primero?
