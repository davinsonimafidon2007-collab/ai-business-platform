# Guía de importación de vehículos Alemania → España

Guía de referencia para importar un vehículo de Alemania a España con esta
aplicación (uso personal, sin login). Se basa en el flujo real de la app:
candidato → pegador de texto del anuncio → análisis económico → expediente de
documentos → completado. Los importes son estimaciones de trabajo del perfil
España del motor de cálculo, **no asesoramiento fiscal**; contrastar con
gestoría, ITV, DGT y AEAT antes de pagar nada.

## 1. Antes de comprar: calculadora de importación DE → ES

Pantalla: `Calculadora de importación DE → ES` (import-calculator).

Datos que introduce el usuario:
- **Precio de compra** del vehículo en Alemania (EUR).
- **Tipo de vendedor**: particular (régimen de margen, IVA no repercutido) o
  concesionario/profesional (IVA pleno 21% sobre la compra).
- **CO₂ (g/km)**: necesario para el **IEDMT** español.
- **Precio de venta estimado** en España (EUR).
- Costes opcionales: transporte, matriculación, ITV, gestoría, otros.

Resultado que devuelve el motor (`ProfitAnalyzer`, 100 % testeado):
- Coste total de importación, beneficio neto y ROI.
- Nivel de riesgo (bajo/medio/alto) y recomendación (comprar / considerar / rechazar).
- Desglose de costes por línea (compra, transporte, matriculación, impuestos, ITV, comisión, reparación, otros).
- **Precio máximo de compra recomendado** dado un precio de venta esperado y
  unos mínimos de margen/ROI (límite por margen o por ROI, el más restrictivo).

Perfil España usado por defecto (costes fijos estimados):
- Transporte puerta a puerta DE→ES: 1200 €
- Matriculación + tasas DGT: 450 €
- ITV de importación: 90 €
- Gestoría + transferencia: 280 €
- Otros (seguro tránsito, imprevistos): 200 €
- Impuestos sobre la compra (particular/VO): 10 % efectivo sobre el precio de compra
- Comisión intermediación: 4 %
- Reparación estimada: 3 %
- **IEDMT**: sí, por tramo de CO₂ (ver sección 3).

## 2. Pegador de texto del anuncio (sin scraping)

Pantalla: `Candidatos manuales` (manual-candidates), paso 2.

Se pega el texto del anuncio (copiado a mano del anuncio de mobile.de,
AutoScout24, coches.net, etc.; la app **no raspas webs de terceros**) y el
sistema extrae automáticamente: marca, modelo, versión, año, kilómetros,
precio, combustible, transmisión, tipo de vendedor y ubicación.

Flujo:
1. Nueva sesión → crear candidato manual.
2. Pegar texto del anuncio → extraer campos.
3. Completar/corregir campos a mano si faltan.
4. Calcular rentabilidad (motor económico con perfil España).
5. Ver en el ranking global (manuales vs automáticas).
6. Abrir el expediente de importación para llevar los documentos.

## 3. IEDMT (Impuesto Especial de Vehículos de Tracción Mecánica) — España 2025

Impuesto de matriculación español aplicado en el destino (España) sobre la
base imponible del vehículo, según emisiones CO₂ (tramos normativa 2025):

| CO₂ (g/km) | Tipo impositivo | Sobre |
|------------|-----------------|-------|
| hasta 120  | 0 %             | base imponible |
| 121 - 159  | 4,75 %          | base imponible |
| 160 - 199  | 9,75 %          | base imponible |
| 200 en adelante | 14,75 %    | base imponible |

Si el vendedor es concesionario/profesional, se aplica IVA pleno 21 % +
IEDMT. Si es particular, rige el régimen de margen simplificado (el IEDMT
sigue aplicando al matricular en España).

Versión de tramos usada por la app: `IEDMT_VERSION = "2025"`.

## 4. Expediente de importación — 8 documentos (checklist)

