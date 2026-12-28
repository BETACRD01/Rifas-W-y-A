# Contrato del backend de rifas

| Método | Ruta | Uso |
| --- | --- | --- |
| GET | /health/ | Salud del backend y PostgreSQL |
| POST | /api/v1/auth/token/ | Autenticación propia de rifas |
| POST | /api/v1/auth/token/refresh/ | Renovación de JWT |
| POST | /api/v1/auth/logout/ | Revocación del refresh propio |
| GET | /api/v1/me/ | Perfil autenticado |
| GET | /api/v1/schema/ | Contrato OpenAPI autenticado |

Rifas, reservas, órdenes, pagos y resultados todavía no tienen endpoints comerciales implementados. Las rutas locales billing/ y platforms/ del motor antiguo se retiraron.

La API fiscal corresponde a Facturacion-SRI. El host frontend/server.py expone únicamente rutas limitadas de demostración /demo/session y /bridge/ para consumir ese proveedor, no su lógica interna.
