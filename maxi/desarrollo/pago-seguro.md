# Pago protegido — decisión de producto

**Fecha:** 2026-12-06
**Propietario:** Maxi
**Estado:** decisión para el piloto; la custodia real requiere un proveedor de pagos habilitado.

## Decisión ejecutiva

Un anticipo del 50% **sí reduce el riesgo**, especialmente si cubre diésel,
peajes y costos directos, pero **no garantiza el pago completo**. Tampoco
resuelve por sí solo una disputa por daño, atraso o cancelación.

La solución recomendada tiene dos niveles:

1. **Modo piloto sin integración de pagos:** anticipo directo del 50% antes del
   retiro y saldo dentro de 24 horas después de la evidencia de entrega. La
   interfaz debe llamarlo **“anticipo + compromiso de pago”**, nunca “pago
   garantizado”. Para un proveedor nuevo o de alto riesgo, se exige 100% antes
   del retiro o no se ofrece la carga.
2. **Modo producto:** el proveedor reserva el 100% del flete con un tercero de
   pagos habilitado. El tercero libera, por ejemplo, 30% al retiro y 70% al
   acuse de entrega o al vencimiento de una ventana de disputa. Vuelta Llena
   coordina y registra el estado, pero no toca ni custodia el dinero.

La segunda opción es la única que puede presentarse como **pago protegido**.
Hasta integrar ese tercero, el sistema debe mostrar que el pago es una
promesa contractual/operativa y no una garantía financiera.

## Por qué no basta con 50%

- Deja expuesto el 50% restante y cualquier costo de espera, devolución o
  incidente.
- Protege al camionero solo si el anticipo cubre sus costos directos.
- No protege al proveedor frente a una no presentación, salvo que exista una
  regla de devolución y un medio real para ejecutarla.
- Un registro en SQLite, una transferencia informada por chat o una foto con
  hash prueban hechos; no convierten a Vuelta Llena en garante del pago.

La cifra debe configurarse por riesgo y corredor. No se debe convertir “50%”
en una regla mundial: en algunos viajes será suficiente para costos directos y
en otros no.

## Flujo recomendado

```text
oferta
  → condiciones de pago visibles
  → proveedor acepta condiciones
  → fondos reservados / anticipo confirmado
  → camionero acepta definitivamente
  → retiro + evidencia
  → tránsito
  → entrega + evidencia
  → acuse o disputa dentro de 24 h
  → liberación del saldo / pago
  → comprobante y cierre operativo
```

El estado del pago debe ser independiente del estado del viaje:

```text
no_configurado → por_reservar → reservado
reservado → liberación_pendiente → pagado
reservado → reembolsado       (cancelación válida)
liberación_pendiente → en_disputa → pagado | reembolsado
liberación_pendiente → vencido (si no se paga en el plazo acordado)
```

El viaje puede quedar **entregado** aunque el pago esté pendiente; lo que no
debe ocurrir es ocultar ese riesgo ni mostrar el viaje como financieramente
cerrado. La entrega y el pago son dos cierres distintos.

## Reglas de negocio del piloto

1. Antes de aceptar, ambos ven monto, modalidad, fecha límite, espera incluida,
   comisión, evidencia requerida y reglas de cancelación.
2. No se muestra “garantizado” si no existe confirmación de fondos de un
   proveedor de pagos real.
3. El camionero puede rechazar una carga sin protección de pago.
4. Si el proveedor cancela después del corte acordado, se registra una
   compensación solo si está prevista en el acuerdo; no se inventa una multa
   automática.
5. Si el camionero no se presenta, se abre incidencia, se devuelve el saldo
   reservado según la regla acordada y se afecta su reputación; nunca se
   descuenta dinero automáticamente sin autorización contractual.
6. Si hay evidencia de entrega pero falta acuse, se notifica a ambas partes,
   se abre reclamo y se conserva el pago como `liberación_pendiente`; no se
   libera ni se pierde por silencio sin una política de disputa.
7. Si el pago vence, el bot muestra días de atraso, notifica, abre reclamo y
   bloquea nuevas cargas protegidas para ese proveedor hasta regularizar.
8. El factoring puede ofrecerse después como salida para empresas que pagan a
   30 días; no debe disfrazarse como garantía propia de Vuelta Llena.

## Chile y expansión internacional

En Chile, la regla comercial de 30 días desde la recepción de la factura no
elimina la necesidad de acordar la modalidad, emitir documentos y conservar el
acuse. El modo protegido permite pagar antes; no reemplaza factura, guía,
contrato ni obligaciones tributarias.

Vuelta Llena no debe custodiar fondos en una cuenta propia. La Ley Fintec
regula los servicios de iniciación de pagos y exige registro para quienes los
presten; además, un iniciador de pagos no puede mantener los fondos del
cliente. Por eso el diseño debe usar un tercero habilitado y adaptadores por
país, moneda, impuestos, facturación, reembolsos y disputas.

Fuentes de referencia:

- [SII — pago de facturas y plazo de 30 días](https://www.sii.cl/servicios_online/1039-1041.html)
- [SII — documentos de traslado y acuse](https://www.sii.cl/noticias/2026/231026noti03sss.htm)
- [Ley 21.521 — iniciación de pagos](https://www.leychile.cl/leychile/Navegar?idNorma=1187323&idParte=10393566)
- [CMF — registro de prestadores Fintec](https://www.cmfchile.cl/educa/621/w3-article-69966.html)

## Lo que se implementa ahora y lo que no

### Para la demo y el piloto

- Añadir al comprobante: `modalidad_pago`, `anticipo_requerido`,
  `saldo_pendiente`, `fecha_limite`, `estado_pago` y `evidencia_requerida`.
- Mostrar un semáforo inequívoco: `protegido`, `anticipo confirmado`,
  `compromiso de pago` o `sin protección`.
- Mantener el pago separado de `acuse_recibido` y de la entrega.
- Registrar evidencia, timestamps, hash, aceptación bilateral y reclamos.
- Usar operador humano para disputas y cancelaciones.

### No afirmar todavía

- No hay escrow real ni fondos reservados por el sistema.
- No hay seguro de carga ni cobertura automática por daño.
- No hay multas o intereses automáticos ejecutables.
- No hay contrato legal universal para todos los países.
- Una transferencia directa no equivale a custodia ni garantía de saldo.

## Criterios de aceptación antes de prometer “pago protegido”

- proveedor de pagos contratado y validado para el país piloto;
- identificación del pagador, beneficiario y tercero que custodia/procesa;
- autorización, reversos, reembolsos, chargebacks y resolución de disputas;
- comprobante de reserva de fondos consultable por ambas partes;
- pruebas de pago exitoso, rechazado, vencido, cancelado y disputado;
- términos aceptados por camionero y proveedor;
- conciliación diaria y auditoría de cada cambio de estado.
