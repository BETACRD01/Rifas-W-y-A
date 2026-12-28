# Backend de Rifas W&A

Base Django de la plataforma: autenticación JWT, bloqueo por intentos, perfil y contrato OpenAPI. Las operaciones de rifas, reservas, órdenes y pagos están pendientes. La facturación es un servicio externo y no se ejecuta en este backend.

## Iniciar

```sh
cd ~/Developer/Rifas-W-y-A/backend
uv sync --locked
uv run python scripts/dev.py start
uv run python manage.py migrate
uv run python manage.py runserver 127.0.0.1:8030
```

El script crea claves privadas en `~/.config/rifas-wya-app/` y PostgreSQL en `~/.local/share/rifas-wya-app/`, exclusivamente por socket Unix. Base nueva: `rifas_wya_app`, puerto lógico 55442. No utiliza la antigua base `rifas_wya` ni la base del motor `facturacion_sri`. Conservar los datos anteriores; no migrar esta nueva estructura sobre ellos.

## Endpoints disponibles

- `GET /health/`: salud de este backend y de su base.
- `POST /api/v1/auth/token/`: autenticación propia de rifas.
- `POST /api/v1/auth/token/refresh/`: renovación de JWT.
- `POST /api/v1/auth/logout/`: revocación del refresh propio.
- `GET /api/v1/me/`: perfil autenticado.
- `GET /api/v1/schema/`: contrato autenticado.

La API de rifas no expone emisores, impuestos, comprobantes ni emisión SRI. La cuenta de un participante es distinta de la cuenta técnica con la que el servidor de la plataforma se conecta al proveedor de facturación.

## Verificar

```sh
uv run pytest -q
uv run ruff check . ../frontend
uv run ruff format --check . ../frontend
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
uv run python manage.py spectacular --file /tmp/rifas-openapi.yaml --validate --fail-on-warn
```

Para detener únicamente PostgreSQL de esta nueva aplicación: `uv run python scripts/dev.py stop`. No se arranca Redis ni un worker del motor fiscal.
