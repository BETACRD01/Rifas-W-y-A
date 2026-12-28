# Infraestructura de Rifas W&A

El backend usa PostgreSQL local propio por socket privado, base `rifas_wya_app` y puerto lógico 55442. El script de desarrollo no inicia el motor fiscal ni Redis.

La web de pruebas se sirve por loopback y consume Facturacion-SRI por HTTP. La infraestructura fiscal, los certificados, la numeración y los respaldos de comprobantes pertenecen al servicio independiente. Este repositorio no los administra.

La plantilla de CI en `ci/` corresponde únicamente a esta base de rifas. No hay todavía un despliegue productivo de reservas, pagos ni sorteos.
