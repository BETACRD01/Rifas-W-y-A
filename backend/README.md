# Backend Django — servicio independiente 0.2.0

Disponible para desarrollo local y pruebas; toda numeración y emisión actual pertenece a **SIMULATION**. No se comunica con SRI ni genera factura tributaria, XML firmado o RIDE. No activar ventas con esta versión.

## Requisitos

Python 3.13, `uv`, PostgreSQL 17 y Redis instalados. Se verificó en esta Mac con PostgreSQL 17. El script prefiere `/opt/homebrew/opt/postgresql@17/bin`; en otra instalación usar `RIFAS_PG_BIN` o binarios en PATH. No cambia servicios de otros proyectos.

Desde `~/Developer/Rifas-W-y-A/backend`:

```sh
uv sync --locked
uv run python scripts/dev.py start
uv run python manage.py migrate
uv run python manage.py bootstrap_simulation --username finanzas --platform rifas-demo --enable-issue
uv run python manage.py changepassword finanzas
uv run python manage.py runserver 127.0.0.1:8017
```

`changepassword` solicita la contraseña por terminal y aplica los validadores; no la escribir en código, comandos, chat o archivos dentro del repositorio. El comando muestra el UUID público de la plataforma para `X-Platform-ID`. Cada plataforma nueva recibe un emisor sintético distinto. `bootstrap_simulation` no establece contraseñas, no reemplaza datos ya existentes ni reinicia secuenciales. Sin `--enable-issue` concede finanzas sin permiso de solicitar simulación. No se crea un superusuario.

En otras dos terminales, dentro de `backend/`:

```sh
uv run celery -A config worker --pool=solo --concurrency=1 --loglevel=INFO
```

```sh
uv run celery -A config beat --schedule ~/.local/share/rifas-wya/celerybeat-schedule --loglevel=INFO
```

El worker procesa eventos. Beat revisa pendientes cada 30 segundos; eventos enviados sin completar se vuelven a despachar tras 60 segundos. Entregas repetidas no deben causar efectos duplicados. El pool `solo` es para desarrollo local, no una configuración productiva.

## Datos y secretos

- `~/.config/rifas-wya/django-secret-key` y `jwt-signing-key`: claves locales independientes, permisos 600.
- `~/.local/share/rifas-wya/`: PostgreSQL, socket Redis y logs; carpeta privada, permisos 700.
- PostgreSQL usa trust solo en socket Unix privado, sin escucha TCP. Redis también usa socket Unix sin puerto de red. La API escucha únicamente `127.0.0.1`.
- Configuración externa opcional: `DJANGO_SECRET_KEY`, `JWT_SIGNING_KEY`, `APP_ENV`, `PGHOST`, `PGPORT`, `PGUSER`, `PGPASSWORD`, `PGDATABASE`, `CELERY_BROKER_URL`. No crear `.env` en el proyecto.
- `APP_ENV` solo admite `local` y `test`; otros valores fallan al iniciar. DEBUG está desactivado por defecto.

En CI o infraestructura existente se pueden proporcionar esas variables y omitir `scripts/dev.py`. Para crear solo claves externas: `uv run python scripts/dev.py keys`.

## Recorrido API

Base local: `http://127.0.0.1:8017/api/v1/`. El servicio tiene sus propias cuentas y base de datos. Rifas y otras aplicaciones lo consumen desde sus respectivos backends, sin importar sus modelos Django ni consultar esta base directamente. Obtener JWT en `POST auth/token/` con usuario/contraseña; usar `Authorization: Bearer <access>` en las rutas privadas. No guardar tokens en archivos del repositorio. OpenAPI privado en `GET schema/`.

Consultar `GET platforms/` para obtener únicamente las plataformas autorizadas de la cuenta. Todas las rutas `billing/` requieren además `X-Platform-ID: <UUID>`. Ese UUID no concede acceso: se comprueban membresía, permiso Django y permiso de operación en la plataforma. Usar una cuenta técnica por integración; nunca publicar su contraseña ni sus tokens en el frontend.

`GET billing/issuers/` lista solo los emisores autorizados. `GET billing/issuer/` conserva una consulta singular: si existen varios emisores autorizados, exige `?issuer_id=<id>`. Las series incluyen su `issuer_id`. Los documentos incluyen plataforma y emisor de origen, ambos definidos por el servidor.

