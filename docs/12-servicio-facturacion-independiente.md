# Separación de responsabilidades

| Proyecto | Responsabilidad |
| --- | --- |
| ~/Developer/Rifas-W-y-A | Backend y web de rifas; cliente de la API fiscal |
| ~/Developer/Facturacion-SRI | Motor reutilizable de facturación, emisores, cálculo, numeración, firma y autorizaciones |

La instrucción vigente es retirar el motor de este repositorio y mantenerlo en su proyecto independiente. La integración es HTTP con identidad técnica y permisos por plataforma/emisor; no comparte modelos ni base de datos.

La plataforma conserva referencias de las solicitudes al proveedor. Los certificados, claves de firma, XML y contadores fiscales pertenecen al servicio externo.

La demostración utiliza SRI_TEST. Reorganizar estos proyectos no activa facturación real ni implementa automáticamente reservas o pagos comerciales.
