> Alcance histórico de la propuesta. La arquitectura vigente y el estado real están en los documentos 03 y 11. El motor de facturación se desarrolla fuera de este repositorio.

# Alcance y secuencia de desarrollo

> Documento de planificación original. Para saber qué está implementado, consultar [estado actual](11-estado-implementacion.md).

## Entrega actual

Carpeta de planificación con arquitectura, contratos preliminares, backlog y criterios de aceptación. No contiene backend, frontend, firma electrónica ni facturación ejecutables.

## Hitos futuros

| Hito | Construcción prevista | Dependencias | Criterio para avanzar |
| --- | --- | --- | --- |
| H0 — Definición | Datos y reglas del emisor, alcance tributario, contratos y decisiones iniciales | Responsable del negocio, contador y técnico | D01–D05 resueltas o sus bloqueos delimitados; contrato revisado y casos tributarios de ejemplo |
| H1 — Base API | Django/DRF, PostgreSQL, identidad, permisos, auditoría, OpenAPI y entorno reproducible | H0 para decisiones de diseño; datos sintéticos permitidos | Arranque limpio, migraciones, autenticación, autorización y CI comprobados |
| H2 — Núcleo de facturación | Emisor, comprador, borrador, cálculos, validación, secuencial e idempotencia; simulador aislado | H1 y reglas contables | Importes y numeración verificados; duplicación y concurrencia controladas; simulación claramente identificada |
| H3 — SRI de pruebas | XSD, XML, firma, recepción, autorización, tareas, consulta y recuperación; RIDE, XML y correo | H2, certificado y habilitación de pruebas, ficha y XSD fijados | Casos reales de pruebas con evidencia, recuperación de errores, descarga privada y revisión contable |
| H4 — Operación de rifas | Rifas, números, reservas, órdenes, efectivo, transferencias, tarjetas y devolución | H3 aceptado como servicio; reglas de rifas/pagos definidas | Sin doble venta ni doble cobro interno; conciliación y emisión disparada solo desde pago verificado |
| H5 — Web integrada | React, área del participante, panel operativo, catálogo, resultados, notificaciones y reportes | H4 y contratos estables | Recorridos completos por rol, responsive, accesibilidad básica y manejo de errores |
| H6 — Preparación productiva | Pruebas de carga, seguridad, respaldo/restauración, monitoreo, manuales y despliegue autorizado | H3–H5 aceptados y habilitaciones externas | Evidencias aprobadas, sin defectos críticos/altos abiertos, recuperación ensayada y autorización operativa |

No se asignan semanas sin conocer equipo, dedicación, accesos y alcance tributario final. Las dependencias ordenan el trabajo; no constituyen una promesa comercial.

## Incluido en la fase web completa

Un organizador/emisor; API compartida; gestión de rifas, números, reservas y boletos; efectivo, transferencia y tarjeta; comprobante que corresponda; cuenta y área personal; administración; resultados; informes; correo; documentación y operación segura.

## Fuera de esta preparación

Código, instalaciones, cuentas, despliegue, emisión tributaria y cambios en servicios externos. Flutter, multiempresa, comisiones, billeteras, premios en efectivo y transmisión en vivo quedan fuera de la fase inicial salvo definición posterior.

## Condición «facturación madura» antes de integrar la web

Se exige aprobar H2 y H3: cálculos validados, numeración concurrente, idempotencia, estados verificables, consultas de recuperación, certificado protegido, pruebas reales SRI, entrega privada, reenvíos sin nueva emisión, alertas y manual de incidentes. Un simulador en verde no satisface esta condición.

## Aceptación

El responsable técnico entrega evidencia reproducible; el contador valida comprobantes y casos monetarios; operaciones valida recuperación y conciliación; el responsable del negocio acepta el hito. Los nombres de estas personas quedan pendientes. La aceptación de pruebas no autoriza automáticamente la venta ni el despliegue productivo.
