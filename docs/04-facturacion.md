# Integración fiscal externa

Motor independiente: ~/Developer/Facturacion-SRI/ y https://github.com/BETACRD01/Facturacion-SRI.
Base API: https://facturacionsri.duckdns.org/api/v1/. Ambiente actual: SRI_TEST.

El operador autoriza la plataforma y sus emisores. La cuenta técnica obtiene JWT con POST auth/token/; cada operación usa Authorization: Bearer <access> y X-Platform-ID. Las credenciales se guardan en el servidor consumidor, fuera del repositorio y del JavaScript.

Flujo: consultar catálogos concedidos de emisor/serie/impuesto; crear billing/documents/ con referencia propia y clave de idempotencia estable; validar y solicitar issue/ con la versión recibida; consultar el mismo documento; descargar PDF/XML/ZIP después de autorización verificada. Un 202 significa procesamiento pendiente, no autorización.

El backend de rifas no calcula impuestos fiscales, asigna secuenciales, firma XML ni llama a SOAP SRI. Conserva referencias de las solicitudes hechas al proveedor. En la futura operación comercial, solo un pago verificado habilitará facturación. La demostración actual es ficticia y no acredita pagos, reservas ni participación real.
