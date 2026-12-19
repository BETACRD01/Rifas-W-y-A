# Estado de implementación — 0.1.0

Referencia actual del proyecto. Sustituye las afirmaciones «sin implementación» del plan original en documentos 01–10, que se conservan para trazabilidad. El usuario autorizó iniciar el backend después de recibir la planificación.

## Resultado

Base ejecutable local con Django 5.2.20, DRF 3.16.1, Python 3.13, PostgreSQL 17, Celery 5.6.3 y Redis. Dependencias resueltas en `backend/uv.lock`. Todas las funciones fiscales disponibles se limitan a **simulación**, sin valor tributario ni comunicación SRI. Se impide arrancar con ambiente productivo.

## Funciones disponibles

| Área | Implementado | Límite actual |
| --- | --- | --- |
| Identidad | Usuario UUID, JWT, renovación con rotación/blacklist y cierre de refresh propio | Access ya emitido puede durar hasta cinco minutos; MFA aún pendiente |
| Acceso | Permisos explícitos por operación; bloqueo de fallos persistente con Axes | Sin participantes/compra, los listados son solo para finanzas autorizadas |
| Configuración | Emisor único, series y categorías; bootstrap sintético que no reinicia numeración | Lectura por API; sin cambios de configuración desde una API administrativa |
| Borradores | Comprador, líneas, Decimal, descuento por línea, impuestos desde catálogo | Identificación validada por formato básico; reglas tributarias completas pendientes |
| Consistencia | Idempotencia por actor/operación/clave y referencia de origen global única | Mutaciones serializadas por actor como primera política conservadora |
| Edición | Versión requerida; reemplazo completo de comprador y líneas antes de validar | Después de validar no hay edición; correcciones fiscales futuras requieren diseño |
| Numeración | Serie bloqueada en transacción, unicidad en base, no reciclaje | Numeración exclusivamente de simulación |
| Tareas | Evento persistente junto a numeración, despacho recuperable, worker idempotente | Solo efectos locales; recuperación SOAP y estados reales aún pendientes |
| Auditoría | Creación, modificación, validación, solicitud y finalización de simulación | Sin API de edición/borrado; auditoría de operaciones denegadas y protección a nivel BD pendientes |
| Documentación | OpenAPI generado y validado, ejemplos, scripts de desarrollo | El contrato preliminar del plan incluye operaciones todavía no disponibles |
| CI | Plantilla inactiva de pruebas con PostgreSQL en `infra/ci/backend.yml` | GitHub rechazó crear workflows: conexión OAuth sin permiso `workflow`; CI remoto no ejecutado |

## Operaciones implementadas

`POST auth/token/`, `POST auth/token/refresh/`, `POST auth/logout/`, `GET me/`, `GET schema/`; lectura de emisor/series/categorías; creación/listado/detalle/reemplazo de borrador; acciones `validate`, `issue` de simulación y consulta de eventos. Todas bajo `/api/v1/`. [OpenAPI actual](api/openapi.yaml).

No existen aún `reconcile`, descargas XML/RIDE, entregas, ajuste de emisor por API, notas de crédito ni anulaciones. La petición `issue` solo encola simulación: `DRAFT → VALIDATED → QUEUED → SIMULATED`. El estado fiscal permanece `NOT_SENT` en todo momento. No se genera clave de acceso tributaria.

## Evidencia obtenida

- **46 pruebas aprobadas** sobre PostgreSQL real, incluida concurrencia con conexiones independientes: creación idempotente simultánea, conflicto de origen entre actores, numeración simultánea y evento único por documento.
- Pruebas de importes/redondeo, rechazo de campos controlados por servidor, límites de edición, congelación de datos, permisos, sesión JWT/renovación/cierre y bloqueo de intentos.
- Pruebas de fallo de publicación a la cola y recuperación del evento persistente; despacho de pendientes/enviados antiguos; procesamiento repetido sin efectos adicionales.
- Recorrido real por HTTP con servidor Django, JWT, Redis y worker Celery: borrador, repetición idempotente, validación, cola y finalización `SIMULATED/NOT_SENT`.
- `uv sync --locked`, Ruff, formato, `manage.py check`, migraciones desde base vacía, ausencia de migraciones pendientes y OpenAPI con `--validate --fail-on-warn` aprobados.

La advertencia Axes W002 está silenciada con motivo explícito: no se utiliza el middleware de respuestas HTML, porque el endpoint JWT controla el bloqueo y sus errores JSON. Se probó la denegación después de cinco fallos.

Los logs y el XML de resultados se entregan en `~/outbox/`. No se ejecutaron pruebas reales SRI, carga, restauración de backups, pasarela, rifas o web. No se ha medido cobertura porcentual ni capacidad productiva.

## Relación con los hitos

H0 conserva decisiones contables y operativas abiertas. H1 tiene base técnica local y verificación, pero falta endurecimiento/MFA para su aceptación completa. H2 tiene núcleo simulado con pruebas, pendiente de aprobación contable y reglas fiscales definitivas. H3–H6 no están terminados.

No se afirma «facturación madura» todavía. Para lograrla falta implementar y probar XML/XSD, firma, SOAP recepción/autorización/consulta, recuperación de respuestas ambiguas, RIDE, entrega privada, ajustes que correspondan y operación segura, junto a revisión contable.

## Próximo trabajo concreto

1. Resolver D01–D05 con emisor y contador: tipo de comprobante, tratamiento tributario, reglas de cálculo, identificación, series y ajustes.
2. Registrar ficha, XSD y catálogos oficiales exactos; preparar adaptador real aislado del simulador.
3. Integrar biblioteca de firma compatible y SOAP en ambiente SRI de pruebas; los certificados se reciben por canal seguro externo al repositorio.
4. Completar recuperación/conciliación, archivos privados, RIDE y correo; ejecutar T09–T19 del plan con evidencia real.
5. Aceptar el núcleo antes de comenzar rifas, pagos y web.

Publicación inicial autorizada por el usuario en [BETACRD01/Rifas-W-y-A](https://github.com/BETACRD01/Rifas-W-y-A); sin despliegue de servicios. No se generaron `.env`, certificados ni contraseñas dentro del proyecto. Los servicios de desarrollo pueden detenerse sin borrar los datos siguiendo la guía del backend.
