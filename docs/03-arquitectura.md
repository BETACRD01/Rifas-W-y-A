# Arquitectura de Rifas W&A

Este repositorio contiene la plataforma de rifas y su web. El motor fiscal vive en un proyecto independiente.

```mermaid
flowchart LR
  WEB[Web de rifas] --> API[Backend de rifas]
  API --> DB[(PostgreSQL de rifas)]
  API -->|HTTPS con cuenta técnica| FAC[Facturacion-SRI]
  FAC --> SRI[SRI de pruebas]
```

La base Django actual ofrece autenticación, perfil, salud y OpenAPI. Rifas, reservas, órdenes, pagos y sorteos siguen pendientes. No se comparten modelos ni bases de datos con el motor fiscal.

El adaptador de demostración frontend/server.py prueba la integración externa mediante HTTP; no sustituye el backend comercial de reservas y pagos.
