# Rifas W&A — instrucciones del proyecto

- Este proyecto contiene el backend de la plataforma de rifas y su página web. Estado real: `docs/11-estado-implementacion.md`.
- El motor de facturación está exclusivamente en `~/Developer/Facturacion-SRI`, con repositorio propio. Rifas lo consume por API HTTPS desde su servidor.
- No incorporar modelos de emisores, impuestos, comprobantes tributarios, secuenciales SRI, firma, XSD ni SOAP a este backend. No importar Django ni compartir base de datos con el motor externo.
- La web de demostración está en `frontend/`: HTML/CSS/JavaScript y un adaptador HTTP de pruebas. No representa reservas, pagos ni sorteos reales.
- La base Django actual conserva autenticación JWT, perfil, salud y OpenAPI. La lógica de rifas, reservas y pagos sigue pendiente; no afirmar que está implementada.
- Repositorio tratado como público: nunca escribir tokens, contraseñas, certificados ni `.env` en el código o en GitHub. Credenciales de integración solo en archivos privados fuera del repositorio.
- Claves locales del backend de rifas: `~/.config/rifas-wya-app/`; datos nuevos: `~/.local/share/rifas-wya-app/`; base `rifas_wya_app`, puerto lógico 55442 por socket privado.
- Los datos y secretos anteriores de `rifas-wya` se conservan como históricos; no ejecutar migraciones de la nueva aplicación sobre la antigua base de facturación.
- Archivos del celular: `~/inbox/`. Entregables: `~/outbox/`, disponibles con `outbox-pull`.
- No publicar en repositorios remotos sin autorización explícita para este producto.
- Verificar desde `backend/`: `uv sync --locked`, `uv run python scripts/dev.py start`, `uv run pytest`, `uv run ruff check . ../frontend`, `uv run python manage.py check` y OpenAPI. Usar PostgreSQL real.
