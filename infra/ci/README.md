# Plantilla de CI para GitHub Actions

`backend.yml` contiene la configuración preparada para ejecutar pruebas Django sobre PostgreSQL.

Está guardada como plantilla inactiva porque la conexión OAuth utilizada para la publicación inicial no tiene el permiso `workflow`; GitHub rechazó la creación de `.github/workflows/backend.yml`.

Para activarla posteriormente, una identidad autorizada con permiso de administrar workflows deberá colocar este archivo en `.github/workflows/backend.yml` y subirlo. No se ha ejecutado CI remoto. Las 46 pruebas y verificaciones documentadas se ejecutaron localmente.
