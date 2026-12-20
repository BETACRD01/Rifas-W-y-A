# Instrucciones del proyecto

- Proyecto local: `~/Developer/Rifas-W-y-A`.
- Consultar `docs/11-estado-implementacion.md` antes de interpretar documentos de planificación como funciones disponibles.
- Prioridad vigente: servicio independiente de facturación multiplataforma y multiemisor/RUC. Leer `docs/12-servicio-facturacion-independiente.md`.
- No añadir rifas, órdenes ni pagos al proyecto Django de `backend/`: serán consumidores separados por API. No importar sus modelos ni compartir su base.
- Toda operación de facturación requiere identidad, membresía/permisos por plataforma y emisor autorizado. Nunca usar un UUID/cabecera como autorización implícita.
- No simular autorización SRI como si fuera real.
- Repositorio público: nunca escribir tokens, contraseñas, certificados ni archivos `.env` dentro del repositorio.
- Secretos locales: `~/.config/rifas-wya/`; datos de desarrollo aislados: `~/.local/share/rifas-wya/`.
- Archivos enviados desde el celular: `~/inbox/`. Entregables para devolver: siempre `~/outbox/`; avisar que se descargan con `outbox-pull`.
- No subir archivos a repositorios remotos sin autorización explícita.
- Para verificar: desde `backend/`, `uv sync --locked`, `uv run python scripts/dev.py start`, `uv run pytest`, `uv run ruff check .`, `uv run python manage.py check` y validar esquema OpenAPI.
- Las pruebas de concurrencia requieren PostgreSQL real, nunca sustituir por SQLite.
