> Alcance histórico de la propuesta. La arquitectura vigente y el estado real están en los documentos 03 y 11. El motor de facturación se desarrolla fuera de este repositorio.

# Seguridad y operación previstas

> Documento de planificación original. Para saber qué está implementado, consultar [estado actual](11-estado-implementacion.md).

Requisitos de desarrollo futuro; no controles ya implementados. La carpeta es documental y no necesita credenciales.

## Ambientes y secretos

Desarrollo con datos sintéticos y simuladores; integración con SRI de pruebas; producción separada con permisos de operación. Bases, buckets, colas, dominios y credenciales separados. El ambiente de emisión se configura en servidor y no puede cambiarlo una solicitud del comprador.

Repositorio público: no incluir `.env`, tokens, certificados, contraseñas, datos personales, respaldos o respuestas fiscales completas. `.gitignore` es una protección auxiliar, no un gestor de secretos. Usar gestor de secretos o archivos privados externos con permisos mínimos; referenciar el certificado desde el trabajador autorizado. Aplicar revisión de secretos antes de futuros commits y publicaciones.

## Identidad, acceso y datos

Mínimo privilegio; denegación por defecto; MFA administrativo; control por acción, propiedad y ámbito. Auditar cambios de emisor/series, validación de pagos, emisión, ajustes, descargas y reenvíos. Operador no implica superusuario. Separar permiso de cobro del de configuración fiscal.

JWT: definir tiempos de vida, renovación, revocación y cierre de sesión. Para web, revisar almacenamiento de tokens y protección ante XSS/CSRF según el diseño elegido; no fijar tokens persistentes en almacenamiento del navegador por comodidad. CORS explícito; TLS; cookies seguras cuando correspondan; límites de solicitudes y controles en proxy/API.

Archivos de transferencias y documentos fiscales privados. Validar formato real, tamaño y extensión; analizar cargas según riesgo; nombres internos no controlados por el usuario. Si se usan enlaces temporales, solo después de autorización, con vencimiento y sin exposición en logs. Generar RIDE con plantillas controladas, sin permitir recursos o URLs arbitrarios aportados por usuarios.

## Integraciones y tareas

Verificar webhooks con la biblioteca/mecanismo oficial de la pasarela; comprobar importe, moneda, referencia y estado consultado por servidor cuando corresponda. No almacenar PAN completo ni CVV. Proteger endpoints de administración y revisión; impedir que entrada de usuario defina el destino SOAP o rutas de archivos.

Usar timeouts, límites de tamaño y análisis XML seguro sin entidades externas. Validar con esquemas confiables y fijos. Trabajos con identificadores de entidad, sin enviar certificados o documentos completos por el broker. Mantener eventos recuperables en PostgreSQL y consumidores idempotentes.

## Observabilidad y atención de incidentes

Métricas propuestas: antigüedad de comprobantes pendientes, tiempo hasta autorización, rechazos/devoluciones, estados ambiguos, eventos sin despachar, trabajos fallidos, expiración de certificado, entregas fallidas y diferencias de conciliación. Definir umbrales y responsables en D10; no hay alertas activas todavía.

Logs estructurados con correlación entre compra, pago, documento e intento, minimizando datos personales. Acceso restringido al detalle fiscal. Operaciones necesita procedimientos para timeout SRI, cola caída, certificado vencido, pago tardío, correo fallido y devolución.

## Respaldos y recuperación

Respaldar PostgreSQL y archivos privados con cifrado, acceso restringido y política de conservación. Certificados y secretos tienen procedimiento de recuperación independiente. Acordar RPO/RTO, frecuencia y responsables; ensayar en un entorno aislado.

Después de restaurar: mantener emisiones y cobros detenidos, verificar series/documentos, consultar estados externos de operaciones dudosas, reconciliar webhooks y eventos, y solo después reactivar workers. Nunca reemitir automáticamente todo lo pendiente desde una copia antigua.

## Checklist de salida futura

- Aceptación H3 fiscal y H4–H5 funcional documentada.
- Operación comercial y tributaria habilitada según responsables competentes.
- Secretos fuera del repositorio y permisos/MFA verificados.
- Respaldo restaurado y conciliación ensayada.
- Alertas, soporte, runbooks y responsables asignados.
- Cambio/despliegue revisable, aprobado y con reversión planificada.

No ejecutar despliegues ni cambiar cuentas externas como parte de esta preparación.
