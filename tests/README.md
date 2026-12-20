# Pruebas del servicio de facturación

Pruebas ejecutables en `backend/tests/`: identidad, permisos por plataforma, aislamiento de emisores/documentos, decimales, idempotencia, estados, eventos recuperables y concurrencia real en PostgreSQL. Estado actual: **75 pruebas aprobadas**.

El recorrido HTTP + Redis + Celery real está en `backend/scripts/smoke_local.py`. La migración de la base anterior se verifica en una base temporal con `backend/scripts/check_legacy_migration.py`.

Ver [guía del backend](../backend/README.md), [evidencias y límites](../docs/11-estado-implementacion.md) y [arquitectura vigente](../docs/12-servicio-facturacion-independiente.md). SRI real, rifas, pagos y web no están implementados ni probados en esta entrega.
