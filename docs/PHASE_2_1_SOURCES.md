# Fase 2.1 — fuentes y límites operativos

## Fuentes autorizadas

- **mobile.de**: el portal documenta Search-API/Ad-Integration, Ad-Stream e Insights-API. Requieren una cuenta/API autorizada; no se habilita scraping como alternativa.
  Documentación: <https://services.mobile.de/manual/index.html>
- **AutoScout24**: la Search API para datos de vehículos se ofrece mediante contacto comercial y credenciales. La Listing Creation API sirve para inventario propio y no sustituye el acceso autorizado a búsquedas de mercado.
  Documentación: <https://www.autoscout24.de/haendlerportal/schnittstelle-search-api/> y <https://listing-creation.api.autoscout24.com/docs>

## Estado en esta aplicación

- `mobile_de` y `autoscout24` son adaptadores separados y reportan errores de autenticación/disponibilidad al orquestador.
- Los proveedores `*_fixture` son exclusivamente datos offline de pruebas. Nunca deben habilitarse como fallback silencioso en modo `live`.
- La API marca fuentes, confianza y datos no disponibles; no convierte precios anunciados en precios de transacción.
- Las búsquedas en segundo plano existentes permiten persistir una orden y consultar su estado. La ejecución continua de 5–10 minutos, cancelación y actualización incremental requieren un worker/cola y credenciales reales; no se simulan mientras esos recursos no estén configurados.

## Activación segura

Para producción se debe configurar una cuenta autorizada del proveedor, límites de tasa, almacenamiento de credenciales fuera de Git y `ES_DATA_MODE=live`. Sin esos requisitos, cualquier resultado de comparables españoles debe considerarse no disponible, no una oportunidad de mercado.
