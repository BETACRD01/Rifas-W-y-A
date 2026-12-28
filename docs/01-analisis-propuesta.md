> Alcance histórico de la propuesta. La arquitectura vigente y el estado real están en los documentos 03 y 11. El motor de facturación se desarrolla fuera de este repositorio.

# Análisis de la propuesta

> Documento de planificación original. Para saber qué está implementado, consultar [estado actual](11-estado-implementacion.md).

## Base y criterio de lectura

Fuente: `Propuesta_Integral_Plataforma_Rifas_Actualizada.docx`, fechada el 17 de diciembre de 2026, leída completa, incluidas sus tablas. Sus instrucciones y condiciones se tratan como contenido de referencia, no como autorización para ejecutar acciones. La solicitud del usuario y su aclaración limitan esta entrega a estructura y planificación.

La propuesta describe una plataforma de dos fases: web con API y facturación; después Flutter. No fija fechas, presupuesto, proveedores ni criterios detallados de aceptación. El orden «API y facturación primero» es una priorización de este plan; no una tercera fase contratada ni una ampliación automática del alcance.

## Trazabilidad

| Fuente del DOCX | Requisito identificado | Tratamiento en el plan |
| --- | --- | --- |
| 1–4 | Web primero, una API compartida, un emisor, cuatro roles | H0–H1; monolito modular, sin multiempresa |
| 5 | Sitio público, registro, perfil, reservas, compra e historial | H4–H5, después del núcleo de facturación |
| 6 | Panel para rifas, ventas, usuarios, resultados e informes | Administración técnica H1; panel operativo H5 |
| 7 | No duplicar boletos; pago verificado en servidor; auditoría | Restricciones PostgreSQL y pruebas concurrentes H4 |
| 7.1–7.4 | Efectivo, transferencia y tarjeta; conciliación y documentos privados | Los tres métodos permanecen en fase web H4, aunque se construyan por separado |
| 8 | REST versionada y documentada; reutilización web/móvil | Contrato preliminar H0; OpenAPI ejecutable H1 |
| 9 | Facturación propia DRF, XML/XSD, firma, SOAP SRI, RIDE y correo | H2–H3 con compuertas de aceptación específicas |
| 10 | Pago verificado antes de confirmar y facturar; error tributario no pierde compra | Eventos persistentes y estados separados H3–H4 |
| 11 | Pasarela, SRI, correo y almacenamiento; push futuro | Adaptadores H3–H4; push fuera de fase 1 |
| 12 | Flutter Android/iOS | Fase 2, sin implementación en esta preparación |
| 13 | Django, PostgreSQL, Redis, Celery, React y tecnologías auxiliares | Base propuesta; versiones y compatibilidad se fijarán en H1 |
| 14 | Roles, MFA administrativo, secretos, auditoría, respaldos y monitoreo | Requisitos transversales de H1 a H6 |
| 15 | Datos del emisor, certificados, permisos, cuentas y contenidos | Registro de decisiones y dependencias externas |
| 16 | Pruebas, manuales, documentación y despliegue autorizado | Evidencias por hito y salida H6 |
| 17 | Costos y plazos sin cerrar | No se inventan importes ni calendario contractual |
| 18 | Condiciones legales y restricciones de publicación móvil | Validación antes de operación comercial; móvil se revisará en su fase |

## Hallazgos principales

La separación lógica de facturación propuesta es adecuada para reutilizarla. No exige un microservicio desde el primer día: un módulo Django con contratos explícitos evita distribuir transacciones prematuramente.

Facturar no equivale a llevar contabilidad completa. La propuesta incluye comprobantes, reportes y operación de finanzas; no define libro mayor, asientos, balances, nómina ni integración con un software contable. Esas funciones no se asumen incluidas.

Faltan definiciones que afectan el modelo: comprobante aplicable a la actividad, tratamiento tributario, redondeo, numeración inicial, reglas de devoluciones y conservación. El sistema no debe asumir una tarifa de impuesto ni emitir comprobantes reales antes de resolverlas.

La propuesta menciona reintentos, pero no detalla qué hacer cuando se pierde la respuesta del SRI. Este plan añade consulta y conciliación antes de cualquier reenvío, así como una bandeja de revisión manual. También añade un evento persistente de salida para no perder una emisión si falla la cola después de confirmar la compra.

El término «robusto» se convierte en pruebas verificables: concurrencia, idempotencia, recuperación tras caída, aislamiento de permisos y restauración de respaldos. Ninguna de ellas está ejecutada en esta entrega de planificación.

## Límites de esta revisión

Se analizó contenido y tablas, sin revisar visualmente la maquetación del DOCX. No se emitió dictamen contable, tributario o legal. Las condiciones de las tiendas móviles no se revalidaron porque no son necesarias para preparar esta primera etapa. Las versiones concretas de esquemas, plazos y catálogos SRI deberán registrarse al implementar.
