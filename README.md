# Rifas W&A — backend y web

Proyecto de la plataforma de rifas. El motor de facturación se mantiene en [Facturacion-SRI](https://github.com/BETACRD01/Facturacion-SRI), un servicio independiente al que esta plataforma se conecta mediante API.

## Contenido actual

- `backend/`: base Django/DRF de rifas con autenticación JWT, bloqueo por intentos, perfil, salud y OpenAPI. La lógica de rifas, reservas, órdenes, pagos y sorteos todavía está por implementar.
- `frontend/`: web HTML/CSS/JavaScript de compra ficticia de boletos y un adaptador HTTP de pruebas. Puede recorrer la facturación externa en SRI_TEST y descargar PDF/XML/ZIP.
- `docs/`: alcance, arquitectura y próximos pasos de la plataforma.

El backend no contiene el antiguo motor: se retiraron sus modelos fiscales, cálculos, numeración, emisor, procesamiento y endpoints. Los datos históricos se conservaron fuera de este proyecto y no se reiniciaron secuenciales.

## Arranque

Backend: consultar [backend/README.md](backend/README.md). Web de pruebas: [frontend/README.md](frontend/README.md).

El flujo es: **web de rifas → servidor de la plataforma → API externa Facturacion-SRI → SRI de pruebas**. Las credenciales técnicas se guardan en el servidor de la plataforma. La emisión tributaria real permanece bloqueada en el servicio externo.

[Estado real](docs/11-estado-implementacion.md) · [Separación de proyectos](docs/12-servicio-facturacion-independiente.md) · [Integración fiscal](docs/04-facturacion.md)
