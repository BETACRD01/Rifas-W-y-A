# Infraestructura de desarrollo

`backend/scripts/dev.py` inicia/detiene PostgreSQL y Redis aislados mediante sockets Unix privados, con datos y secretos fuera del repositorio. Ver [guía del backend](../backend/README.md). La API usa el servidor Django de desarrollo, accesible solo por loopback.

No hay Docker/Compose, proxy HTTPS, despliegue productivo, backups automáticos ni monitoreo implementados. La configuración de producción está bloqueada en esta primera versión. La plantilla inactiva `infra/ci/backend.yml` define CI sobre PostgreSQL. La conexión OAuth actual no tiene permiso `workflow`, por lo que no se publica como workflow activo ni se ha ejecutado en GitHub. Ver [activación posterior](ci/README.md).
