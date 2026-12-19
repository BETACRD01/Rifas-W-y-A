# Pruebas

Las pruebas ejecutables actuales están en `backend/tests/`: autenticación, autorización, decimales, idempotencia, estados, recuperación del evento persistente y concurrencia real en PostgreSQL. El recorrido con HTTP y worker Celery real está en `backend/scripts/smoke_local.py`.

Ver comandos en [backend/README.md](../backend/README.md), resultados en [estado de implementación](../docs/11-estado-implementacion.md) y escenarios de la plataforma completa en [plan de pruebas](../docs/06-plan-pruebas.md). Rifas, pagos, SRI real y web todavía no tienen implementación ni pruebas ejecutadas.
