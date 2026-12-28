# Estado real de Rifas W&A

## Separación aplicada

Aquí quedan el backend de rifas y su web. Se retiró la copia antigua del motor fiscal: apps billing/platforms/outbox/audit, sus modelos, migraciones, cálculos, numeración, tareas, endpoints y pruebas específicas.

El motor vigente continúa intacto en ~/Developer/Facturacion-SRI/, con repositorio, base y despliegue propios.

## Disponible

- Base Django/DRF: usuario UUID, JWT, renovación/revocación y bloqueo de intentos.
- Perfil, salud y OpenAPI.
- Web HTML/CSS/JavaScript de compra ficticia y adaptador HTTP al motor externo.
- Base nueva rifas_wya_app, socket privado y puerto lógico 55442.

## Pendiente

Todavía no se implementan rifas comerciales, reservas, boletos asignados, órdenes confirmadas, pagos ni resultados. La web no cobra ni reserva boletos reales.

El código anterior se respaldó en ~/outbox/Rifas_W_y_A_separacion/. Los datos y secretos históricos de rifas-wya se conservaron fuera del repositorio. No se ejecutan nuevas migraciones sobre la antigua base fiscal ni se reinician secuenciales.

Las especificaciones originales que describían un backend compartido quedan sustituidas por la separación actual.
