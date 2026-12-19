# Backlog inicial ordenado

> Documento de planificación original. Para saber qué está implementado, consultar [estado actual](11-estado-implementacion.md).

Todas las tareas están pendientes. No hay implementación terminada ni estimaciones de esfuerzo aprobadas. P0 indica trabajo de API/facturación primero; P1 completa la plataforma web. Los identificadores permiten convertir este plan en incidencias cuando se autorice desarrollar; no se crearán incidencias remotas en esta entrega.

| ID | Prioridad / hito | Trabajo | Depende de | Entrega y aceptación |
| --- | --- | --- | --- | --- |
| B01 | P0 / H0 | Cerrar emisor, alcance fiscal y responsables | — | D01–D05 registradas con ejemplos y bloqueos |
| B02 | P0 / H0 | Revisar modelo y contrato API | B01 | Campos, permisos, estados y errores acordados |
| B03 | P0 / H1 | Crear proyecto Django y entorno reproducible | B02 | PostgreSQL, ajustes por ambiente, dependencias fijadas, migración limpia |
| B04 | P0 / H1 | Usuario propio, autenticación y roles | B03 | Permisos por acción/objeto, sesión/JWT y controles administrativos probados |
| B05 | P0 / H1 | Auditoría, correlación y CI | B03 | Acciones críticas registradas y verificaciones automáticas sin secretos |
| B06 | P0 / H1 | Publicar OpenAPI de desarrollo | B04 | Contrato validado contra respuestas y accesos reales |
| B07 | P0 / H2 | Emisor, puntos, comprador y borradores | B01, B04 | Modelos/migraciones, fotografía fiscal y API privada |
| B08 | P0 / H2 | Motor decimal y validaciones | B07 | T01–T03 aprobadas con contador |
| B09 | P0 / H2 | Series, idempotencia y control de versión | B07, B08 | T04–T08 sobre PostgreSQL |
| B10 | P0 / H2 | Eventos persistentes y simulador | B09 | Eventos recuperables; simulación separada y visible; sin autorización real |
| B11 | P0 / H3 | Fijar ficha/XSD/catálogos y generar XML | B08, D04 | Archivos de referencia registrados y validaciones reproducibles |
| B12 | P0 / H3 | Integrar firma y custodia del certificado | B11, D03 | Interoperabilidad, acceso restringido y fallos controlados |
| B13 | P0 / H3 | SOAP recepción/autorización y estados | B10, B12 | T11–T14 en ambiente de pruebas |
| B14 | P0 / H3 | Recuperación, conciliación y revisión manual | B13 | T13–T16; alertas y procedimiento de resolución |
| B15 | P0 / H3 | RIDE, archivos privados y entregas | B13 | T17–T19; descarga y reenvío sin reemitir |
| B16 | P0 / H3 | Aceptar núcleo tributario | B14, B15 | Evidencia técnica, operativa y contable; criterio de madurez cumplido |
| B17 | P1 / H4 | Rifas, números y reserva transaccional | B16, D06 | T20–T21; restricciones de unicidad y expiración |
| B18 | P1 / H4 | Órdenes y validación de efectivo/transferencia | B17, D07 | T23 y conciliación; comprobantes privados |
| B19 | P1 / H4 | Pasarela de tarjeta y webhooks | B17, D07 | T22 con proveedor aprobado y sin datos de tarjeta almacenados |
| B20 | P1 / H4 | Confirmación de compra y enlace con facturación | B18, B19 | T06, T15, T20–T23; estados de compra y factura independientes |
| B21 | P1 / H4 | Devoluciones y ajustes fiscales aplicables | B20, D05 | T24 y reglas contables aceptadas |
| B22 | P1 / H5 | Cuenta, correos y privacidad del participante | B04, B20, D09 | Registro/verificación/recuperación y conservación coherentes |
| B23 | P1 / H5 | Catálogo, compra y área personal web | B20, B22 | Recorridos de tres medios de pago y documentos propios |
| B24 | P1 / H5 | Panel, resultados, reportes y CSV | B17–B21, D06 | Roles operativos, publicación auditable y exportaciones controladas |
| B25 | P1 / H6 | Endurecimiento y ensayos de recuperación/carga | B21–B24, D10 | T25–T27, objetivos medidos y defectos resueltos |
| B26 | P1 / H6 | Manuales y preparación de despliegue | B25, D08 | Restauración probada, aceptación y autorización de puesta en marcha |

## Definición de terminado para futuras tareas

Cambio revisado; migraciones necesarias; contrato y documentación actualizados; pruebas que cubren el riesgo aprobadas; permisos y auditoría verificados; evidencia enlazada; sin secretos en el código. Una integración simulada se etiqueta como tal y no se contabiliza como integración SRI terminada.

## Primer bloque de trabajo cuando se autorice implementar

B01 y B02; después B03–B06. No iniciar una interfaz completa antes de disponer de contratos y permisos estables. No pedir certificados productivos para escribir modelos o ejecutar pruebas sintéticas.
