# Rifas W y A — API y facturación primero

Backend inicial implementado con **Django 5.2, DRF y PostgreSQL**. Trabajamos en `~/Developer/Rifas-W-y-A`. El código actual permite autenticación JWT y un flujo de facturación **exclusivamente simulado**, sin validez tributaria ni envío al SRI.

## Disponible

- Usuario propio UUID, JWT con renovación/rotación, cierre de refresh y bloqueo de intentos fallidos.
- Permisos explícitos para consultar, crear, editar, validar y solicitar simulaciones; finanzas e emisión pueden asignarse por separado.
- Emisor sintético, series y categorías configuradas; borradores con cálculos decimales y fotografías de datos.
- Idempotencia, referencia de origen única, control de versión y numeración transaccional.
- Evento persistente en PostgreSQL; procesamiento idempotente con Celery/Redis, recuperación y auditoría.
- OpenAPI generado desde la aplicación, pruebas sobre PostgreSQL y recorrido HTTP con worker real.

## Iniciar localmente

Ver [backend/README.md](backend/README.md) para requisitos y comandos. Servicios de desarrollo y secretos se guardan fuera del repositorio. No hay contraseñas incluidas ni frontend ejecutable todavía.

## Estado y límites

[Estado de implementación](docs/11-estado-implementacion.md) es la referencia actual. Los documentos 01–10 conservan el plan original y describen también trabajo futuro. No debe interpretarse todo ese plan como implementado.

Faltan integración SRI real, firma/XML/XSD, RIDE, entregas, validación contable, MFA administrativo, rifas, pagos y web. El modo productivo está bloqueado deliberadamente en esta versión. Repositorio: [BETACRD01/Rifas-W-y-A](https://github.com/BETACRD01/Rifas-W-y-A). No se han desplegado servicios.

## Documentación

[Análisis](docs/01-analisis-propuesta.md), [hitos](docs/02-alcance-e-hitos.md), [arquitectura](docs/03-arquitectura.md), [facturación](docs/04-facturacion.md), [contrato preliminar](docs/05-contrato-api.md), [pruebas previstas](docs/06-plan-pruebas.md), [backlog](docs/07-backlog.md), [decisiones pendientes](docs/08-decisiones-pendientes.md), [seguridad](docs/09-seguridad-operacion.md) y [fuentes](docs/10-fuentes.md).
