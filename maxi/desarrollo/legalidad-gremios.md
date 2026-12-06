# Legalidad y gremios: independiente vs grande

**Fecha:** 2026-12-06 | **Estado:** en investigación — pendientes de revisión legal

## Gremio independiente (actual)
- Camionero dueño de su camión, lleva carga de cualquier proveedor.
- El bot verifica: RUT (dígito verificador, real), patente (simulada), historial (viajes, calificación).
- **No hay contrato** entre camionero y proveedor — el bot es el intermediario.
- **No hay validación legal** de si el camionero está autorizado para llevar esa carga.

## Gremio grande (empresas con flota propia)
- Empresa con flota propia y contratos. No trabaja con independientes (solo contratos).
- **¿Es legal** que un camionero independiente lleve carga de una empresa que solo trabaja con contratos?
- **¿Qué debe validar el bot?**
  - ¿La carga está autorizada por la empresa? (contrato)
  - ¿El camionero está autorizado? (patente, RUT, historial)
  - ¿La carga no es de empresa que solo trabaja con contratos?

## Preguntas pendientes
1. ¿Es legal que un camionero independiente lleve carga de una empresa? ¿Bajo qué condiciones?
2. ¿Qué pasa si una empresa no trabaja con independientes? ¿El bot debe rechazar esa carga?
3. ¿Qué datos debe validar el bot hacia el proveedor? (RUT, empresa, historial)
4. ¿Qué datos debe validar el bot hacia el camionero? (patente, RUT, historial)
5. ¿Qué pasa con la evidencia (recepción/entrega)? ¿Es legal almacenarla y enviarla?
6. ¿Qué pasa con la tarifa? ¿Se puede negociar o es fija?

## Reglas del bot (actual)
- RUT: dígito verificador (real).
- Patente: simulada (semáforo de confianza).
- Historial: viajes, calificación (simulado).
- **No hay** validación de contrato, autorización, ni legalidad.

## Recomendación
- **No implementar gremios grandes** hasta que haya investigación legal.
- **Gremio independiente** es el enfoque actual — el bot debe ser transparente sobre qué es real y qué es simulado.
- **Legalidad**: marcar como pendiente de revisión por un abogado o por el usuario.
