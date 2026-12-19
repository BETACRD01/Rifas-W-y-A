# Contrato API preliminar

> Documento de planificación original. Para saber qué está implementado, consultar [estado actual](11-estado-implementacion.md).

Diseño para revisión, no endpoints implementados. El OpenAPI definitivo se escribirá y verificará en H1. Base propuesta: `/api/v1/`; JSON UTF-8; identificadores UUID; importes como cadenas decimales; fechas ISO 8601. Solo HTTPS en entornos compartidos.

## Operaciones de la primera entrega técnica

| Método y ruta relativa | Acceso previsto | Comportamiento |
| --- | --- | --- |
| `POST /auth/token/` | Credenciales válidas y controles de acceso | Obtener sesión API; límites y bloqueo por intentos |
| `POST /auth/token/refresh/` | Refresh válido | Rotar token y aplicar revocación según política |
| `POST /auth/logout/` | Autenticado | Invalidar refresh/sesión correspondiente |
| `GET /me/` | Autenticado | Perfil y permisos del usuario actual |
| `GET /billing/issuer/` | Finanzas con permiso de consulta | Datos públicos fiscales del emisor, nunca certificado ni contraseña |
| `PATCH /billing/issuer/` | Administrador con permiso de configuración y MFA | Cambios auditados y restricciones sobre series ya utilizadas |
| `POST /billing/documents/` | Finanzas con permiso de crear o servicio interno | Crear borrador, sin numerar; exige idempotencia |
| `GET /billing/documents/` | Finanzas; participante solo propios cuando exista integración | Lista filtrada y paginada; sin filtrar no se expone todo por defecto |
| `GET /billing/documents/{id}/` | Permiso y propiedad/ámbito del documento | Estados, totales y mensajes permitidos |
| `PATCH /billing/documents/{id}/` | Finanzas con permiso de edición | Solo borradores; control de versión para evitar sobrescritura concurrente |
| `POST /billing/documents/{id}/validate/` | Finanzas o servicio interno autorizado | Validación local y errores de campos; no envía al SRI |
| `POST /billing/documents/{id}/issue/` | Permiso de emisión; servicio de compras en integración | Solicita trabajo asíncrono, exige idempotencia y precondiciones |
| `POST /billing/documents/{id}/reconcile/` | Finanzas con permiso de conciliación | Consultar/recuperar estado ambiguo, sin nueva numeración |
| `GET /billing/documents/{id}/files/{kind}/` | Permiso por objeto; propietario para sus archivos finales | `kind`: `xml` o `ride`; descarga privada cuando disponible |
| `POST /billing/documents/{id}/deliveries/` | Finanzas con permiso de reenvío | Encolar entrega al correo fiscal registrado, sin emitir otra vez |
| `GET /billing/documents/{id}/events/` | Finanzas con permiso de auditoría | Historial depurado; no expone XML sensible ni secretos |

No se publican endpoints genéricos de «cambiar estado», «marcar autorizado» ni carga pública de certificados. La configuración del certificado se realizará por un canal operativo restringido. Correcciones posteriores a numeración requieren un flujo específico aún por cerrar; no se habilita `PATCH` libre.

## Acceso por rol

Visitante: sin acceso a facturación. Participante: lectura y descarga de sus documentos finales al integrar cuentas/compras; no crea ni emite desde el navegador. Operador/finanzas: solo permisos asignados; validar pago no concede automáticamente permiso de emisión o configuración. Administrador: configuración y gestión según permisos, con auditoría y MFA. El servicio de compras usa una identidad o llamada interna confiable, nunca un token de participante con privilegios elevados.

Los fallos de acceso a recursos ajenos devuelven `404` para evitar enumeración; un permiso de acción ausente sobre un recurso accesible devuelve `403`.

## Solicitud de borrador

Campos conceptuales obligatorios: referencia de origen, comprador (tipo e identificación, nombre, correo y dirección según reglas aplicables), moneda y líneas (código, descripción, cantidad, precio unitario y descuento). Cada línea se vincula a una categoría tributaria configurada; sus tarifas no se aceptan libremente desde el navegador. El emisor se deriva de la configuración autorizada del sistema.

El servidor recalcula subtotales, descuentos e impuestos. No se aceptan `total`, `status`, `sequence`, `access_key`, `authorized` ni identidad del actor como campos editables. El origen de pruebas debe ser sintético y no utilizable en producción.

## Respuestas y errores

- `201`: borrador creado; incluye `id`, versión, estados y totales calculados.
- `200`: lectura, actualización válida o recuperación del recurso original al repetir creación con la misma clave.
- `202`: emisión, consulta o entrega aceptada para procesamiento; incluye recurso u operación consultable y ubicación de seguimiento. No significa «autorizado» ni «correo entregado».
- `400`: datos inválidos, campos no permitidos o falta de idempotencia.
- `401`: autenticación ausente o inválida para rutas protegidas.
- `403/404`: acceso denegado conforme a la regla anterior.
- `409`: clave reutilizada con otro contenido, versión desactualizada o transición no permitida.
- `429`: límite de solicitudes; respuesta indica cuándo reintentar.
- `503`: indisponibilidad que impide aceptar la operación; no se confirma éxito sin persistirla.

Formato de error propuesto:

```json
{
  "code": "invalid_transition",
  "message": "El comprobante ya está bloqueado para emisión.",
  "fields": {},
  "request_id": "identificador-de-correlacion"
}
```

Los mensajes no incluyen trazas, contraseñas ni datos de otro comprador. Paginación propuesta: `count`, `next`, `previous`, `results`; tamaño por defecto 25 y máximo 100. Filtros de estado, fecha y referencia aplicados dentro del ámbito autorizado.

## Consistencia y reintentos

Borradores llevan `version`; modificaciones con versión desactualizada producen conflicto. Claves de idempotencia de operaciones fiscales se conservan según la política de retención y no se purgan mientras una solicitud pueda repetirse. Reintentar una emisión autorizada devuelve el mismo recurso sin reenviar al SRI. Una operación en marcha responde con su seguimiento; no abre otro trabajo paralelo.

## Integración posterior H4–H5

Se especificarán por separado `/raffles/`, disponibilidad, reservas, órdenes, pagos, boletos, resultados y webhooks de la pasarela. Registro, verificación de correo, recuperación de contraseña y eliminación de cuenta pertenecen a la fase web. La devolución y sus documentos fiscales también requieren contrato propio. Estas rutas no se consideran definidas por este borrador.
