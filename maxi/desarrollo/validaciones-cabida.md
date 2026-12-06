# Validaciones de cabida exacta

**Fecha:** 2026-12-06 | **Estado:** en investigación — pendientes del usuario

## Problema
El flujo propuesto dice que el camionero declara "x cajas (volumen, peso, o lo que se pida para ser exacto)" para no colocar carga demás que realmente no cabe. El bot actual **no modela unidades** (cajas, sacos, bultos) — solo peso (kg) y volumen (m³). Esto crea un riesgo: un camión de 28.000 kg y 90 m³ puede parecer que cabe "1.000 cajas de zapatillas" pero si cada caja son 0,5 m³ y 10 kg, entonces 1.000 cajas = 500 m³ y 10.000 kg — **no cabe**.

## Cómo valida el bot hoy

### Camión (`bot/modelos.py`)
- `Camion.volumen()`: si tiene `volumen_m3` directo, lo usa; si no, calcula `largo × ancho × alto` (ancho default 2,5 m, alto default 2,6 m).
- `Camion.completo()`: requiere `capacidad_kg` y `volumen()`.
- `Camion.faltantes()`: dice qué falta (medidas/m³, peso).

### Carga (`bot/consolidacion.py`)
- `evaluar()`: rechaza si `peso_kg > libre_kg` o `volumen_m3 > libre_m3`.
- `ocupacion()`: descuenta kg y m³ de lo que ya lleva el camión (asignado).
- `que_cabe_junto()`: greedy — qué cargas caben juntas en el camión.
- **No valida**: cajas, sacos, bultos, palets, ni volumen por unidad.

### Lo que falta
- **Modelo de unidad**: cajas, sacos, bultos, palets. Cada unidad con volumen y peso propios.
- **Conversión**: 1 palet = 1,5 m³ (existe en `bot/nlu.py` como `M3_POR_PALLET`). Falta: 1 caja = ? m³, 1 saco = ? m³.
- **Validación contra cajas**: si el proveedor dice "1.000 cajas de zapatillas", el bot debe saber el volumen y peso de cada caja.

## Preguntas pendientes
1. ¿Cómo modela el bot las cajas? ¿Cada caja tiene un volumen y peso fijo? ¿O el proveedor dice el total?
2. ¿El camionero declara cajas o el proveedor? (según el flujo, el camionero declara su camión; el proveedor publica la carga)
3. ¿Qué pasa si el proveedor dice "1.000 cajas" pero no dice el peso ni volumen? ¿El bot estima o pregunta?
4. ¿Cómo se valida "exacto"? ¿El camionero dice "13,6 metros, 2,5 de ancho, 2,6 de alto, 28 toneladas" y el bot calcula 88,6 m³? ¿O el proveedor dice "1.000 cajas, 4,5 m³, 6.000 kg"?

## Recomendación
- El bot debe **exigir** volumen y peso exactos del proveedor (o calcularlos desde cajas × volumen por caja).
- El bot debe **rechazar** cargas que no caben con datos exactos, no con estimaciones.
- Si faltan datos, el bot pregunta — nunca asume.
