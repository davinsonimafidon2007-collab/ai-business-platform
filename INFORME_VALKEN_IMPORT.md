# Informe de Ingeniería Inversa Funcional — Valken Import

**Solo investigación e informe. Fase 3.0 (implementación) pendiente de revisión de este informe.**

---

## Metadatos de la investigación

| Campo | Valor |
|---|---|
| Fecha de investigación | 30 de diciembre de 2026 |
| Dominio investigado | https://valkenimport.eu (incluye /app) |
| Estado del sitio al consultar | Público, sin login requerido para las secciones vistas |
| Idioma | Español |
| Rama de referencia (repo propio) | `main`, SHA `e5e30bd` |
| Repositorio propio | https://github.com/davinsonimafidon2007-collab/ai-business-platform.git |
| Alcance | Solo observar páginas públicas, sin copiar activos, sin evitar auth/paywalls, sin backend |
| Etiquetas de veracidad usadas | **Observado** | **Inferido** | **No accesible** |

---

## 1. Resumen ejecutivo (máx. 1 página)

### Qué es Valken Import en la práctica

Valken Import es un sitio de servicio en español dirigido a personas particulares que quieren importar un coche de Alemania a España. No es un marketplace de vehículos: **no vende coches** (se declara explícitamente). Su oferta combina:

- Una **calculadora gratuita** ("¿Te compensa traerlo?") que estima si importar un coche concreto compensa económicamente.
- Un **listado de oportunidades** de coches (cargado dinámicamente); el listado completo es de pago, Premium a **9,99 €/mes, IVA incluido**, con renovación automática y 14 días de desistimiento.
- Un **formulario de solicitud de gestión de trámites** ("¿Prefieres que lo tramitemos nosotros?"): un profesional se encarga de impuestos, Tráfico y matrícula; el usuario solo recoge el coche. Servicio gestionado hecho por un humano.
- **Preguntas frecuentes** y una **guía paso a paso** de importación (esta última marcada como "Cargando… / Próximamente").
- Un área de cliente **"Mi garaje"** con entrar/registrarse, anunciada en el menú pero cuya interfaz no está operativa públicamente (está en estado "Próximamente").

Los cálculos son **orientativos, no asesoramiento fiscal**. Contacto: valkenimport@gmail.com.

### Journey que cubre y el que no

| Etapa del journey (DE → ES) | ¿Valken la cubre? | Cómo |
|---|---|---|
| 1. Definir necesidades/presupuesto | Parcial | Calculadora gratuita "¿Te compensa?" |
| 2. Buscar y filtrar anuncios | Parcial | Listado de oportunidades; completo solo Premium |
| 3. Evaluar anuncio (precio, IVA, TÜV, historial…) | Parcial | Calculadora + valor oficial (tablas BOE) orientativo |
| 4. Preguntas al vendedor / negociación | No | No hay guion ni contacto con el vendedor |
| 5. Decisión de compra | Parcial | La calculadora indica si "compensa" |
| 6. Documentación a reclamar (Teil I/II, COC, factura…) | Parcial | Menciona COC y ficha reducida (60 € por WhatsApp sin COC) |
| 7. Pago y reserva | No | No interviene en el pago |
| 8. Transporte / placas exportación | Parcial | Presupuesto de transporte por WhatsApp/teléfono |
| 9. Llegada a España | No | — |
| 10. ITV de importación | No | — |
| 11. Impuestos (IEDMT modelo 576, IVA) | Parcial | Calculadora menciona ITP e impuesto de matriculación según CO₂; no detalla modelo 576 |
| 12. Matriculación DGT / placas | Parcial (vía servicio humano) | El profesional gestiona Tráfico y matrícula si se contrata el servicio |
| 13. Post-venta / archivo del expediente | Parcial | "Mi garaje" para guardar coches (app no operativa públicamente) |

### 5 hallazgos clave