Pantalla: `Candidatos manuales` → paso 6 "Expediente de importación".
Cada documento tiene estado (pendiente / completado / no aplica), fecha y
notas; el progreso se calcula automáticamente y el expediente puede marcarse
como completado cuando todos los documentos están resueltos.

| Clave | Documento | Qué es / cuándo se necesita |
|-------|-----------|-----------------------------|
| `teil_i` | Teil I (Fahrzeugschein) | Permiso de circulación alemán. Lo entrega el vendedor; lo necesitas para circular con placas de exportación y para la ITV española. |
| `teil_ii` | Teil II (Fahrzeugbrief) | Título de propiedad alemán. Indispensable para demostrar que el vendedor es el dueño y para la matriculación en España. |
| `coc` | COC (Certificado de Conformidad) | Certificado del fabricante con emisiones CO₂ y datos técnicos. Lo pide al vendedor o se solicita duplicado a la marca (tarda días/semanas). Sin CO₂ del COC no se calcula bien el IEDMT. |
| `factura_compra` | Factura o contrato de compra | Justifica el precio pagado y el vendedor (particular vs concesionario → define si aplica IVA pleno o régimen de margen). |
| `iedmt_576` | Modelo 576 (IEDMT) | Autoliquidación del Impuesto de Matriculación ante la AEAT. Se paga antes de matricular en España; el tipo depende del CO₂ (ver tabla sección 3). |
| `itv_importacion` | ITV de importación | Inspección técnica en España para vehículos matriculados en el extranjero. Requiere documentación del vehículo (parte del COC/parte técnico). |
| `matriculacion_dgt` | Matriculación DGT | Solicitud de matriculación en España con número de matrícula español. Se entrega la documentación completa (factura, parte I/II, ITV, justificante IEDMT, DNI, etc.). |
| `placas_exportacion` | Placas de exportación alemanas | Placas rojas alemanas (o seguro temporal de tránsito) para llevar el vehículo de Alemania a España sin matricularlo todavía allí. |

Requisito para marcar el expediente como completado: `puede_completarse()`
(devuelto por el backend) — todos los documentos deben tener estado
resuelto (completado o no aplica).

## 5. Cómo usarlo en la app (resumen de pantallas)

| Pantalla | Ruta | Para qué sirve |
|----------|------|----------------|
| Calculadora de importación | `/import-calculator` | Coste total, beneficio, ROI, riesgo, precio máximo de compra. |
| Candidatos manuales | `/manual-candidates` | Pegar anuncio, extraer campos, analizar, expediente de documentos. |
| Búsqueda de vehículos | `/search` | Buscar vehículos en proveedores (AutoScout24, coches.net, …) con filtros y análisis de rentabilidad. |
| Detalle de oportunidad | `/opportunities/[id]` | Resumen, fases de aprobación, simulación de costes what-if, enlace al anuncio original. |
| Dashboard | `/` | KPIs, flujo de fases de los trámites, aprobaciones pendientes, actividad reciente. |

## 6. ¿Qué no hace esta app

- **No hace scraping** de mobile.de, AutoScout24 ni coches.net. Los anuncios se
  introducen manualmente (pegador de texto) o se consultan a través de los
  proveedores configurados de la app.
- **No gestiona pagos ni trámites oficiales** con la DGT, ITV o AEAT. Solo
  lleva el checklist de documentos y el cálculo económico.
- **No es asesoramiento fiscal ni legal.** Los tipos de IEDMT, IVA y costes son
  estimaciones del perfil España; validar con gestoría antes de operar.

## 7. Diferencia con la guía de Valken

La app no incluye una guía paso a paso estilo Valken por diseño; en su lugar
incorpora directamente las herramientas que necesita el importador: calculadora
de costes, pegador de anuncios y expediente de documentos. Esta guía cubre el
mismo terreno (documentos Teil I/II, COC, IEDMT 576, ITV, matriculación DGT,
placas de exportación) integrada con el flujo real de la aplicación.
