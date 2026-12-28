# Web de pruebas de Rifas W&A

`index.html` incluye HTML, CSS y JavaScript de una compra ficticia. `server.py` es un adaptador HTTP de demostración que consume el motor externo sin importar Django, acceder a su base, firmar XML ni calcular numeración fiscal.

La compra no cobra dinero, reserva números ni participa en sorteos. Su comprobante se procesa exclusivamente en SRI_TEST. La lógica comercial real de rifas se construirá en el backend de esta plataforma.

## Abrir

La cuenta de integración debe existir en Facturacion-SRI, estar limitada a una plataforma/emisor de pruebas y guardarse en un archivo privado 600, propio del usuario:

`~/.config/rifas-wya-app/invoicing-demo.json`

Campos de configuración: `username`, `password`, `platform_id`, `issuer_id`. No copiar ese archivo dentro del repositorio. También se puede indicar su ubicación con `DEMO_CREDENTIAL_FILE`.

```sh
cd ~/Developer/Rifas-W-y-A/frontend
python3 server.py --port 8020
```

Abrir http://127.0.0.1:8020/. La API remota predeterminada es https://facturacionsri.duckdns.org/api/v1/. Se puede indicar otra URL de integración con `DEMO_API_BASE_URL`. No iniciar una segunda instancia si el puerto ya está ocupado.

La web conserva la referencia y UUID del comprobante entre recargas. Crear → validar → solicitar emisión → consultar autorización → descargar PDF/XML/ZIP. Un 202 indica procesamiento pendiente, no autorización. Las credenciales y JWT del proveedor permanecen en el servidor; el HTML no los recibe.

El adaptador de pruebas está limitado a una línea de ejemplo, una serie SRI_TEST autorizada y el impuesto de prueba de ese emisor. No es un backend comercial de reservas ni una pasarela de pagos.
