# Validaciones y cabos sueltos — Camionero y Proveedor

**Fecha:** 2026-12-06 | **Estado:** en revisión

## Camionero — cabos sueltos

### Registro de camión
| # | Situación | ¿Qué pasa hoy? | ¿Qué debería pasar? |
|---|-----------|---------------|---------------------|
| C1 | Camionero no sabe las medidas exactas | El bot pregunta lo que falta | Debería aceptar medidas aproximadas y marcar como estimado |
| C2 | Camionero da datos incorrectos | El bot no verifica | Debería preguntar "¿Es correcto?" y esperar confirmación |
| C3 | Camionero da un peso que excede su camión | El bot no valida | Debería rechazar y pedir corrección |
| C4 | Camionero no da peso ni volumen | El bot pregunta lo que falta | Correcto — pero debería dar opción de estimación |

### Ruta
| # | Situación | ¿Qué pasa hoy? | ¿Qué debería pasar? |
|---|-----------|---------------|---------------------|
| R1 | Camionero da ubicación incorrecta | El bot no verifica | Debería preguntar "¿Es correcto?" y esperar confirmación |
| R2 | Camionero no está en un lugar conocido | El bot no busca | Debería pedir un lugar conocido o un radio |
| R3 | Camionero no da destino | El bot usa radio de 80 km | Correcto — pero debería avisar al camionero |

### Oferta
| # | Situación | ¿Qué pasa hoy? | ¿Qué debería pasar? |
|---|-----------|---------------|---------------------|
| O1 | Camionero no entiende la oferta | El bot no verifica | Debería preguntar "¿Entiendes la oferta?" |
| O2 | Camionero dice un precio menor al mínimo | El bot acepta | Debería contraoferta con el mínimo |
| O3 | Camionero no responde | El bot no espera | Debería tener timeout y reintentar |
| O4 | Camionero recibe oferta pero ya está ocupado | El bot no verifica | Debería verificar que el camionero esté disponible |

### Evidencia
| # | Situación | ¿Qué pasa hoy? | ¿Qué debería pasar? |
|---|-----------|---------------|---------------------|
| E1 | Camionero no tiene cámara | No existe | Debería aceptar audio o texto como evidencia |
| E2 | Camionero no saca foto | No existe | Debería avisar al proveedor (ya decidido) |
| E3 | Camionero da fecha incorrecta | No existe | Debería capturar fecha real del sistema |

### Entrega
| # | Situación | ¿Qué pasa hoy? | ¿Qué debería pasar? |
|---|-----------|---------------|---------------------|
| D1 | Camionero no entrega la carga | No existe | Debería confirmar entrega con foto |
| D2 | Camionero entrega pero el proveedor no confirma | No existe | Debería avisar al camionero |

## Proveedor — cabos sueltos

### Publicación
| # | Situación | ¿Qué pasa hoy? | ¿Qué debería pasar? |
|---|-----------|---------------|---------------------|
| P1 | Proveedor no sabe el volumen/peso exacto | El bot pregunta lo que falta | Correcto — pero debería dar opción de estimación |
| P2 | Proveedor da datos incorrectos | El bot no verifica | Debería preguntar "¿Es correcto?" y esperar confirmación |
| P3 | Proveedor no da precio | El bot publica sin precio | Correcto — pero debería avisar que el precio es a convenir |
| P4 | Proveedor da una ruta que no existe | El bot no verifica | Debería rechazar y pedir corrección |

### Oferta
| # | Situación | ¿Qué pasa hoy? | ¿Qué debería pasar? |
|---|-----------|---------------|---------------------|
| O1 | Proveedor no entiende las ofertas | El bot no verifica | Debería mostrar solo la mejor oferta primero |
| O2 | Proveedor no elige | El bot no espera | Debería tener timeout y reintentar |
| O3 | Proveedor elige una oferta que ya no está disponible | El bot no verifica | Debería rechazar y pedir otra elección |
| O4 | Proveedor no acepta ninguna oferta | El bot no avisa | Debería avisar al camionero que la carga no fue aceptada |

### Pago
| # | Situación | ¿Qué pasa hoy? | ¿Qué debería pasar? |
|---|-----------|---------------|---------------------|
| P1 | Proveedor no paga | El bot avisa al camionero (ya decidido) | Correcto |
| P2 | Proveedor paga tarde | No existe | Debería registrar el retraso |
| P3 | Proveedor paga menos | No existe | Debería registrar el pago parcial |

### Evidencia y acuse de recibo
| # | Situación | ¿Qué pasa hoy? | ¿Qué debería pasar? |
|---|-----------|---------------|---------------------|
| E1 | Proveedor no recibe la evidencia | No existe | Debería reenviar la evidencia |
| E2 | Proveedor no confirma recibo | No existe | Debería avisar al camionero |
| E3 | Proveedor confirma pero la carga no está bien | No existe | Debería permitir rechazo con motivo |

## Sistema — cabos sueltos

| # | Situación | ¿Qué pasa hoy? | ¿Qué debería pasar? |
|---|-----------|---------------|---------------------|
| S1 | Bot falla | "Uy, algo falló" (ya existe) | Correcto — pero debería registrar el error |
| S2 | Usuario no responde | No existe | Debería tener timeout y reintentar |
| S3 | NLU no entiende | Reglas + LLM (ya existe) | Correcto — pero debería mostrar opciones |
| S4 | Mismo camionero recibe dos ofertas | No existe | Debería verificar disponibilidad |
| S5 | Bot pierde el estado | In-memory (ya existe) | Correcto para demo — pero no persiste |
| S6 | Usuario da RUT inválido | El bot rechaza (ya existe) | Correcto |
| S7 | Usuario da camión incompleto | El bot pregunta lo que falta (ya existe) | Correcto |
| S8 | Usuario da carga incompleta | El bot pregunta lo que falta (ya existe) | Correcto |
| S9 | Usuario da datos contradictorios | El bot no verifica | Debería preguntar "¿Es correcto?" |

## Resumen de cabos sueltos críticos

### Críticos (bloquean el flujo)
1. **Timeout**: ni camionero ni proveedor tienen timeout. Si no responden, el bot espera indefinidamente.
2. **Confirmación de datos**: ni camionero ni proveedor confirman sus datos antes de que el bot actúe.
3. **Verificación de disponibilidad**: el bot no verifica que el camionero esté disponible antes de enviar una oferta.
4. **Reentrega de evidencia**: si el proveedor no recibe la evidencia, no hay reintento.

### Importantes (mejoran la experiencia)
5. **Estimación**: el bot debería aceptar estimaciones y marcarlas como estimadas.
6. **Rechazo con motivo**: el proveedor debería poder rechazar con motivo.
7. **Registro de retraso**: el bot debería registrar si el proveedor paga tarde.
8. **Rechazo de carga**: el proveedor debería poder rechazar una carga con motivo.

### Menores (detalle)
9. **Confirmación de entrega**: el camionero debería confirmar la entrega con foto.
10. **Registro de pago parcial**: el bot debería registrar si el proveedor paga menos.
11. **Registro de error**: el bot debería registrar los errores.
