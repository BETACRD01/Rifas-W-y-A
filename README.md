# Servicio independiente de facturación — 0.2.0

API Django/DRF para integrar varias plataformas con emisores/RUC diferentes. La aplicación de rifas será un cliente posterior de este servicio. El repositorio conserva su nombre histórico; el backend actual se dedica exclusivamente a facturación.

## Disponible

- Plataforma integradora, membresías por operación y emisores autorizados por plataforma.
- Varios RUC; posibilidad de compartir un emisor sin mezclar documentos entre plataformas.
- JWT del servicio y contexto de plataforma obligatorio, con comprobación de permisos en API y servicios de dominio.
- Borradores, cálculos decimales, fotografías fiscales, control de versión e idempotencia por integración.
- Numeración transaccional por serie del emisor, evento persistente, Celery/Redis y auditoría.
- Migración del historial previo a un espacio inactivo sin concesiones automáticas.
- OpenAPI y pruebas sobre PostgreSQL; recorrido HTTP con worker real.

**La emisión sigue siendo simulada.** No se envía al SRI ni se generan todavía XML firmado o RIDE tributario. La configuración productiva permanece bloqueada.

## Empezar

[Guía de arranque e integración](backend/README.md). [Arquitectura independiente vigente](docs/12-servicio-facturacion-independiente.md). [Estado y evidencias](docs/11-estado-implementacion.md). [OpenAPI](docs/api/openapi.yaml).

Rifas, compras, pagos y frontend no forman parte del servicio Django y se desarrollarán después como aplicaciones consumidoras independientes. Los documentos 01–10 conservan el plan original para trazabilidad; la decisión 12 sustituye su supuesto de un backend único y un solo emisor.

Repositorio: [BETACRD01/Rifas-W-y-A](https://github.com/BETACRD01/Rifas-W-y-A). La plantilla de CI está inactiva en `infra/ci/` por falta de permiso OAuth `workflow`. No hay despliegue productivo ni secretos dentro del código.