1. **Modelo de negocio mixto**: contenido gratuito (calculadora, FAQ) + suscripción Premium (9,99 €/mes) para el listado completo + servicio gestionado de trámites ejecutado por un profesional (no automatizado). (**Observado**)
2. **La calculadora es el producto principal gratuito**: admite subir capturas del anuncio, pegar texto copiado o rellenar manualmente (marca, modelo, matriculación, versión, precio, km, CO₂, vendedor, ITP, comunidad, transporte, zona, consumo, noches de hotel, COC) y devuelve un indicativo de si "compensa". (**Observado**)
3. **El área de usuario / app ("Mi garaje", entrar, registrarse) está anunciada pero no disponible públicamente**: en /app se ve "Cargando… / Próximamente" y no hay formulario de login visible. (**Observado**)
4. **No automatizan la búsqueda de mercado ni el análisis económico**: el valor diferencial es humano (gestión de papeleo, impuestos, Tráfico, matrícula), no un motor de oportunidades con datos reales de mercado. (**Inferido** a partir de que no venden coches y los cálculos son orientativos)
5. **Perfil legal ligero**: razón social/CIF no se menciona, contacto valkenimport@gmail.com, cookie necesaria "sesion", Stripe para Premium sin guardar tarjetas, datos de soporte borrados a los 6 meses, algunos proveedores pueden tratar datos fuera de la UE. (**Observado** en /legal)

### Recomendación de enfoque

No clonar la UI ni el modelo de servicio humano de Valken. Inspirarse en dos áreas concretas que complementan nuestro producto:

- **Checklist / expediente de importación** (documentación, trámites, progreso hasta matriculación) — hueco real de nuestra app.
- **Contenido educativo in-app** (FAQ, guía paso a paso, glosario, advertencias) — refuerza la confianza sin copiar copy.

Diferenciarnos con nuestro motor de oportunidades automatizado (AutoScout24), el análisis de rentabilidad ajustado a riesgo (`risk_adjusted_profit`) y el ranking manual-vs-automático, que Valken no tiene.

---

## 2. Mapa de producto Valken

### 2.1 Arquitectura de información (menú y jerarquía)

**Menú de navegación principal (observado en `/` y `/app`):**

