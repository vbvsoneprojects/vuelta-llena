# Agenda y priorización — Camionero

**Fecha:** 2026-12-06 | **Estado:** en investigación — pendientes del usuario

## Problema
El camionero puede aceptar cargas de varios proveedores. El bot debe:
1. **Agendar automáticamente** cada carga que acepta el camionero.
2. **Priorizar por cercanía**: si el camionero acepta carga de Proveedor 1 y Proveedor 2, y Proveedor 2 está más cerca, debe hacer esa carga primero.
3. **Responder preguntas inteligentes**: "¿Cuántas cargas debo entregar hoy?" — el bot debe saber cuántas entregas puede hacer.
4. **Priorizar por atraso**: si el camionero se atrasa, debe priorizar lo que está atrasado.
5. **Gestionar atraso**: qué pasa si el camionero se atrasa o no logra hacer la entrega.

## Cómo funciona el código actual

### Carga y asignación (`bot/consolidacion.py`)
- `pedidos_para_chofer()`: evalúa pedidos abiertos que caben en el camión y en la ruta, ordenados por puntaje (100 - desvío × 0.8 + precio/40 + uso × 20).
- `que_cabe_junto()`: greedy — qué cargas caben juntas en el camión.
- `evaluar()`: rechaza si peso > libre, m³ > libre, tipo incompatible, exclusivo con otras asignadas, desvío > máximo.

### Lo que falta
- **Agenda automática**: no existe. El camionero acepta una carga y no hay agenda.
- **Priorización por cercanía**: no existe. El bot ordena por puntaje, no por cercanía.
- **Preguntas inteligentes**: no existe. El bot no responde "¿Cuántas cargas debo entregar hoy?".
- **Priorización por atraso**: no existe. El bot no detecta atrasos.
- **Gestión de atraso**: no existe. El bot no gestiona atrasos.

## Preguntas pendientes

1. ¿Cómo agrega el bot una carga a la agenda? ¿Al momento de aceptar?
2. ¿Cómo prioriza el bot? ¿Por cercanía? ¿Por atraso? ¿Por ambos?
3. ¿Cómo calcula el bot cuántas entregas puede hacer el camionero hoy?
4. ¿Qué pasa si el camionero se atrasa? ¿El bot avisa al proveedor? ¿El bot reprograma?
5. ¿Qué pasa si el camionero no logra hacer la entrega? ¿El bot registra la falla?
6. ¿Cómo calcula el bot el tiempo de entrega? ¿Basado en distancia? ¿Basado en tiempo estimado?

## Recomendación

### Agenda automática
- Al aceptar una carga, el bot agrega automáticamente a la agenda del camionero.
- La agenda se ordena por cercanía (km al origen).
- La agenda se actualiza cuando el camionero completa una entrega.

### Priorización
- **Por cercanía**: el camionero hace primero la carga más cercana.
- **Por atraso**: si una carga está atrasada, el camionero la prioriza.
- **Ambos**: si hay atraso, se prioriza por atraso; si no, por cercanía.

### Preguntas inteligentes
- "¿Cuántas cargas debo entregar hoy?" → el bot cuenta las cargas en la agenda.
- "¿Cuál es la siguiente?" → el bot muestra la siguiente carga en la agenda.
- "¿Estoy atrasado?" → el bot compara la hora real con la hora estimada.

### Gestión de atraso
- Si el camionero se atrasa, el bot avisa al proveedor.
- Si el camionero no logra hacer la entrega, el bot registra la falla y avisa al proveedor.
- Si el proveedor paga tarde, el bot registra el retraso y avisa al camionero.
