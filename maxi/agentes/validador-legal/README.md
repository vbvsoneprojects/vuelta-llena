# Agente: validador legal y de cumplimiento

Evalúa la legalidad del flujo para gremios grandes (empresas con flota propia) y define los límites del enfoque independiente.

## Alcance
- ¿Qué es legal y qué no cuando un camionero independiente lleva carga de una empresa?
- ¿Cuándo aplica el gremio independiente vs el gremio grande (empresas con contratos propios)?
- Validación RUT y semáforo de confianza (existe en `bot/confianza.py`).
- ¿Qué datos deben validarse hacia el proveedor y qué hacia el camionero?

## Fuentes
- `bot/confianza.py` (RUT real, semáforo), `bot/motor.py` (validaciones de asignación).
- `investigacion/` (mercado y competencia).
- Investigación del usuario sobre gremios grandes.

## Estado
**BORRADOR — en entrenamiento.** Las instrucciones y la investigación a usar están pendientes del usuario.

## Ejemplos de evaluación
Ver `ejemplos/ejemplo-01.md`.