1. Inicio / guía (`/`)
2. Calculadora «¿Te compensa traerlo?» (`#compensa`)
3. Oportunidades / coches (`#coches`)
4. Trámites (`#tramites`)
5. Dudas habituales / FAQ (`#dudas`)
6. Mi garaje (app) — área de cliente, estado "Próximamente"
7. Entrar (app#entrar) — login, sin UI visible públicamente
8. Regístrate (app#registro) — registro, sin UI visible públicamente
9. Aviso legal y privacidad (`/legal`)
10. Borrar mi cuenta (enlace en pie, implica existencia de cuentas)

**Jerarquía:** sitio de una sola página (SPA/anclas `#`) para el contenido público + `/app` para el área de cliente + `/legal`. Enlaces externos al BOE (tablas de valor oficial) y a WhatsApp.

### 2.2 Pantallas públicas observadas

| Pantalla | Ruta | Descripción funcional | Estado |
|---|---|---|---|
| Inicio / guía | `/` | Presentación "Cualquiera puede importar un coche de Alemania", opciones de empezar la guía, ver oportunidades o registrarse para guardar coches. | Operativa |
| Calculadora | `#compensa` | Subir capturas del anuncio, pegar texto copiado o rellenar manualmente datos del coche; selector Alemania/España; botón "Ver si compensa". | Operativa |
| Datos del coche | `#compensa` (dentro del formulario) | Valor en tablas del BOE, precio equivalente en España, vendedor (concesionario/particular), ITP, comunidad, forma de transporte, zona, consumo, noches de hotel, certificado COC. | Operativa |
| Valor oficial | — | Buscador de versiones con tablas de 2027 (Orden HAC/1394/2026). | Operativa |
| Presupuesto de transporte | — | Campo para pedir precio del camión por WhatsApp o teléfono. | Operativa |
| Oportunidades | `#coches` | Listado cargado dinámicamente con buscador, ordenar por (variados, mayor ahorro, más nuevos, precio más bajo, menos kilómetros), precio máximo y filtro "Solo los que compensan". | Operativa |
| Trámites | `#tramites` | Formulario para dejar WhatsApp/teléfono y enviar solicitud de ayuda (gestión por un profesional). | Operativa |
| Dudas habituales | `#dudas` | FAQ sobre precio mínimo, IVA, impuesto de matriculación según CO₂, COC, seguridad, concesionario vs particular, km reales, modificaciones, Premium, titularidad de anuncios. | Operativa |
| Mi garaje / app | `/app` | Área de cliente anunciada; en /app se muestra "Cargando… / Próximamente", sin login visible. | No operativa públicamente |
| Aviso legal | `/legal` | Términos, privacidad, contacto valkenimport@gmail.com, modelo Premium, cookie "sesion". | Operativa |

### 2.3 Componentes de interacción

- **Botones primarios:** "Ver si compensa" (calculadora), "Empezar la guía", "Ver oportunidades", "Regístrate", "Entrar". Sugieren acción directa y conversión.
- **Botones secundarios:** contacto por WhatsApp ("Escríbeme por WhatsApp"), pedir precio de transporte por WhatsApp/teléfono.
- **Formularios:** calculadora (anuncio/texto/manual), datos del coche (varios campos), solicitud de trámites (WhatsApp/teléfono).
- **Validaciones visibles:** no se observaron mensajes de error de validación en las páginas públicas.
- **Filtros y ordenación:** buscador, ordenar por varios criterios, precio máximo, filtro "Solo los que compensan".
- **Estados:** "Cargando…", "Próximamente" (área de cliente/guía), listado dinámico (opportunities). No se observó estado de error explícito.
- **Responsive:** no se pudo verificar comportamiento móvil vs desktop en profundidad (se observó versión de escritorio); el menú incluye "app" sugeriendo intención móvil.

---

## 3. Catálogo funcional (elemento → comportamiento → persistencia)

| Elemento | Pantalla | Acción del usuario | Resultado observable | ¿Persiste? | Veracidad |
|---|---|---|---|---|---|
| Subir capturas del anuncio | Calculadora | Sube imagen del anuncio | La calculadora lee los datos del anuncio | No verificable públicamente | Observado (UI) |
| Pegar texto copiado | Calculadora | Pega texto del anuncio (Ctrl+C/V) | Rellena campos automáticamente | No verificable públicamente | Observado (UI) |
| Rellenar manualmente | Calculadora | Marca, modelo, matriculación, versión, precio, km, CO₂ | Cálculo de si compensa | No verificable públicamente | Observado (UI) |
| Selector Alemania/España | Calculadora | Elige país de origen/destino | Ajusta el cálculo | No verificable públicamente | Observado (UI) |
| Botón "Ver si compensa" | Calculadora | Ejecuta el cálculo | Resultado indicativo de rentabilidad | No verificable públicamente | Observado (UI) |
| Datos detallados del coche | Calculadora (paso 2) | Vendedor, ITP, comunidad, transporte, zona, consumo, noches hotel, COC | Presupuesto más preciso | No verificable públicamente | Observado (UI) |
| Sin COC → ficha reducida | Datos del coche | Indica que no tiene COC | Opción de ficha reducida por 60 € vía WhatsApp | No verificable públicamente | Observado (UI) |
| Buscador de versiones | Valor oficial | Busca versión del coche | Tablas del BOE 2027 (Orden HAC/1394/2026) | No | Observado (UI) |
| Presupuesto de transporte | — | Pide precio del camión | Contacto por WhatsApp o teléfono | No (deriva a canal externo) | Observado (UI) |
| Acciones por coche | Oportunidades | Mostrar en lista, guiarse con ese coche, ponerlo en la lista | Interacción con el listado | "Ponerlo en la lista" → Mi garaje (Inferido) | Observado (UI) / Inferido |
| Buscador de oportunidades | Oportunidades | Escribe filtro de texto | Listado filtrado dinámicamente | No (sesión) | Observado (UI) |
| Ordenar por criterio | Oportunidades | Selecciona criterio (ahorro, nuevos, precio, km) | Listado reordenado | No (sesión) | Observado (UI) |
| Filtro precio máximo | Oportunidades | Define tope de precio | Listado filtrado | No (sesión) | Observado (UI) |
| Filtro "Solo los que compensan" | Oportunidades | Activa filtro | Solo coches con ahorro positivo | No (sesión) | Observado (UI) |
| Solicitud de trámites | Trámites | Deja WhatsApp/teléfono y envía solicitud | Un profesional gestiona impuestos/Tráfico/matrícula | Sí (deriva a servicio humano) | Observado (UI) |
| FAQ | Dudas | Lee preguntas sobre IVA, matriculación, COC, Premium… | Respuestas educativas | No | Observado (UI) |
| Mi garaje / entrar / registrarse | App | (anunciado) Acceder al área de cliente | No disponible públicamente ("Próximamente") | No verificable | Observado (UI) |
| Borrar mi cuenta | Pie | Solicita borrado de cuenta | (implícito) | Sí (Inferido) | Observado (enlace) / Inferido (efecto) |
| Contacto WhatsApp | Varias | "Escríbeme por WhatsApp" | Abre WhatsApp con consulta | No (canal externo) | Observado (UI) |

Nota: no se pudo verificar el backend ni qué se persiste realmente tras registrar un coche o contratar Premium, porque el área de cliente no está operativa públicamente. Todo lo marcado "No verificable públicamente" es comportamiento de UI observable sin confirmar persistencia en servidor.

---

## 4. Contenido y conocimiento de dominio

### 4.1 Documentación necesaria (parafraseada, observada en UI)

Documentos alemanes mencionados o implícitos:
- Teil I y Teil II (documentos de registro del vehículo en Alemania).
- Certificado COC (Certificado de Conformidad); sin COC se hace una ficha reducida.
- Factura de compra.
- Anuncio del vehículo (para la calculadora).

Gestión en España (mencionada por el servicio gestionado y la calculadora):
- Impuestos (ITP e impuesto de matriculación según CO₂).
- Tráfico y matrícula (DGT).
- ITV de importación (no nombrada explícitamente, pero implícita en el journey de importación).

### 4.2 Comprobaciones antes de comprar (parafraseadas)

- Precio del anuncio vs valor equivalente en España (tablas BOE).
- IVA alemán y cómo afecta al precio final.
- Impuesto de matriculación en España según emisiones CO₂.
- COC disponible o no (afecta a la homologación).
- Vendedor: concesionario vs particular (diferentes garantías y trámites).
- Kilómetros reales vs declarados.
- Modificaciones del vehículo.
- Titularidad de los anuncios (quién es el vendedor real).
- Precio mínimo mencionado: desde unos 4.000 €.

### 4.3 Advertencias visibles (parafraseadas)

- La calculadora y guía son gratuitas; los cálculos son orientativos, no asesoramiento fiscal.
- Valken Import no vende coches.
- Los comparables, impuestos, reparaciones y transporte son estimaciones, no promesa de rentabilidad (esto es propio del contexto de importación; en la UI de Valken se lee que los cálculos son orientativos).
- Las fotos no sustituyen una inspección mecánica ni verificación del VIN (contexto general de importación).

### 4.4 Preguntas para vendedores (parafraseadas)

La UI menciona preparar un primer mensaje al vendedor (contexto de nuestra app, no necesariamente de Valken). En Valken no se observaron plantillas de preguntas al vendedor; el contacto por WhatsApp es con Valken, no con el vendedor del coche.

### 4.5 Glosario de términos enseñados por la UI

- ITP (Impuesto sobre Transmisiones Patrimoniales).
- Impuesto de matriculación según CO₂.
- COC (Certificado de Conformidad).
- Teil I / Teil II (documentos de registro alemanes).
- Ficha reducida (homologación sin COC).
- IVA alemán.
- Premium (suscripción 9,99 €/mes).

### 4.6 Calculadoras y reglas de coste/impuesto (observables)

- Calculadora "¿Te compensa?": inputs (anuncio, marca, modelo, matriculación, versión, precio, km, CO₂, país) + datos detallados (vendedor, ITP, comunidad, transporte, zona, consumo, noches de hotel, COC) → output indicativo de si compensa importar.
- Valor oficial: buscador de versiones con tablas del BOE 2027 (Orden HAC/1394/2026).
- No se expone fórmula detallada de IEDMT modelo 576 ni desglose completo de impuestos.

**Separación contenido educativo vs operativo:**
- Educativo: FAQ, guía paso a paso (Próximamente), glosario implícito, advertencias de que los cálculos son orientativos.
- Operativo: calculadora, listado de oportunidades, solicitud de trámites (servicio humano), presupuesto de transporte, Mi garaje.

---

## 5. Experiencia de usuario y problemas que resuelve

### 5.1 Job-to-be-done principal

"Quiero comprar un coche en Alemania y traerlo a España, y necesito saber si compensa, qué papeles necesito y quién puede hacer los trámites por mí." (**Inferido** a partir de la propuesta de valor visible)

### 5.2 Miedos que reduce

- Estafa / titularidad dudosa del anuncio (FAQ sobre titularidad).
- Papelwork y trámites desconocidos (servicio gestionado de impuestos, Tráfico, matrícula).
- Costes ocultos (calculadora de si compensa, impuesto de matriculación según CO₂).
- Seguridad de la compra (FAQ sobre concesionario vs particular, km reales). (**Inferido** a partir de las preguntas del FAQ)

### 5.3 Dónde aporta más valor

- **Ejecución de trámites (servicio humano):** un profesional gestiona impuestos, Tráfico y matrícula.
- **Descubrimiento inicial:** listado de oportunidades y calculadora gratuita para decidir si empezar.
- **Educación:** FAQ y guía para usuarios no expertos.

### 5.4 Fricciones observadas

- Área de cliente / app ("Mi garaje") no operativa ("Próximamente").
- No hay búsqueda automatizada de mercado con datos reales; depende de un listado (completo solo de pago).
- No hay análisis de rentabilidad ajustado a riesgo ni escenarios.
- No hay guion de negociación con el vendedor ni contacto directo con este.
- No cubre ITV de importación, modelo 576, ni archivo post-venta del expediente.
- Cálculos orientativos, no asesoramiento fiscal (el usuario debe validar con un gestor).

### 5.5 Qué haríamos mejor (sin copiar)

- Búsqueda automatizada de stock real (AutoScout24) con filtros y ordenación por beneficio neto ajustado a riesgo — nuestra ventaja diferencial vs un listado estático de pago.
- Motor económico compartido con `risk_adjusted_profit` y escenarios, más profundo que una calculadora indicativa.
- Ranking global y comparación manual vs automático compatible con presupuesto/filtros.
- Candidatos manuales con capturas y extracción IA.
- Checklist y expediente de importación propio (documentación, trámites, progreso hasta matriculación) — cerrado y automatizado, no dependiente de un servicio humano.
- Educación in-app (FAQ, glosario, advertencias) integrada en el flujo, no como página aparte.
- Mobile-first operativo (Capacitor) con verificación en dispositivo real.

---

## 6. Arquitectura observable (solo lo legítimo)

| Aspecto | Observación | Veracidad |
|---|---|---|
| Tipo de aplicación | SPA de una sola página con anclas (`#compensa`, `#coches`, etc.) para contenido público; `/app` para área de cliente; `/legal` aparte. | Inferido (estructura de URL y comportamiento) |
| Framework aparente | No se identifica framework concreto en el HTML público consultado. | No accesible |
| Auth | Enlaces "Entrar" y "Regístrate" (app#entrar, app#registro) implican cuentas; cookie "sesion" mencionada en /legal; pero no hay UI de login visible públicamente y /app está "Próximamente". | Observado (enlaces) / No accesible (UI de auth) |
| Almacenamiento aparente | Cookie necesaria "sesion"; no se pudieron inspeccionar claves de localStorage/sessionStorage sin entrar al área de cliente. | Observado (cookie) / No accesible (claves) |
| Comunicaciones | Enlaces externos al BOE (tablas de valor oficial) y a WhatsApp. No se observaron endpoints API públicos. | Observado (enlaces) / No accesible (API) |
| Offline / PWA / notificaciones | No se observó. | No accesible |
| Integraciones de terceros visibles | Stripe (Premium, guarda número de cliente de Stripe, no tarjetas), Telegram y WhatsApp (comunicación), hosting y correo (no especificados). | Observado (/legal) |

Todo lo no visto o no verificable se marca **No accesible**.

---

## 7. Matriz comparativa con ai-business-platform

| Capacidad / etapa del journey | Valken Import | Nuestra app (main, e5e30bd) | Gap | Valor de cerrar el gap | Esfuerzo | ¿Fase 3.0? |
|---|---|---|---|---|---|---|
| Búsqueda de stock DE (AutoScout24) | Listado de oportunidades estático; completo solo Premium | Búsqueda automatizada AS24-first, canary, filtros vehículo/proveedor, candidatos ordenados por beneficio neto | Nosotros superiores | — | — | No |
| Evaluación económica / precio final en ES | Calculadora indicativa "¿Te compensa?", tablas BOE 2027 | Motor económico compartido, `risk_adjusted_profit`, escenarios, costes de importación | Nosotros superiores | — | — | No |
| Checklist pre-compra y preguntas a vendedor | FAQ genérico; sin guion al vendedor | Ficha con checklist, fotos, guion presencial; primer mensaje ES/DE al vendedor | Nosotros superiores (guion al vendedor) | — | — | No |
| Gestión documental del expediente | COC, ficha reducida (60 €), servicio humano | Candidatos manuales, capturas, extracción IA (si keys), análisis | Nosotros: tenemos candidatos manuales; falta expediente de importación completo | Medio-Alto | M | Sí (parcial) |
| Progreso hasta matriculación | Servicio gestionado (humano): impuestos, Tráfico, matrícula | No cubre matriculación | Alto (hueco real) | Alto | M/L | Sí |
| Candidatos manuales / evidencias | No | Sí (manual candidate backend contract, shared pipeline) | Nosotros superiores | — | — | No |
| Ranking y priorización de oportunidades | Listado con filtros y ordenación básica | Ranking global, comparacion manual vs automático, presupuesto/filtros compatibles | Nosotros superiores | — | — | No |
| Educación al usuario (guías in-app) | FAQ, guía "Próximamente", glosario implícito | Límites documentados, estimaciones como tales, no promesa de rentabilidad | Parcial; nuestro contenido es más técnico | Medio | S | Sí (parcial) |
| Mobile / responsive operativo | Menú anuncia "app"; /app no operativo públicamente | Capacitor 6, shell móvil, bottom tabs; verificación en dispositivo pendiente | Parcial; nosotros tenemos base técnica, falta verificación | Medio | M | No (pendiente verificación) |
| Servicio gestionado de trámites (humano) | Sí (premium servicio) | No | Bajo (no es nuestro diferencial) | Bajo | — | No |
| Suscripción Premium para listado | 9,99 €/mes | No (uso personal, sin login) | No aplicable (modelo distinto) | — | — | No |

**Regla de decisión aplicada:** Sí (Fase 3.0) si alto valor + encaja con nuestro diferencial (datos, IA, rentabilidad, ranking) + esfuerzo razonable. Más adelante si valor medio o depende de humano. No si es puro contenido genérico o clon sin ventaja.

---

## 8. Propuesta estratégica (sin código)

### 8.1 Posicionamiento recomendado frente a Valken

Mientras Valken Import es un servicio de intermediación humana para la gestión de trámites de importación (con un listado de coches de pago y una calculadora gratuita orientativa), nuestra app debería posicionarse como una **plataforma de decisión automatizada**: búsqueda real de stock en Alemania, análisis de rentabilidad ajustado a riesgo, ranking de oportunidades y seguimiento del expediente de importación, todo en modo personal y sin login. No compitemos en el servicio gestoría ni clonamos su UI; complementamos con datos, automatización y motor económico que Valken no ofrece.

### 8.2 Top 10 funcionalidades a considerar (ordenadas por impacto/esfuerzo)

1. Checklist de documentación de importación (Teil I/II, COC, factura, ITV, modelo 576, DGT) — P0, Alto, S.
2. Progreso del expediente hasta matriculación (estados borrador/en curso/completado) — P0, Alto, M.
3. Cálculo de impuestos España (ITP, matriculación por CO₂, IEDMT modelo 576) integrado en el motor económico — P1, Alto, M.
4. Contenido educativo in-app (FAQ, glosario, advertencias) integrado en el flujo — P1, Medio, S.
5. Guion/plantilla de mensaje al vendedor ES/DE — P1, Medio, S (ya existe parcialmente).
6. Extracción IA de datos del anuncio desde capturas — P2, Medio, M (depende de keys).
7. Guardado de candidatos/manuales con progreso asociado ("Mi garaje" propio) — P2, Medio, M.
8. Alertas/recordatorios de fechas límite del expediente — P2, Medio-Bajo, M.
9. Comparador manual vs automático de candidatos con presupuesto — P2, Medio, M (ya existe parcialmente).
10. Integración de transporte y placas de exportación (presupuesto) — P3, Bajo, L.

### 8.3 Quick wins (≤ 2 semanas de trabajo conceptual)

- Checklist de documentación de importación como lista de tareas en la ficha del candidato.
- Contenido educativo breve (FAQ + glosario) accesible desde la ficha y el ranking.
- Plantilla de mensaje al vendedor ES/DE asociada a cada candidato.
- Indicador visual de "estado del expediente" (borrador → en curso → completado) ligero.

### 8.4 Apuestas de producto (mayores, requieren diseño)

- Expediente de importación cerrado: desde la decisión de compra hasta la matriculación DGT, con estados, documentos y recordatorios.
- Cálculo fiscal integrado (ITP, matriculación, IEDMT 576, IVA) dentro del motor económico, no solo indicativo.
- Seguimiento del progreso hasta matriculación con hitos verificables.

### 8.5 Lo que no debemos copiar y por qué

- **UI y copy de Valken:** derechos de autor y evitar clon; nuestro producto tiene otro tono y modelo.
- **Modelo de servicio humano (gestoría de trámites):** no es escalable ni es nuestro diferencial; nuestro valor es la automatización de datos.
- **Suscripción Premium por acceso al listado:** nuestro modelo es uso personal sin login; no encaja.
- **Cálculos presentados como asesoramiento fiscal:** debemos mantener la advertencia de que son estimaciones.

### 8.6 Riesgos

- **Legal de contenidos:** no copiar textos largos, copy ni activos de Valken; parafrasear y citar solo lo observable.
- **Dependencia de scrapers:** los proveedores de anuncios (AutoScout24, mobile.de) pueden bloquear o limitar; no depender de una sola fuente.
- **Complejidad de trámites reales vs software:** el software no sustituye un gestor ni la ITV; mantener advertencias y no prometer resultados.
- **Datos de terceros:** tablas BOE y valores oficiales pueden cambiar; validar fuente y fecha.

### 8.7 Borrador de alcance Fase 3.0 (epics, no tickets técnicos)

**Epic 1 — Expediente de importación:** checklist de documentos (DE y ES), estados del expediente, progreso visual hasta matriculación, guardado por candidato.
**Epic 2 — Cálculo fiscal integrado:** ITP, impuesto de matriculación por CO₂, IEDMT modelo 576, IVA, dentro del motor económico, con advertencia de estimación.
**Epic 3 — Educación in-app:** FAQ, glosario, advertencias, guion al vendedor ES/DE, accesibles desde ficha y ranking.
**Epic 4 — Seguimiento y recordatorios:** hitos del expediente, fechas límite, estado borrador/en curso/completado.

Fuera de alcance Fase 3.0: servicio gestoría humano, suscripción de pago, clon de UI de Valken, promesa de rentabilidad.

---

## 9. Apéndice

### URLs visitadas

- https://valkenimport.eu/ (inicio público)
- https://valkenimport.eu/app (área de cliente, estado "Próximamente")
- https://valkenimport.eu/app#entrar (intento de área de login; sin UI visible)
- https://valkenimport.eu/legal (aviso legal y privacidad)

### Limitaciones del entorno

- Investigación hecha desde España/Europa el 30 de diciembre de 2026; posible variación de contenido por geo.
- No se creó cuenta ni se pasó ningún muro de login/paywall; el área de cliente no está operativa públicamente.
- No se inspeccionó backend, API privada, localStorage/sessionStorage ni código fuente del sitio.
- Todo lo no verificable públicamente se marca **No accesible** o **Inferido**.

### Ítem de veracidad

Toda afirmación fuerte lleva etiqueta **Observado** (visto en la UI pública), **Inferido** (deducido a partir de lo observado) o **No accesible** (no se pudo confirmar). No se presentan conjeturas como hechos observados. No se ha copiado texto largo ni activos propietarios de Valken.

---

*Fin del informe. Fase 3.0 pendiente de revisión por el producto antes de decidir implementación.*
