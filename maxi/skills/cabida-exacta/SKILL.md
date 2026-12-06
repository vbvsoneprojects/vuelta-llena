# Skill: cabida exacta (peso + m³)

## Problema que resuelve
Verificar que una carga cabe en el camión de un camionero con datos exactos (peso y volumen), evitando colocar carga demás que no cabe realmente.

## Cuándo se activa
- Cuando un proveedor publica una carga.
- Cuando un camionero registra su camión.
- Cuando el bot evalúa si una carga cabe en el camión.

## Entradas
- Camion: largo, ancho, alto, m³, capacidad_kg, tipo (seco, refrigerado, cama_baja).
- Carga: peso_kg, volumen_m3, pallets, cajas, requiere_frio, tipo_camion_req.

## Salidas
- ¿Cabe? (sí/no) con motivo de rechazo (peso, volumen, tipo, exclusivo).
- Desglose: kg libres, m³ libres, % usado.
- Si el proveedor dice "x cajas", el bot debe saber el volumen y peso por caja. Si no, preguntar.

## Límites
- Nunca usar estimaciones vagas: si falta volumen o peso, pedirlo.
- El volumen se calcula con medidas si no se da directo (largo × ancho × alto).
- La carga debe caber en lo que queda libre del camión (no el total).
- **Modelo de cajas**: si el proveedor dice "1.000 cajas", el bot debe saber el volumen y peso de cada caja. Si no, preguntar — nunca estimar.
- **Conversión**: 1 palet = 1,5 m³ (existe en `bot/nlu.py` como `M3_POR_PALLET`). Falta: 1 caja = ? m³, 1 saco = ? m³.

## Referencias
- `bot/consolidacion.py` (evaluar, ocupacion, que_cabe_junto)
- `bot/modelos.py` (Camion.volumen(), Camion.completo())
- `maxi/desarrollo/validaciones-cabida.md`