1. Consultar `GET billing/series/` y `GET billing/tax-categories/` para obtener la serie y categoría de simulación disponibles.
2. Crear borrador en `POST billing/documents/` con cabecera `Idempotency-Key` y el cuerpo de ejemplo de abajo.
3. Validar con `POST billing/documents/{id}/validate/`, cuerpo `{"version": 1}`.
4. Solicitar simulación con `POST billing/documents/{id}/issue/`, cabecera `Idempotency-Key` para esa operación y cuerpo `{"version": 2}`.
5. Consultar `GET billing/documents/{id}/` hasta `stage=SIMULATED`; el estado fiscal sigue siendo `NOT_SENT`.
6. Consultar historial en `GET billing/documents/{id}/events/`.

Ejemplo sintético; sustituir `series_id` por el identificador consultado:

```json
{
  "origin_reference": "TEST-ORDER-001",
  "series_id": 1,
  "currency": "USD",
  "buyer": {
    "identification_type": "TEST",
    "identification": "TEST-BUYER",
    "name": "Comprador sintético",
    "email": "buyer@example.invalid",
    "address": "Dirección de prueba"
  },
  "lines": [{
    "code": "DEMO",
    "description": "Concepto de prueba",
    "quantity": "1.000000",
    "unit_price": "10.000000",
    "discount": "0.00",
    "tax_code": "DEMO_ZERO"
  }]
}
```

Precios y cantidades se envían como cadenas decimales. `DEMO_ZERO` es una categoría artificial, no una decisión sobre los impuestos de las rifas. El servidor rechaza campos como total, estado o secuencial. Descuentos son importes por línea; redondeo HALF_UP por línea a dos decimales, política de simulación aún pendiente de revisión contable.

`PATCH billing/documents/{id}/` exige `version`, comprador completo y líneas completas; solo antes de validar. Los listados requieren `view_document` y permiso de lectura en la plataforma; siempre se filtran por esa plataforma y sus emisores autorizados. No está implementada aún la lectura de documentos propios para participantes.

`POST auth/logout/` revoca el refresh propio. El access token ya emitido conserva su vigencia máxima de cinco minutos; el bloqueo/desactivación del usuario impide usarlo. La limitación API en memoria es local por proceso y no sustituye un límite distribuido en producción; el bloqueo Axes de fallos de acceso persiste en PostgreSQL.

## Verificación

```sh
uv run python manage.py check
uv run python manage.py makemigrations --check --dry-run
uv run pytest -q
uv run ruff check .
uv run ruff format --check .
uv run python manage.py spectacular --file ~/outbox/Rifas_WyA_API_OpenAPI_inicial.yaml --validate --fail-on-warn
uv run python scripts/smoke_local.py
```

Las pruebas usan una base temporal `test_rifas_wya`; el usuario PostgreSQL necesita permiso de crear esa base. El smoke inicia y detiene su servidor HTTP y worker, requiere puerto 8017 libre y deja un comprobante sintético para auditoría; su usuario efímero queda desactivado y sin contraseña utilizable. Sus logs internos no contienen tokens.

Para detener desarrollo: Ctrl+C en API, worker y beat; después `uv run python scripts/dev.py stop`. Los datos se conservan y no hay borrado automático.

## Actualizar desde 0.1

Respaldar la base y detener API/workers antes de `migrate`. El historial sin integración identificada pasa a `legacy-import`, inactivo y sin membresías automáticas. No se pierden secuenciales ni fotografías fiscales. Las claves antiguas se prefijan por actor para conservar colisiones previas. Esta migración de datos es irreversible: para volver atrás se necesita un respaldo.

Los clientes antiguos deben añadir `X-Platform-ID` y usar claves por plataforma/operación; no se concede acceso global por compatibilidad. Repetir la misma solicitud con otra cuenta de la misma plataforma devuelve el documento original. La misma referencia de origen puede existir en plataformas diferentes. La numeración sigue perteneciendo al emisor y su serie, incluso cuando dos plataformas la comparten.

Para comprobar conservación de datos anteriores en una base temporal: `uv run python scripts/check_legacy_migration.py`. Se crea y elimina únicamente esa base temporal; requiere permiso PostgreSQL de crear bases.

## Próxima integración

Cerrar las decisiones fiscales con el contador; fijar ficha/XSD; integrar firma y SOAP SRI de pruebas, consultas de recuperación, RIDE, archivos privados y entrega. No existen aún `reconcile`, archivos, reenvíos ni edición de emisor por API. La administración web queda pendiente de MFA; no se expone Django Admin en esta entrega.
