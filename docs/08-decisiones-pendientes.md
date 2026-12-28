> Alcance histórico de la propuesta. La arquitectura vigente y el estado real están en los documentos 03 y 11. El motor de facturación se desarrolla fuera de este repositorio.

# Decisiones pendientes y riesgos

> Documento de planificación original. Para saber qué está implementado, consultar [estado actual](11-estado-implementacion.md).

Estado inicial: todo por confirmar salvo las decisiones expresas registradas abajo. No es necesario contestar esta lista para recibir la carpeta; sirve para el inicio del desarrollo.

| ID | Decisión necesaria | Responsable propuesto | Cuándo bloquea | Puede avanzarse mientras tanto |
| --- | --- | --- | --- | --- |
| D01 | Identidad/RUC del único emisor, establecimientos, puntos y responsable de aceptación | Negocio y contador | Configuración fiscal H0/H2 | Diagramas y datos sintéticos |
| D02 | Comprobante aplicable, impuestos/códigos/tarifas, identificación de comprador y redondeo | Contador | Motor fiscal definitivo H2 | Diseño de reglas configurables sin tasas asumidas |
| D03 | Habilitación de pruebas, certificado válido, custodio y canal seguro | Emisor y técnico | Firma/interoperabilidad real H3 | Modelos y simulador |
| D04 | Ficha/XSD/catálogos, endpoints SOAP y versiones vigentes documentadas | Técnico con revisión contable | Adaptador real H3 | Contratos y pruebas simuladas |
| D05 | Numeración inicial y existente, correcciones, notas de crédito, anulación y devoluciones | Contador y negocio | Numeración H2; ajustes/salida H4/H6 | Casos de error y flujo conceptual |
| D06 | Reglas de rifa, expiración, cierre, pago tardío, sorteo y publicación; autorización para operar | Negocio y asesor competente | Rifas H4 y venta real | Facturación de pruebas sin vender boletos |
| D07 | Pasarela que acepte la actividad, cuentas bancarias, puntos de efectivo y conciliadores | Negocio y finanzas | Integración pagos H4 | Contratos internos y simulador de pagos |
| D08 | Dominio, infraestructura, correo, almacenamiento, presupuesto y responsable de operación | Negocio y técnico | Servicios externos y H6 | Desarrollo local reproducible |
| D09 | Política de privacidad, conservación, eliminación y acceso a documentos | Negocio, asesor y contador | Cuenta H5 y operación H6 | Matriz de datos y permisos |
| D10 | Equipo, dedicación, volumen esperado, objetivos de disponibilidad, latencia, RPO y RTO | Negocio y técnico | Estimación de calendario y aceptación H6 | Backlog y escenarios de prueba |
| D11 | ¿Reportes/CSV son suficientes o se necesita integración contable? | Contador y negocio | Cierre del alcance de informes H5 | Facturación definida, sin asumir libro mayor |

Las denominaciones de responsables son funciones propuestas; aún no se ha designado a personas concretas.

## Decisiones ya tomadas para esta preparación

- Confirmación del usuario: solo estructura y plan, sin implementar.
- Documento base: fase web primero y móvil después; un emisor inicial.
- Django para el backend y API REST, según solicitud y propuesta.
- Prioridad: estabilizar API/facturación antes de integrar la web, conforme a la solicitud inicial.
- No subir archivos al repositorio remoto sin permiso explícito.

## Riesgos y respuesta prevista

| Riesgo | Consecuencia | Prevención / respuesta |
| --- | --- | --- |
| Asumir tratamiento tributario | Comprobante incorrecto | Ejemplos y reglas aprobados por contador antes de emitir |
| Respuesta externa ambigua | Doble emisión o estados incoherentes | Consulta por clave, idempotencia y bandeja de revisión |
| Reserva/pago concurrentes | Doble venta o dinero sin boleto | Unicidad, transacciones y revisión de pagos tardíos |
| Robo o vencimiento del certificado | Firma indebida o interrupción | Custodia restringida, alertas y rotación ensayada |
| Pasarela incompatible con rifas | Integración inutilizable | Elegibilidad y contrato antes de desarrollar el adaptador real |
| Diferencias entre simulador y SRI | Falsa sensación de madurez | Pruebas reales de H3 con evidencia obligatoria |
| Ampliación a contabilidad o multiempresa | Retrabajo y retrasos | Cerrar alcance; registrar cambios y nuevas estimaciones |
| Respaldo sin restauración probada | Recuperación fallida | Ensayo y conciliación antes de reactivar trabajadores |

Registrar cada resolución con fecha, responsable, evidencia y efecto sobre contrato/modelo. No convertir una suposición técnica en decisión tributaria aprobada.
