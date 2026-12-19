# Plan de pruebas y aceptación

> Documento de planificación original. Para saber qué está implementado, consultar [estado actual](11-estado-implementacion.md).

Estado actual: casos diseñados; ninguna prueba de aplicación ejecutada porque no hay implementación. Las comprobaciones de esta entrega solo cubren estructura, enlaces y paquete documental.

## Estrategia

Pruebas unitarias de reglas puras; integración de Django con PostgreSQL real; pruebas de contrato de API; tareas Celery con broker y workers reales para recuperación; simulaciones controladas de SOAP y correo; casos de interoperabilidad SRI de pruebas; recorridos web completos al llegar a H5. SQLite o modo eager de Celery no bastan para validar concurrencia y entrega de tareas.

| ID | Escenario | Resultado exigido | Hito |
| --- | --- | --- | --- |
| T01 | Totales, descuentos, decimales límite y redondeo | Coinciden exactamente con ejemplos aprobados por contador; sin floats | H2 |
| T02 | Identificación, líneas o configuración incompletas | Errores de campo y ningún secuencial asignado | H2 |
| T03 | Solicitud que intenta imponer total o autorización | Campos rechazados; estado y cálculo bajo control del servidor | H2 |
| T04 | Dos solicitudes simultáneas con misma clave y contenido | Un recurso y un evento; respuestas coherentes | H2 |
| T05 | Misma clave con diferente contenido | `409`, sin efecto adicional | H2 |
| T06 | Mismo origen de venta con claves distintas | Restricción de negocio evita segunda emisión del mismo tipo | H2/H4 |
| T07 | Emisiones concurrentes en la misma serie | Secuenciales únicos; prueba multiproceso y restricción en PostgreSQL | H2 |
| T08 | Dos editores modifican un borrador | Conflicto de versión; no se pierde una edición silenciosamente | H2 |
| T09 | XML inválido, XSD incorrecto o catálogo desconocido | Se bloquea antes de enviar; evidencia del motivo | H3 |
| T10 | Certificado ausente, vencido o contraseña incorrecta | Falla controlada y alerta sin filtrar secretos | H3 |
| T11 | Flujo real en SRI de pruebas | Recepción y autorización trazables; XML/RIDE coherentes; revisión contable | H3 |
| T12 | Devolución, no autorización o autorización pendiente | Estados diferenciados; sin autorización ficticia | H3 |
| T13 | Timeout tras posible recepción | Consulta por la misma clave; ninguna nueva numeración | H3 |
| T14 | Caída de worker después de enviar, antes de guardar respuesta | Recuperación y conciliación sin duplicar comprobante | H3 |
| T15 | Broker caído después de confirmar transacción | Evento persistente despachado al recuperar; sin pérdida | H3/H4 |
| T16 | Mensaje de tarea entregado dos veces | Un efecto fiscal; protección también durante ejecución simultánea | H3 |
| T17 | Correo o RIDE falla y luego se reintenta | Documento sigue autorizado; una entrega recuperable sin reemisión | H3 |
| T18 | Usuario consulta lista, detalle o archivo ajeno | Ninguna fuga en listados, filtros, paginación o descargas | H1/H3/H5 |
| T19 | Operador sin permiso intenta emitir/configurar | Denegación y auditoría; no basta con estar autenticado | H1/H3 |
| T20 | Reserva expira mientras se verifica pago | No se reasignan números vendidos; pago pasa a revisión según regla | H4 |
| T21 | Dos participantes compran el último número | Una sola asignación definitiva en PostgreSQL | H4 |
| T22 | Webhook repetido, alterado o importe/moneda incorrectos | Sin confirmación indebida, sin duplicar pago, boletos ni factura | H4 |
| T23 | Efectivo o transferencia pendiente de validar | Ninguna emisión ni boleto definitivo hasta validación autorizada | H4 |
| T24 | Ajuste/devolución de compra autorizada | Flujo fiscal acordado, historial conservado, sin borrar factura | H4/H6 |
| T25 | Restaurar base y archivos privados en entorno limpio | Datos consistentes; documentos legibles y conciliación antes de reanudar tareas | H6 |
| T26 | Aumento de carga y indisponibilidad externa | Límites, colas, tiempos y alertas medidos contra objetivos acordados | H6 |
| T27 | Logs, errores y exportaciones | Sin certificados, tokens, contraseñas ni datos innecesarios | H1–H6 |
| T28 | Cuenta, compra, resultados y documentos por rol en web | Recorridos completos y errores comprensibles en móvil/escritorio | H5 |

## Evidencias

Para cada caso: versión del código, ambiente, datos sintéticos, pasos, resultado esperado/obtenido, fecha y responsable. Para concurrencia: procesos y conexiones independientes, número de solicitudes y conteos finales en base. Para SRI: clave de prueba, versión XSD, estados, respuestas depuradas y archivos privados; nunca incorporar certificados o datos personales a un informe público.

Carga: acordar usuarios simultáneos, tasa de reserva/venta, volumen de emisión, latencia y plazo de recuperación en D10. Medir y registrar; no afirmar capacidad ni tiempos garantizados sin pruebas. Respaldos: fijar RPO/RTO antes de producción y demostrar cumplimiento mediante restauración.

## Puertas de calidad

H1 exige migraciones desde base vacía, permisos y controles de acceso. H2 exige T01–T08. H3 exige T09–T19 y revisión contable de documentos. H4 exige T06 y T20–T24. H5 exige T18 y T28. H6 exige T25–T27 y repetir los recorridos críticos sobre el candidato final.

No avanzar con pérdida de datos, doble venta, doble emisión o acceso indebido sin resolver. Fallos altos/críticos bloquean aceptación. Cobertura porcentual es una señal secundaria: no reemplaza casos de recuperación y concurrencia.
