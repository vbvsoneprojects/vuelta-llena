# Recomendación concreta: piloto internacionalizable

**Propietario:** Maxi  
**Estado:** decisión de producto  
**Fecha:** 2026-12-06

## Decisión

Vuelta Llena debe diseñarse para operar en varios países desde el primer día, pero
no debe lanzarse simultáneamente en todo el mundo. El primer producto será un
piloto de una sola operación controlada:

> **Agente operativo para camioneros independientes y pequeños transportistas,
> especializado primero en carga general y viajes de retorno.**

La arquitectura será internacionalizable; la operación inicial será local y
medible. Esto reduce el riesgo legal, operativo y comercial sin cerrar la puerta
al crecimiento mundial.

## Qué se implementa primero

### Piloto de 90 días

- Un gremio o red de transportistas.
- 20–50 camioneros o pequeños transportistas.
- 5–10 proveedores de carga.
- Una o dos rutas concretas.
- Carga general, pallets y retornos.
- Telegram para validar rápido; WhatsApp Business como canal comercial cuando
  el consentimiento, la cuenta y las políticas estén correctamente resueltos.
- Un operador humano que revise excepciones y conflictos.

### Flujo mínimo obligatorio

1. Registro del camionero, empresa, vehículo, capacidad y documentos.
2. Registro del proveedor y carga.
3. Filtro duro: peso, volumen, tipo de camión, ruta y fecha.
4. Cálculo de costo, precio mínimo, ganancia y retorno vacío evitado.
5. Oferta clara al camionero por texto o audio.
6. Aceptar, rechazar o contraofertar.
7. Confirmación bilateral entre proveedor y transportista.
8. Estado del viaje: asignado, retirado, en tránsito, entregado, con incidencia.
9. Evidencia de retiro y entrega.
10. Registro de pago, atraso o disputa.

### Métricas de salida

- Porcentaje de cargas con transportista asignado.
- Tiempo desde publicación hasta asignación.
- Kilómetros vacíos evitados.
- Margen estimado y margen real.
- Cargas entregadas a tiempo.
- Tiempo de espera en retiro y descarga.
- Porcentaje de usuarios que repite.
- Incidencias, fraude y disputas por cada 100 viajes.
- Días promedio hasta el pago.

No se debe escalar por número de usuarios antes de demostrar que mejora estas
métricas frente al proceso actual del gremio.

## Cómo se prepara para otros países

El núcleo no debe tener reglas chilenas incrustadas. Debe separar:

- `core`: usuarios, organizaciones, vehículos, cargas, ofertas, viajes,
  evidencia, estados y eventos;
- `country`: identificación tributaria, documentos, seguros, permisos,
  moneda, impuestos, unidades y reglas laborales;
- `corridor`: origen, destino, fronteras, peajes, restricciones y tiempos;
- `channel`: Telegram, WhatsApp, web, teléfono y futuros canales;
- `policy`: reglas de precio, capacidad, riesgo, negociación y escalamiento;
- `connector`: facturación, TMS, GPS, pagos, verificación y autoridades.

Requisitos desde el inicio:

- moneda y tipo de cambio por operación;
- sistema métrico configurable;
- idioma, zona horaria y formatos locales;
- organizaciones multiempresa y separación de datos;
- historial de consentimiento y auditoría de decisiones;
- documentos versionados por país;
- validaciones reemplazables, nunca asumidas como universales;
- adaptación de carga general, refrigerada, sobredimensionada y peligrosa
  mediante módulos separados;
- trazabilidad completa de quién publicó, aceptó, modificó y confirmó un viaje.

La expansión debe seguir una ruta de **país → corredor → tipo de carga →
gremio**, no de país completo de una vez. El primer país adicional se elige por
conectividad comercial con Chile, similitud operativa, disponibilidad de un
gremio piloto y claridad regulatoria.

## ¿Es realmente innovador?

### Lo que no es novedoso por sí solo

Ya existen bolsas de carga nacionales, marketplaces internacionales y TMS que
conectan cargadores y transportistas. TIMOCOM, por ejemplo, opera una bolsa
internacional de carga y espacio vehicular; Transporeon ofrece marketplace
global para cargas contratadas y spot. También existen agentes de IA que
cotizan, verifican transportistas, negocian tarifas, planifican y concilian
facturas. [TIMOCOM](https://www.timocom.co.uk/),
[Trimble Freight Marketplace](https://ttwww.transporeon.com/en/solutions/freight-sourcing-settlement/freight-marketplace),
[Chain Autopilot Booking Agent](https://www.prnewswire.com/news-releases/chain-launches-autopilot-booking-agent-to-automate-carrier-negotiations-for-freight-brokers-302805684.html)
 y [TransportOne](https://nsearchives.nseindia.com/corporate/DELHIVERYLTD_20012026190755_Press_Release_TMS_Sd.pdf)
 son referencias directas.

### Dónde sí puede estar la innovación

La oportunidad no es inventar el matching. Es combinar, para un segmento poco
atendido, cinco elementos que normalmente aparecen separados:

1. El agente trabaja para el transportista independiente, no solamente para el
   dueño de la carga o el broker.
2. El camionero opera por voz y mensajería, sin aprender un TMS complejo.
3. El sistema calcula **cabida + ruta + costo + rentabilidad + retorno** antes
   de mostrar la oferta.
4. La política protege el mínimo definido por el camionero y deja trazabilidad
   de la negociación.
5. El gremio puede operar una red privada con identidad, reputación, evidencia,
   convenios y reglas propias.

La innovación será defendible solo si el piloto demuestra resultados medibles:
menos kilómetros vacíos, más ingreso neto por viaje, menor tiempo de asignación,
menos fraude y mayor cumplimiento. Sin esos resultados sería solamente otra
bolsa de carga con una interfaz conversacional.

## Gremios empresariales

Para gremios grandes no se debe usar un marketplace abierto como primera opción.
Se debe ofrecer una red privada multiempresa:

- cada empresa conserva sus datos y clientes;
- el gremio define estándares comunes;
- se publica solo la capacidad autorizada;
- el administrador ve indicadores agregados;
- cada flota conserva sus reglas y contratos;
- el matching entre empresas requiere consentimiento;
- los casos fuera de política pasan a un operador humano;
- la plataforma se integra con TMS, ERP, GPS, facturación y seguros.

La documentación debe ser parte del producto, no un anexo. En Chile el SII
exige que los documentos de traslado contemplen información como origen,
destino, chofer, transportista, patente y descripción de la carga; otros países
requerirán adaptadores equivalentes. [SII, actualización 2026](https://www.sii.cl/noticias/2026/231026noti03sss.htm)

## Próximos entregables en `maxi/`

1. Consolidar el contrato único `atender()` para Telegram, WhatsApp y web.
2. Modelar organizaciones, roles y permisos multiempresa.
3. Implementar agenda, atrasos, evidencia y estados del viaje.
4. Separar configuración chilena en un adaptador de país.
5. Crear un simulador de corredor con métricas del piloto.
6. Definir protocolo de incorporación de un gremio.
7. Ejecutar el piloto antes de incorporar carga peligrosa, internacional o
   múltiples países.

## Conclusión

Sí, puede convertirse en un producto internacional. No debe venderse como “la
primera plataforma mundial de cargas”, porque eso no sería cierto. Debe
posicionarse como **el agente operativo del transportista independiente y de su
gremio**, capaz de convertir conversaciones dispersas en viajes rentables,
verificados y trazables.

