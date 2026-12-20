# Facturación como servicio independiente — decisión vigente

Esta decisión sustituye el diseño de un backend único para rifas y facturación del plan original. El usuario confirmó que distintas plataformas podrán facturar con distintos RUC. La prioridad actual es desarrollar y validar facturación; rifas será una integración posterior.

## Diagnóstico de la versión anterior

El núcleo ya era genérico y no importaba modelos de rifas, órdenes o pagos. Sin embargo, eso no bastaba para varias integraciones: existía un emisor fijo, acceso financiero global, referencia de origen sin plataforma e idempotencia ligada al usuario. Esas limitaciones se corrigieron en la base 0.2.0.

## Límite del servicio

El proyecto Django de `backend/` es ahora el servicio de facturación. Tiene sus propios usuarios técnicos, base PostgreSQL, workers, cola, configuración y API. Puede iniciarse sin ninguna aplicación de rifas. Las plataformas consumidoras no consultarán su base de datos ni importarán sus modelos Django: se comunicarán por API desde sus respectivos backends.

```mermaid
flowchart LR
  R[Backend de rifas] --> F[API independiente de facturación]
  T[Backend de tienda] --> F
  O[Otra plataforma] --> F
  F --> A[Identidad del servicio y permisos por plataforma]
  A --> D[Comprobantes y emisores autorizados]
  D --> PG[(PostgreSQL del servicio)]
  D --> Q[Eventos persistentes y Celery]
  Q --> S[Adaptador SRI futuro]
  Q --> N[RIDE y entregas futuras]
```

No se crearán módulos de rifas o pagos dentro de este Django. Las carpetas `frontend/` y la documentación web quedan como contexto del proyecto consumidor futuro. El nombre histórico del repositorio y las rutas locales de desarrollo no crean una dependencia funcional con rifas.

## Plataforma, emisor e identidad son cosas distintas

| Concepto | Implementación actual | Regla |
| --- | --- | --- |
| Plataforma integradora | `Platform` | Identifica a la aplicación que utiliza la API; se puede desactivar |
| Identidad del servicio | `accounts.User` | Cuenta propia del servicio, no una sesión de participante de rifas |
| Autorización de identidad | `Membership` | Permisos de lectura, creación, edición, validación y emisión por plataforma |
| Emisor tributario | `Issuer` | RUC único; ya no está limitado a una fila fija |
| Emisor permitido | `PlatformIssuer` | Relación explícita entre plataforma y RUC; se puede revocar |
| Serie | `Series` | Numeración pertenece al emisor/ambiente/tipo/establecimiento/punto |
| Comprobante | `Document.platform` y `Document.issuer` | Origen y datos fiscales quedan asociados a su plataforma y emisor |

Una plataforma puede tener un emisor distinto del de otra. Si se configura expresamente, puede tener varios emisores o compartir un emisor con otra plataforma. Compartir RUC no comparte documentos automáticamente: los listados y operaciones siguen limitados a la plataforma. Compartir la misma serie sí comparte su contador para no repetir numeración.

## Autenticación y aislamiento implementados

1. Cada integración usa una cuenta técnica propia del servicio y obtiene un JWT emitido por este servicio. No se aceptan directamente los JWT de las aplicaciones consumidoras.
2. `GET /api/v1/platforms/` permite consultar únicamente las membresías activas propias.
3. Las operaciones de facturación requieren `X-Platform-ID`. La cabecera selecciona contexto; no concede acceso por sí sola.
4. El servidor verifica identidad activa, permiso Django, plataforma activa, membresía activa y permiso de operación en esa membresía.
5. Emisores y series se filtran por concesiones activas de la plataforma. En creación, el emisor se deriva de una serie autorizada, no de una identidad enviada libremente por el cliente.
6. Listado, detalle, auditoría, edición, validación y solicitud de simulación se limitan a documentos de la plataforma y de emisores todavía autorizados.
7. Los servicios de dominio vuelven a comprobar ámbito y permisos al modificar datos. No dependen únicamente del filtro de la vista HTTP.

