# Estado de implementación — 0.2.0

La referencia de arquitectura vigente es [servicio independiente de facturación](12-servicio-facturacion-independiente.md). Sustituye el supuesto del plan original de un solo emisor y un backend compartido con rifas. El usuario confirmó que cada plataforma podrá tener un RUC diferente.

## Disponible

Servicio Django/DRF independiente con PostgreSQL, Celery y Redis. No importa modelos de rifas, pagos ni compras. Estas aplicaciones lo consumirán por API desde sus propios backends. Dependencias fijadas en `backend/uv.lock`.

| Área | Implementación actual | Límite |
| --- | --- | --- |
| Integraciones | Plataformas, membresías activas y permisos de operación por plataforma | Alta y concesiones por canal técnico local; sin panel administrativo |
| Emisores | Varios RUC únicos y concesiones explícitas plataforma/emisor | Configuración tributaria y certificados reales pendientes |
| Identidad | Usuarios propios del servicio, JWT, rotación/blacklist y bloqueo de intentos | Sin OAuth client_credentials ni MFA todavía |
| Aislamiento | Contexto `X-Platform-ID`, filtro de documentos/emisores/series, comprobación en API y servicios | Base compartida; no hay aislamiento físico ni RLS PostgreSQL |
| Borradores | Comprador, líneas, Decimal, descuentos, tributos desde catálogo y fotografías de datos | Validación fiscal completa pendiente; solo reglas de simulación |
| Idempotencia | Plataforma/operación/clave; reintentos entre cuentas autorizadas de la misma plataforma | Conservación/operación productiva por definir |
| Origen externo | Unicidad por plataforma/emisor/ambiente/tipo/referencia | No hay FK a compras de ninguna plataforma |
| Numeración | Secuencial bajo bloqueo de la serie del emisor; unicidad PostgreSQL | Solo numeración simulada; una serie compartida conserva un contador común |
| Tareas | Evento persistente, despacho recuperable, procesamiento idempotente y auditoría | Solo efectos locales simulados; sin llamadas SRI |
| Migraciones | Historial previo aislado en `legacy-import` inactivo, sin concesiones automáticas | Migración de datos irreversible; exige respaldo y pausa de escrituras |
| CI | Plantilla inactiva en `infra/ci/backend.yml` | Conexión OAuth sin permiso `workflow`; CI remoto no ejecutado |

## API disponible

Identidad: `POST auth/token/`, `POST auth/token/refresh/`, `POST auth/logout/`, `GET me/`, `GET platforms/`, `GET schema/`. No necesitan contexto de plataforma.

Facturación: consulta de emisores/series/categorías; creación/listado/detalle/reemplazo de borradores; acciones `validate`, `issue` de simulación y consulta de eventos. Todas requieren plataforma y permisos. Base `/api/v1/`; ver [OpenAPI](api/openapi.yaml).

`GET billing/issuers/` lista únicamente emisores concedidos. La consulta singular `billing/issuer/` exige `issuer_id` cuando hay varios emisores concedidos. Compartir RUC no permite ver los documentos de otra plataforma.

El UUID de plataforma es un selector de contexto, no una credencial. Una cuenta debe tener permiso Django y permiso específico de la membresía. Desactivar plataforma, membresía o concesión bloquea los accesos correspondientes, aunque el JWT aún sea válido.

## Validación obtenida

- **75 pruebas aprobadas sobre PostgreSQL real.** Conservan las 46 anteriores adaptadas y añaden aislamiento de plataformas, emisores, permisos por integración, revocaciones y nueva semántica de idempotencia.
- Pruebas de acceso cruzado a listado, detalle, auditoría, edición, validación y solicitud de simulación. Cambiar una cabecera no otorga acceso y usar una serie no concedida se rechaza.
- Pruebas concurrentes con conexiones independientes: misma clave desde dos cuentas de una plataforma, mismo origen con claves distintas, emisión repetida y numeración compartida entre plataformas del mismo emisor.
- Prueba de migración 0.1 → 0.2 en base temporal: conserva dos comprobantes, importes, fotografías, estados y secuenciales; preserva claves antiguas iguales de actores diferentes y permite crear un segundo emisor sin colisión de PK.
- Recorrido HTTP real con cuenta técnica, cabecera de plataforma, Redis y worker Celery; termina en `SIMULATED/NOT_SENT`, sin emitir al SRI.
- Django check, ausencia de migraciones pendientes, Ruff y formato aprobados; OpenAPI validado sin advertencias.

La advertencia Axes W002 sigue silenciada con motivo explícito: el endpoint JWT gestiona el bloqueo en JSON sin el middleware HTML. Las pruebas comprueban el bloqueo persistente después de cinco fallos.

## Límites actuales

Toda emisión disponible es **SIMULATION**. El flujo es `DRAFT → VALIDATED → QUEUED → SIMULATED`, siempre con estado fiscal `NOT_SENT`. Se bloquea configuración productiva y también el uso del ambiente real SRI de pruebas hasta integrar su adaptador.

Faltan XML/XSD, clave de acceso, firma, credenciales/certificados por emisor, recepción/autorización/consulta SRI, manejo de incertidumbre externa, RIDE, archivos privados, entrega/reenvío, ajustes fiscales, administración con MFA y operación productiva. No se ejecutaron pruebas SRI reales, carga, recuperación de respaldos ni webhooks salientes.

El catálogo de categorías es compartido y de solo lectura. No se ha aprobado una tarifa para rifas ni un tratamiento fiscal por RUC. No existe contabilidad general. No se considera aún «facturación madura».

## Próximo bloque

1. Cerrar reglas fiscales y datos por emisor con el contador.
2. Fijar ficha/XSD/catálogos oficiales y una biblioteca de firma compatible.
3. Integrar adaptador SRI de pruebas con credenciales aisladas por emisor y consulta/conciliación recuperable.
4. Implementar archivos privados, RIDE y entrega; completar pruebas tributarias y operativas.
5. Solo después, integrar rifas u otra plataforma mediante API, sin mezclar sus datos ni su código con este servicio.

No hay secretos, certificados ni `.env` dentro del repositorio. Las claves y datos locales se mantienen fuera de él. La carpeta sigue en `~/Developer/Rifas-W-y-A`; conservar ese nombre histórico no impide desplegar el servicio independientemente.
