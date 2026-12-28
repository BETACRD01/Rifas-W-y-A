# Verificación de Rifas W&A

Las pruebas ejecutables actuales de `backend/tests/` verifican identidad JWT, renovación/revocación, propiedad de sesión, bloqueo por intentos, esquema, salud y ausencia del motor fiscal en aplicaciones y rutas.

Las antiguas pruebas de cálculo fiscal, numeración, emisores y eventos se retiraron con el motor duplicado. Su implementación vigente se verifica en Facturacion-SRI. Se usa PostgreSQL real, sin sustituirlo por SQLite.

Rifas, reservas, pagos y sorteos comerciales siguen pendientes y no se presentan como funcionalidad probada.
