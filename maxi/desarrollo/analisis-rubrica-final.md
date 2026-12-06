# Evaluación final de “Industrias Olvidadas”

## Veredicto

La dirección es correcta y ahora el proyecto tiene un producto demostrable, no solo una idea: Vuelta Llena conecta una carga con un camionero que ya iba en esa dirección, calcula una oferta con desglose, mantiene el pedido en un ciclo operativo y conserva evidencia hasta el acuse.

El alcance recomendado para la presentación es **un corredor de carga consolidada con reserva de vuelta**, no “digitalizar toda la industria del transporte”. La amplitud del tema queda como contexto; el flujo mostrado debe ser único, medible y ejecutable.

## Rúbrica aplicada

| Criterio | Peso | Estado actual | Qué debe mostrar el jurado |
|---|---:|---|---|
| Impacto | 35% | Fuerte | Menos kilómetros vacíos, más ingreso por viaje y trazabilidad para una persona que hoy coordina por llamadas/grupos. |
| Creatividad | 25% | Diferenciada | “Vuelta Anticipada”: reservar una carga compatible antes de que el camionero emprenda el regreso; no es solo un tablero de cargas. |
| Funcionalidad | 25% | Demostrable | Publicar → comparar ofertas → aceptar → agenda → retiro → tránsito → entrega → acuse, con persistencia y evidencia. |
| Complejidad técnica | 15% | Sólida | NLU en español, capacidad por peso/volumen, matching geográfico, negociación, tarifas desglosadas, persistencia, estados, archivos con hash y canales reales/simulados. |

Estimación razonable para una demo controlada: **85–95/100**. El rango depende de que el jurado vea el flujo completo y no solo la interfaz. No conviene prometer despliegue nacional, pagos automáticos ni cobertura universal.

## Alcance funcional implementado

### Flujo principal

1. El camionero registra tipo, medidas, capacidad, ubicación y destino.
2. El proveedor publica una carga por WhatsApp o plataforma.
3. El motor descarta incompatibilidades de peso, volumen, frío, tipo de camión y desvío.
4. El camionero recibe opciones y envía una oferta; la tarifa muestra diésel, peajes, operación, margen y ahorro frente a un flete dedicado.
5. El proveedor acepta una oferta y ambos reciben los datos de contacto.
6. El pedido se actualiza con agenda, estado operativo, ocupación y kilómetros vacíos estimados.
7. Se sube evidencia de recepción y entrega; el proveedor confirma el acuse.
8. El sistema conserva el snapshot en SQLite y puede recuperar el estado después de reiniciar.

### Estados que ahora son reales

`planificando → buscando → con_ofertas → asignado → retirado → en_transito → entregado → acuse_recibido`.

Las incidencias pueden registrarse desde `asignado`, `retirado`, `en_transito` o `entregado`, con motivo. Las transiciones inválidas se rechazan para evitar una demo inconsistente.

### Superficie técnica relevante

- [bot/modelos.py](../../bot/modelos.py): estados, evidencia, reserva anticipada, agenda y métricas por pedido.
- [bot/store.py](../../bot/store.py): recuperación y persistencia del snapshot en SQLite.
- [bot/evidencia.py](../../bot/evidencia.py): archivo local, timestamp del sistema y SHA-256.
- [bot/motor.py](../../bot/motor.py): matching conversacional, asignación, estados, agenda, evidencia y acuse.
- [bot/consolidacion.py](../../bot/consolidacion.py): restricciones exactas de peso/volumen y ruta.
- [bot/api.py](../../bot/api.py): webhook, simulador y endpoints de estado/evidencia/agenda.
- [tests/test_bot.py](../../tests/test_bot.py): flujo operativo y recuperación de persistencia.

## Qué hace innovadora la propuesta

La innovación no es “usar IA para publicar cargas”; eso ya es una categoría existente. El diferencial defendible es la combinación:

1. **Retorno primero**: el destino declarado del camionero organiza la búsqueda.
2. **Consolidación exacta**: una carga solo aparece si caben simultáneamente kilos y metros cúbicos, además de ruta y tipo de camión.
3. **Conversación de baja fricción**: voz o texto por WhatsApp, sin obligar al camionero a instalar otra app.
4. **Confianza operativa**: tarifa explicable, ficha de contraparte, evidencia y acuse en el mismo ciclo.
5. **Reserva anticipada**: una carga futura se marca como planificación/reserva y se relaciona con la vuelta declarada.

La tesis de innovación debe expresarse en una frase: **“No buscamos cualquier camión para cualquier carga; llenamos el regreso que el camionero ya iba a hacer y lo dejamos verificable de punta a punta.”**

## Qué no se debe afirmar todavía

- Los kilómetros evitados son una estimación de demostración, no una medición GPS histórica.
- La persistencia actual es un snapshot SQLite apropiado para el MVP; para producción se requiere PostgreSQL, migraciones, concurrencia y auditoría multiusuario.
- La evidencia se almacena localmente; todavía falta object storage, antivirus, expiración y control de acceso por rol.
- La reserva anticipada ya ordena y marca cargas futuras, pero no es todavía un optimizador de flota con ventanas horarias, ETA en tiempo real ni contratos.
- Los personajes simulados no prueban demanda real. Para validar impacto hace falta un piloto con camioneros y proveedores reales.

## Guion de demo recomendado

1. Abrir [dashboard/whatsapp.html](../../dashboard/whatsapp.html) y usar el camionero simulado.
2. Decir: “Soy camionero”, registrar un camión de 13,6 m y 28 toneladas, y declarar “Estoy en Chillán y vuelvo a Santiago”.
3. Mostrar que aparecen cargas compatibles y que una carga incompatible por volumen/peso no se ofrece.
4. Elegir “todas” y mostrar ocupación, ofertas y tarifa desglosada.
5. Abrir [dashboard/proveedor.html](../../dashboard/proveedor.html), publicar una carga con precio o pedir tarifas y aceptar la oferta.
6. Consultar “agenda” desde el camionero.
7. Usar la API de evidencia con el pedido asignado: primero `recepcion`, luego cambiar a `en_transito`, después `entrega` y finalmente `acuse`.
8. Recargar el servidor y mostrar que el pedido y sus estados no desaparecieron.

La demo debe cerrar con tres números: cargas asignadas/completadas, kilómetros vacíos estimados evitados y tiempo hasta la primera oferta.

## Próximo trabajo después del pitch

Prioridad 1: piloto de 10–20 viajes en un corredor concreto y medición antes/después. Prioridad 2: storage de objetos y autorización de evidencias. Prioridad 3: ventanas horarias/ETA, notificaciones de retraso y dashboard de conversión. Prioridad 4: integrar proveedor externo de mapas, pagos y verificación documental.