Las cuentas técnicas y sus contraseñas se mantienen en el backend o gestor de secretos de cada integración, sin incorporarlas a JavaScript público ni a un repositorio. Un usuario con acceso a dos plataformas puede tener permisos distintos en cada una. Un superusuario tampoco obtiene contexto de plataforma por el simple hecho de enviar su UUID.

## Idempotencia y referencias

La clave se identifica por **plataforma + operación + clave**, permitiendo repetir una solicitud con otra cuenta autorizada de la misma integración después de rotar credenciales. Misma clave con otro contenido devuelve conflicto. Dos plataformas pueden usar la misma clave sin interferirse.

La unicidad de la venta externa es **plataforma + emisor + ambiente + tipo + referencia de origen**. Así, `venta-123` de una tienda y `venta-123` de rifas no se confunden. El identificador de una compra externa se almacena como referencia; no hay FK a una tabla de compras de otra aplicación.

El ámbito de numeración es tributario, no el de la plataforma. Dos plataformas que comparten emisor y serie obtienen números distintos bajo bloqueo transaccional en PostgreSQL.

## Responsabilidad de las plataformas

El servicio verifica permisos y datos del comprobante. Cada plataforma decide, conforme a sus reglas aprobadas, quién puede solicitar la emisión y cuándo. En rifas, el backend consumidor deberá verificar el pago y la asignación antes de solicitarla. Facturación no debe consultar tablas de pagos ni exigir una lógica específica de rifas a todas las plataformas.

Tampoco incluye contabilidad completa, libro mayor, asientos ni conciliación bancaria. Esas necesidades se definen aparte con el contador.

## Migración de la base previa

Las migraciones conservan los datos existentes. Los comprobantes sin plataforma conocida pasan al ámbito `legacy-import`, inactivo y sin membresías asignadas automáticamente. No se adjudican a una integración nueva. Las claves antiguas se conservan con prefijo de actor para evitar colisiones al pasar del ámbito de usuario al de plataforma.

Las secuencias y fotografías fiscales no se recalculan. Se comprueba el autoincremento al eliminar la limitación de un emisor. La migración de datos es irreversible: se debe respaldar antes de ejecutarla y detener las escrituras. Recuperar historial requiere revisión y asignación administrativa explícita; el bootstrap de simulación no lo habilita.

Los clientes de 0.1 deben adaptarse: enviar el contexto de plataforma, consultar emisores autorizados y usar la nueva semántica de claves. No se proporciona compatibilidad implícita que conceda acceso global.

## Qué falta para un servicio listo para producción

- XML/XSD y firma SRI, certificados separados por emisor con custodia externa, recepción/autorización/consulta y recuperación de resultados ambiguos.
- RIDE, archivos privados y entrega/reenvío; notas y anulaciones según definición fiscal.
- Configuración tributaria aprobada por emisor, gestión operativa segura, MFA y auditoría reforzada.
- Políticas de credenciales técnicas, rotación, límites/cuotas por integración, monitoreo, respaldo/restauración y pruebas de carga.
- Si se requieren notificaciones a las plataformas: webhooks salientes autenticados y reintentables, con registro de eventos y protección de destinos. Todavía no están implementados; hoy el cliente consulta estados.

El catálogo de categorías de impuesto es global y de solo lectura en esta etapa; las tarifas de demostración no constituyen una configuración tributaria aprobada. La emisión sigue siendo exclusivamente `SIMULATION`, con estado fiscal `NOT_SENT`. Aislamiento por API en una base compartida no equivale a aislamiento físico de bases ni a un servicio fiscal ya homologado en pruebas.

## Validación de esta decisión

Ver [estado actual](11-estado-implementacion.md). Incluye pruebas de cabecera manipulada, revocación, accesos cruzados, catálogos limitados, claves compartidas entre credenciales, referencias iguales entre plataformas y numeración concurrente con emisor compartido. Hay además una comprobación de migración con datos históricos en una base temporal y un recorrido HTTP con broker y worker reales.
