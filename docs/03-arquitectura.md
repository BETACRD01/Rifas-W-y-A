# Arquitectura propuesta

> Documento de planificación original. Para saber qué está implementado, consultar [estado actual](11-estado-implementacion.md).

> Decisión posterior del usuario: facturación será un servicio independiente multiplataforma/multiemisor. La arquitectura vigente está en [decisión 12](12-servicio-facturacion-independiente.md); el monolito descrito abajo queda como historial.

## Decisión inicial

Monolito modular Django con Django REST Framework. PostgreSQL es la fuente de verdad; Redis y Celery gestionan trabajo asíncrono. La web React y el futuro móvil consumen `/api/v1/`. Separar la facturación por interfaz y dominio permite extraerla como servicio después si existe una necesidad operativa demostrada.

Se propone evaluar Django 5.2 LTS con el parche soportado vigente y una versión de Python compatible al arrancar H1. DRF, Celery y bibliotecas de firma deben probarse en conjunto y fijarse en un archivo de dependencias reproducible. Esta entrega no fija ni instala versiones. La documentación de [Django 5.2](https://docs.djangoproject.com/en/5.2/) es referencia del diseño.

```mermaid
flowchart LR
  WEB[Web React] --> API[API Django REST]
  MOV[Flutter futuro] -.-> API
  API --> IAM[Identidad y permisos]
  API --> RIF[Rifas y reservas]
  API --> PAY[Órdenes y pagos]
  API --> BILL[Facturación]
  PAY --> OUT[Eventos persistentes]
  BILL --> OUT
  OUT --> WORK[Despachador y Celery]
  WORK --> SRI[Adaptador SRI]
  WORK --> MAIL[Correo y RIDE]
  API --> DB[(PostgreSQL)]
  WORK --> DB
  MAIL --> OBJ[Almacenamiento privado]
```

El diagrama representa relaciones previstas; no servicios instalados.

## Módulos y responsabilidades

| Módulo Django previsto | Responsabilidad | Restricción |
| --- | --- | --- |
| `accounts` | Usuario, autenticación, roles y permisos | Modelo de usuario propio desde primera migración |
| `audit` | Acciones sensibles y correlación | Registros no editables mediante API operativa |
| `billing` | Emisor, compradores, comprobantes, líneas, impuestos y numeración | No consulta tablas de rifas para calcular el comprobante |
| `integrations/sri` | XML/XSD, firma, SOAP y lectura de respuestas | Sin acceso desde navegador ni endpoints que acepten URLs arbitrarias |
| `notifications` | Entrega y reenvío de documentos | No modifica autorización tributaria |
| `outbox` | Eventos persistentes y despacho recuperable | Consumidores idempotentes; Redis no es fuente de verdad |
| `raffles` | Rifas, números, reservas, resultados y boletos | Unicidad y transacciones en PostgreSQL |
| `orders` | Compra y fotografía de precios/condiciones | No acepta totales impuestos por el navegador |
| `payments` | Métodos, validación, webhooks, conciliación y reembolsos | Estado de pago independiente del estado tributario |
| `reporting` | Informes y exportación por permisos | Evitar extraer datos personales sin necesidad |

`billing`, `accounts`, `audit`, `outbox` y adaptadores se construyen primero. Los demás aparecen en H4–H5.

## Modelo conceptual de datos

| Entidad | Datos y relaciones principales | Invariante |
| --- | --- | --- |
| Emisor | RUC, razón social, direcciones y configuración fiscal | Un emisor operativo inicial; secretos referenciados, nunca campos públicos |
| PuntoEmision | Emisor, establecimiento, punto y ambiente | Configuración validada antes de numerar |
| Comprador | Tipo/número de identificación, nombre, correo, dirección | Fotografía fiscal dentro del comprobante; cambios posteriores no lo reescriben |
| Comprobante | UUID, emisor, ambiente, tipo, secuencial, clave, origen y estados | Unicidad de clave y de emisor/ambiente/tipo/establecimiento/punto/secuencial |
| LineaComprobante | Concepto, cantidad, precio, descuento y tributos | Decimal; reglas de precisión y redondeo versionadas |
| Serie | Emisor, ambiente, tipo, establecimiento, punto y siguiente secuencial | Bloqueo en transacción; nunca reutilizar numeración asignada |
| IntentoSRI | Comprobante, operación, fecha, resultado y correlación | Conservar historial; respuestas sensibles privadas |
| ArchivoFiscal | Tipo, versión, ubicación privada e integridad | Asociado al comprobante y a su estado, sin URL pública permanente |
| Entrega | Comprobante, destino, intentos y resultado | Reenviar no vuelve a emitir |
| RegistroIdempotencia | Actor/cliente, operación, clave y solicitud normalizada | Misma clave con contenido distinto produce conflicto |
| EventoSalida | Tipo, entidad, versión, fecha y procesamiento | Commit junto a la operación que lo origina |
| Pago/Orden futuros | Compra, importe, moneda y estado verificado | Vinculación de origen única por comprobante/tipo según reglas aprobadas |

Montos JSON como cadenas decimales; dinero sin coma flotante binaria. Fechas técnicas en UTC; fechas tributarias y cortes con zona del emisor explícita. No asumir que todo el país comparte la misma zona.

## Límite transaccional

La futura confirmación de pago, asignación de boletos y evento para solicitar facturación se guardan en una transacción local. El trabajador procesa el evento después del commit. Si la cola falla, el evento sigue en PostgreSQL para recuperarlo. Una tarea entregada dos veces no crea dos comprobantes. No se mantiene una transacción abierta esperando SRI, correo o pasarela.

La API de facturación recibe una referencia de origen y datos fiscales congelados desde un servicio interno confiable. La existencia de esa referencia no demuestra que un pago esté confirmado: el servicio valida ese requisito antes de solicitar emisión.

## Accesos

Autenticación JWT para API según propuesta, rotación/revocación a diseñar; sesión y MFA para administración. Secretos de firma disponibles solo al trabajador autorizado. Operador y contador son permisos explícitos, no equivalentes a superusuario. Los listados deben filtrar por propietario, además de revisar acceso a objetos individuales; [DRF documenta ambos límites](https://www.django-rest-framework.org/api-guide/permissions/).
