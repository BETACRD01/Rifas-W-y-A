# Verificación de Rifas W&A

Pruebas actuales: identidad JWT, renovación/revocación, propiedad de sesión, bloqueo por intentos, perfil/esquema autenticados, salud PostgreSQL y ausencia del antiguo motor en aplicaciones y rutas.

Las pruebas de cálculo fiscal, secuenciales, emisores y worker se mantienen en Facturacion-SRI. Los futuros flujos de reservas concurrentes, expiración, pagos y sorteos requieren sus propias pruebas antes de declararlos funcionales.

La web conserva una demostración de compra ficticia y de su comprobante externo en SRI_TEST. No demuestra una compra comercial ni un pago. Evidencias fiscales y descargas se guardan fuera de GitHub.
