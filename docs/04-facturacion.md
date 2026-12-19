# Especificación inicial de facturación

> Documento de planificación original. Para saber qué está implementado, consultar [estado actual](11-estado-implementacion.md).

## Objetivo y alcance

Servicio reutilizable para el comprobante tributario aplicable, sin depender de pantallas de rifas. Como primer alcance se propone factura, sujeto a confirmación del contador. Notas de crédito y anulaciones necesitan definición separada; si son necesarias para las devoluciones del negocio, bloquean la salida productiva aunque no el prototipo.

La propuesta solicita XML/XSD, clave de 49 dígitos, firma XAdES-BES y SOAP SRI. El [portal técnico SRI](https://www.sri.gob.ec/facturacion-electronica) lista la ficha OFFLINE 2.34 y esquemas. Antes de programar se debe fijar el archivo exacto vigente, su versión, fecha e integridad. Este plan no sustituye ni detalla sus reglas normativas.

## Flujo propuesto

1. Crear borrador con emisor, comprador, líneas y referencia de origen; rechazar parámetros fiscales desconocidos.
2. Validar identificación, campos obligatorios, cálculos y tratamiento tributario definido por contador.
3. Solicitar emisión con permiso específico. En integración con rifas, comprobar pago verificado y elegibilidad de la compra en servidor.
4. En una transacción, congelar datos, asignar secuencial bajo bloqueo y persistir el evento de emisión. No numerar al crear un simple borrador.
5. Generar clave y XML, validar XSD y firmar con biblioteca compatible y mantenida; probar interoperabilidad. No diseñar primitivas criptográficas propias.
6. Enviar recepción SOAP con límites de tiempo y guardar respuesta; consultar autorización por la misma clave.
7. Publicar estado autorizado solo después de una respuesta verificable de autorización. Conservar XML firmado y autorizado, respuesta y trazabilidad.
8. Generar RIDE y preparar entrega privada por correo. El fallo de entrega no cambia el estado fiscal.
9. Conciliar documentos pendientes y casos ambiguos; resolver o escalar con evidencia.

## Estados: dimensiones separadas

| Dimensión | Estados propuestos | Regla |
| --- | --- | --- |
| Preparación | `BORRADOR`, `VALIDADO`, `BLOQUEADO_PARA_EMISION` | Un borrador corregible no tiene secuencial; después de bloquear no hay edición libre |
| Fiscal | `NO_ENVIADO`, `PENDIENTE_RECEPCION`, `RECIBIDO`, `DEVUELTO`, `EN_PROCESO_AUTORIZACION`, `AUTORIZADO`, `NO_AUTORIZADO` | Mapear respuestas oficiales; no interpretar HTTP 200 como autorización |
| Ejecución | `EN_COLA`, `PROCESANDO`, `ESPERA_REINTENTO`, `REQUIERE_REVISION`, `FINALIZADO` | Un problema técnico no equivale a rechazo tributario |
| Entrega | `NO_DISPONIBLE`, `PENDIENTE`, `ENVIADO`, `ERROR` | Independiente de emisión y pago |

Las transiciones exactas se cerrarán con respuestas reales del ambiente de pruebas. «Autorizado» no se obtiene desde un simulador. Las anulaciones y notas posteriores deben modelarse sin borrar el historial del comprobante.

## Errores y recuperación

| Situación | Acción prevista | Acción prohibida |
| --- | --- | --- |
| Validación local falla | Devolver errores de campo antes de numerar | Enviar un XML inválido o inventar datos del comprador |
| Certificado no disponible/vencido | Bloquear firma, alertar y conservar operación pendiente | Guardar contraseña en código o intentar producción sin certificado válido |
| Timeout antes/durante envío | Registrar incertidumbre y consultar por clave antes de decidir reenvío | Crear otro secuencial como solución automática |
| SRI devuelve comprobante | Guardar motivos; aplicar flujo de corrección aprobado según estado | Reintentar indefinidamente el mismo error sin corrección |
| Autorización aún en proceso | Consulta posterior con espera creciente y límites | Marcar autorizado por agotamiento de tiempo |
| Documento no autorizado | Revisión contable y técnica con motivos; decisión auditable | Cambiar a autorizado manualmente |
| Worker cae tras enviar | Recuperar intento y consultar la misma clave | Repetir emisión a ciegas |
| Cola o Redis indisponible | Reprocesar eventos persistentes al recuperar servicio | Perder compra o depender solo de una llamada a la cola |
| Correo o PDF falla | Reintentar entrega/generación independiente | Crear un nuevo comprobante |

Los límites, ventanas de consulta y plazos regulatorios se fijarán con la ficha vigente; no se inventan intervalos legales. Se proponen reintentos técnicos con espera creciente, variación aleatoria y máximo configurable; al agotarse pasan a revisión con alerta.

## Idempotencia y numeración

`Idempotency-Key` se exige al crear y solicitar emisión. Su ámbito incluye actor o cliente autorizado, operación y clave. Mismo contenido y clave devuelve el recurso original; contenido diferente produce `409`. Además existe una restricción de negocio para el origen de la venta que sigue evitando duplicados aunque el cliente cambie la clave.

Una tabla de series se bloquea durante la asignación. Unicidad en base de datos es la última defensa. Secuenciales asignados se conservan y no se reciclan por rechazo, caída o cancelación. Cualquier tratamiento de discontinuidades se acuerda con el contador y los requisitos vigentes; no se promete numeración sin huecos.

## Datos, archivos y evidencia

Fotografía de emisor y comprador; detalle monetario, catálogo y reglas usados; ambiente; versión XSD y firma; secuencial y clave; intentos y respuestas; actor y correlación; XML/RIDE y entregas. El RIDE no es un documento autorizado por sí solo. Descargas requieren autorización por objeto y registro de acceso.

El certificado `.p12` y su contraseña se gestionan fuera del repositorio y fuera de los logs. No se solicitan por chat para preparar esta carpeta. Las pruebas iniciales usan datos sintéticos y un adaptador simulado con marca inequívoca.

## Validación con contador

Antes de H2: tipo de comprobante, identificación del comprador, descuentos, impuestos/códigos/tarifas, precisión y redondeo, ejemplos calculados. Antes de producción: devoluciones, ajustes, fechas, numeración, entrega, conservación y obligaciones pendientes. La API de facturación no incluye contabilidad general.
