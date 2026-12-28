> Alcance histórico de la propuesta. La arquitectura vigente y el estado real están en los documentos 03 y 11. El motor de facturación se desarrolla fuera de este repositorio.

# Fuentes y alcance de verificación

> Documento de planificación original. Para saber qué está implementado, consultar [estado actual](11-estado-implementacion.md).

## Documento del usuario

`Propuesta_Integral_Plataforma_Rifas_Actualizada.docx`, recibido desde `/Users/macbookairm1/Downloads/`, fechado el 17 de diciembre de 2026. Se extrajo y revisó el contenido completo de párrafos y tablas para analizar requisitos. No se editó ni se incorporó el archivo original a este repositorio público. La trazabilidad utiliza sus números de sección.

## Referencias oficiales consultadas

Consulta: 18 de diciembre de 2026, fecha local del entorno.

- [SRI — Facturación electrónica](https://www.sri.gob.ec/facturacion-electronica): portal de información técnica; lista ficha OFFLINE 2.34 y esquemas. Se verificó la página, no el contenido íntegro de la ficha/XSD. Los archivos exactos, endpoints y reglas aplicables deben verificarse y registrarse en H0–H3.
- [Django — documentación 5.2](https://docs.djangoproject.com/en/5.2/): referencia para estructura de proyecto, modelos, migraciones, pruebas y despliegue.
- [Django — publicación de 5.2](https://www.djangoproject.com/weblog/2025/apr/02/django-52-released/): identifica la rama como LTS. La selección de parches y compatibilidad se realizará al implementar.
- [DRF — permisos](https://www.django-rest-framework.org/api-guide/permissions/): autorización por vista/objeto y necesidad de restringir listados conforme al ámbito del usuario.

Las recomendaciones de módulos, eventos persistentes, contratos, hitos y pruebas son diseño propuesto en esta entrega. No son citas normativas ni requisitos textuales añadidos al DOCX.

No se verificaron políticas de tiendas móviles, elegibilidad de una pasarela concreta, permisos del organizador, impuestos específicos ni plazos regulatorios. No se usan esas cuestiones como hechos resueltos para iniciar ventas.
