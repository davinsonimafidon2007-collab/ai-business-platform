# Auditoría técnica integral — 2026-09-03

## 1. Resumen ejecutivo

Estado: **no apto para declarar funcional ni listo para producción**. El árbol de trabajo actual contiene cambios locales sin validar que rompen la recogida de la suite Python y añaden `NameError` en rutas CRUD. El flujo de importación llega a ejecutar una búsqueda, análisis y persistencia, pero depende de scraping HTTP no verificado y de estimaciones de mercado con señales sintéticas. El ciclo de negocio no llega a compra, transporte, matriculación ni venta.

Se registraron **31 hallazgos**: P0 6, P1 11, P2 10, P3 3 y P4 1. Hay **11 funcionalidades necesarias ausentes** y 12 parciales/no integradas. Este informe audita el árbol principal `app/`, `frontend/`, `alembic/`, infraestructura, pruebas y CI; el directorio no trackeado `ai-business-platform/` se excluyó por ser una segunda copia ajena al producto auditado.

## 2. Estado global del proyecto

Rama: `main`, alineada con `origin/main` en `6246cf86`. Hay 17 ficheros versionados modificados y tres elementos no trackeados relevantes: una migración, `app/services/vehicle_resolver.py` y `ai-business-platform/`. También existen artefactos generados/diagnóstico en la raíz. No hubo commits, push ni cambios de código durante esta auditoría; este informe es el único archivo creado.

Las modificaciones locales son especialmente significativas: introducen persistencia desde búsqueda, cambian el modo ES a `live`, eliminan `get_vehicle_repository` y añaden referencias a una variable `source` no declarada. Por tanto, los resultados describen el **estado real actual**, no exclusivamente `HEAD`.

## 3. Arquitectura real

`Next.js/React` usa Axios para el cliente común, pero varias pantallas usan `fetch` y URLs propias. FastAPI monta rutas bajo `/api/v1`; servicios y repositorios SQLAlchemy async persisten PostgreSQL. Redis es caché/lock/rate-limit opcional y el scheduler procesa órdenes. El flujo efectivo es:

`Search UI/API → SearchEngineService → providers HTTP → scorer → ComparableMarketEstimator → ProfitAnalyzer → OpportunityFinder/NegotiationEngine → SearchPersistenceService → Vehicle/Evaluation/Opportunity`.

La orden en background repite wiring de servicios y providers en `ProcessSearchOrdersJob`, distinto al de DI. Inspección persiste sesiones/observaciones/fotos, pero sus resultados no retroalimentan automáticamente la oportunidad, el cálculo de beneficio ni el deal. Deals terminan en `WON`; no existe el flujo posterior de importación/venta.

## 4. Problemas críticos P0

### AUD-001 — P0 — BACKEND/INTEGRATION
Archivo: `app/api/v1/vehicles.py:133,144,155`.

Problema: `get`, `patch` y `delete` pasan `source=source`, pero el parámetro/variable no existe. Ruff confirma tres F821.

Impacto/evidencia: cada endpoint falla con `NameError` antes de atender un vehículo. Solución: definir el contrato de resolución (query parameter opcional o ID interno exclusivamente), actualizar schemas/clientes y cubrirlo. TASK 2.

### AUD-002 — P0 — BACKEND/DEVOPS
Archivo: `app/api/v1/routes/health.py:153,160`.

Problema: `/health/ready` llama `socket.create_connection` sin importar `socket`.

Impacto/evidencia: readiness siempre cae en sus `except`, reporta degradado y puede bloquear despliegues. Ruff F821. Solución: corregir el probe y probar DB/Redis reales. TASK 1.

### AUD-003 — P0 — TEST/INTEGRATION
Archivo: `tests/integration/test_inspection_api.py:11`; `app/api/v1/routes/inspection.py:40`.

Problema: el test importa `get_vehicle_repository`, eliminado/reemplazado en el árbol local por `get_vehicle_service`.

Impacto/evidencia: `python -m pytest -q` aborta en collection; no se ejecuta la suite. Solución: alinear test, DI y contrato de inspección en la misma entrega. TASK 1.

### AUD-004 — P0 — FRONTEND/BACKEND
Archivo: `frontend/src/app/hooks/useAgents.ts:16`, `useApprovals.ts:18`, `useWorkflows.ts:15`; `app/api/v1/router.py`.

Problema: la UI solicita `/agents`, `/approvals` y `/workflows`; ninguno está registrado en FastAPI.

Impacto/evidencia: tres pantallas funcionales devuelven 404. Solución: implementar APIs persistentes o retirar/ocultar las pantallas hasta existir. TASK 8.

### AUD-005 — P0 — CONFIG/INTEGRATION
Archivo: `docker-compose.yml` (servicios `api` y `frontend`); `.env.example:24`; `frontend/.env.example`.

Problema: Compose fuerza backend en modo personal sin auth y frontend con `NEXT_PUBLIC_AUTH_DISABLED=false`.

Impacto/evidencia: una instalación Docker entra en rutas de login/guard incompatibles con la regla de producto local sin login. Solución: una sola fuente de verdad y smoke test Compose personal. TASK 1.

### AUD-006 — P0 — BUILD/REPRODUCIBILITY
Archivo: `uv.lock`.

Problema: `uv run pytest -q` no puede parsear el lock: `beautifulsoup4` tiene más de un paquete coincidente y no tiene `source`.

Impacto/evidencia: un checkout limpio no puede sincronizar/verificar de forma determinista. Solución: regenerar/revisar lock desde dependencias declaradas y verificar CI limpio. TASK 1.

## 5. Problemas P1

| ID | Categoría | Archivo | Problema, evidencia e impacto | TASK |
|---|---|---|---|---|
| AUD-007 | DEAL/MISSING_FEATURE | `app/models/deal.py:20-32` | Enum y máquina terminan en `WON/LOST/DROPPED`; faltan `BOUGHT`, `IN_TRANSIT`, `REGISTERED`, `SOLD`, costes/fechas y beneficio real. | 7 |
| AUD-008 | ECONOMICS | `app/services/comparable_market_estimator.py:~560` | Si no hay comparables usa precio objetivo como mercado y fija oferta/demanda/tendencia a 50/50/estable; puede alimentar decisiones con precisión aparente. | 5 |
| AUD-009 | PROVIDER/REALITY | `app/providers/*`, `app/core/config.py:296-322` | mobile.de/AS24/coches.net son scraping HTTP o fixtures; no se ejecutó smoke live, anti-bot puede devolver cero/403 y `live` desactiva fixtures ES. No hay evidencia de fuente real operativa. | 3 |
| AUD-010 | INTEGRATION | `app/services/inspection_service.py`, `search_persistence.py` | La inspección no recalcula evaluación, oportunidad, negociación ni deal; defectos no afectan automáticamente al máximo de compra. | 6 |
| AUD-011 | SECURITY | `frontend/src/app/services/storage.ts:6` | Cifrado AES de datos de navegador usa clave pública hardcodeada de fallback; no protege secretos/tokens frente a XSS. | 8 |
| AUD-012 | FRONTEND/API | `frontend/src/app/services/offline-queue.ts`; tests `offline-queue.test.ts` | Cola referencia `/vehicles/{id}/favorite`; la ruta no existe. Acciones offline se pierden/fallan al reintentar. | 8 |
| AUD-013 | DATABASE/CONCURRENCY | `app/services/search_persistence.py:48-89` | Upsert por select+insert sin constraint de oportunidad por vehículo ni manejo de `IntegrityError`; ejecuciones concurrentes pueden duplicar o fallar parcialmente. | 2 |
| AUD-014 | ARCHITECTURE | `app/jobs/process_search_orders.py:203-263` | El job construye un pipeline propio, no el DI/registry; puede divergir de búsqueda interactiva y omitir providers/configuración. | 4 |
| AUD-015 | TEST | `frontend/package.json`, Vitest | Dos ejecuciones Vitest comenzaron pero no devolvieron resultado en el tiempo de auditoría y quedaron procesos Node; no hay resultado pasante. | 9 |
| AUD-016 | CI/CD | `.github/workflows/ci.yml` | CI frontend no ejecuta lint (comentado), build, e2e ni contrato backend/frontend; CI backend depende del lock roto. | 9 |
| AUD-017 | SECURITY/CONFIG | `docker-compose.yml` | Se detectó una credencial en configuración efectiva de desarrollo. **SECRET DETECTADO — docker-compose.yml/líneas environment**. No se reproduce su valor. | 10 |

## 6. Problemas P2

| ID | Categoría | Archivo | Problema, impacto y recomendación | TASK |
|---|---|---|---|---|
| AUD-018 | QUALITY | `app/api/v1/routes/search.py` | Imports no ordenados tras cambio local; evidencia Ruff. Arreglar al estabilizar contrato. | 1 |
| AUD-019 | QUALITY | `app/providers/registry.py:6,21,35` | imports TYPE_CHECKING no usados y redefinición de `settings`; 8 diagnósticos Ruff. Simplificar registry. | 3 |
| AUD-020 | QUALITY | `app/api/v1/opportunities.py` | import de `OpportunityPhaseRead` sin uso y orden incorrecto; la referencia `opportunity_phase_service` ni existe como fichero. | 2 |
| AUD-021 | API/UX | `frontend/next.config.ts:20-34` | `output: export` hace que `headers()` no se aplique; Next lo avisa en lint/build. No asumir cabeceras de seguridad en static export. | 8 |
| AUD-022 | API/ARCHITECTURE | `app/api/v1/auth.py`, `users.py`, middleware | Rutas login/registro/OAuth/refresh permanecen expuestas pese a directiva personal no-auth; son código contradictorio/no necesario en el camino de producto. | 1 |
| AUD-023 | DATA | `app/models/opportunity.py` | Oportunidad no posee usuario y no hay unique `vehicle_id`; ownership se deriva vía join y el upsert puede dejar históricos/duplicados. | 2 |
| AUD-024 | ECONOMICS | `app/services/profit_analyzer.py`; `config/import_costs.py` | Motor es determinista por perfiles y datos de entrada; no acredita IVA intra-UE (margen/régimen), documentación fiscal, tasas reales, divisa ni datos de transporte/ITV. Marcar resultados como simulación y versionar reglas. | 5 |
| AUD-025 | RESILIENCE | `search_persistence.py:72-83` | Captura fallos por vehículo, registra warning y continúa; respuesta no expone los omitidos al usuario. Añadir estado/error parcial. | 4 |
| AUD-026 | OBSERVABILITY | `app/api/v1/admin_status.py`, jobs | Hay Prometheus/Grafana y logging, pero no trazabilidad correlacionada de proveedor→resultado→oportunidad ni alerta de calidad/cero resultados. | 10 |
| AUD-027 | DATABASE | `alembic/versions/q3r4s5t6u7v8_cached_market_indexes.py` no trackeado | Hay una migración nueva fuera de Git mientras modelos/código local cambian; una entrega podría no reproducir el esquema. La historia tiene una cabeza, no se validó upgrade limpio. | 2 |

## 7. Problemas P3/P4

| ID | Prioridad | Categoría | Archivo | Hallazgo | TASK |
|---|---|---|---|---|---|
| AUD-028 | P3 | UX | `frontend/src/app/(app)/approvals/page.tsx:19` | advertencia React de dependencias `useMemo`; riesgo de renders/reconsultas evitables. | 8 |
| AUD-029 | P3 | PERFORMANCE | `VehicleCard.tsx:23`, `VehicleDrawer.tsx:72` | usa `img` sin optimización; advertencia lint. | 8 |
| AUD-030 | P3 | QUALITY | `frontend/src/app/features/auth/login-page.tsx:85` | eslint-disable sin uso y `window.location.href` en cliente API; warnings lint. | 8 |
| AUD-031 | P4 | DOCS | README/TODO/audit previas | documentación anuncia bloques como completados, pero no distingue consistentemente fixture, live smoke y flujo de negocio ausente. | 11 |

## 8. Funcionalidades faltantes

1. Lifecycle operativo posterior a ganar: compra, pago, transporte, aduana/documentación, matriculación, venta y cierre financiero.
2. Registro de coste real, ingresos reales, impuestos por operación y conciliación contra estimado.
3. APIs y persistencia de agentes, aprobaciones y workflows expuestos por UI.
4. Vinculación decisión/inspección/reparaciones a negociación, oportunidad y deal.
5. Idempotencia de extremo a extremo con claves de petición/eventos y constraints de negocio.
6. Verificación live automatizada y monitorizada de providers permitidos.
7. Gestión de evidencia documental (anuncio, inspección, factura, contrato, matrícula) y auditoría de cambios.
8. Estados/recuperación visibles para búsqueda parcial, provider caído y reintentos.
9. E2E real web/API/DB/Redis y contrato generado/validado.
10. Política de retención, backups restaurables y recuperación probada.
11. Reporting de cartera, cashflow, margen previsto vs realizado e impuestos.

## 9. Funcionalidades parcialmente implementadas

Search/orders, registry/providers, normalización DTO, scoring, mercado, beneficio, oportunidades, negociación, inspección, deals, Redis/jobs, dashboard y móvil existen como código. Ninguna está demostrada de forma E2E con proveedores reales y datos fiscales reales. Las fixtures solo prueban parsing/pipeline offline; no prueban operación externa.

## 10. Bugs encontrados

Los bugs reproducibles de mayor impacto son AUD-001, 002 y 003. Además, `OpportunityPhaseService` se importa desde oportunidades aunque el módulo no aparece en el inventario, y las URLs de AUD-004/AUD-012 son contratos rotos verificables por inspección del router.

## 11. Problemas de integración

Incluyen AUD-004, 005, 010, 012, 014 y 025. Hay dos clientes frontend (Axios común y fetch directo), fuentes de configuración distintas y wiring de job duplicado. La persistencia de búsqueda interactiva es cambio local sin test completo, por lo que dashboard/recarga no están certificados.

## 12. Problemas de base de datos

Alembic reporta una sola cabeza: `q3r4s5t6u7v8`. El modelo usa UUID/FKs en la mayoría de entidades y hay índice reciente de cache. Riesgos: migración sin trackear (AUD-027), ausencia de constraint para una oportunidad por vehículo (AUD-013/023), commits dentro de cada repositorio que impiden una transacción de caso de uso y upgrade limpio no probado.

## 13. Problemas de seguridad

El modo personal sin login es requisito y no se recomienda reactivar auth. El problema es incoherencia de configuración (AUD-005), código auth residual (AUD-022), secreto detectado (AUD-017), almacenamiento web con clave pública (AUD-011) y cabeceras inefectivas en export estático (AUD-021). No se imprime ningún secreto.

## 14. Problemas frontend

Páginas de agents/approvals/workflows no tienen API; offline favorites tampoco. Lint: exit 0 con cinco advertencias. Build inició y compiló; llegó a comprobación de tipos pero no devolvió código final durante la ventana. Vitest inició en dos ocasiones, sin conclusión final. El package raíz no tiene scripts test/lint/build: los comandos deben ejecutarse dentro de `frontend/`.

## 15. Problemas backend

Ruff sobre `app tests` devuelve 20 errores (15 autocorregibles de estilo, cinco F821 reales o contratos). `pytest` mediante `.venv` aborta en collection por AUD-003. `uv run` queda bloqueado antes por AUD-006. El readiness y CRUD tienen defectos de ejecución. No se ejecutó servicio contra PostgreSQL/Redis real.

## 16. Problemas providers/scraping

`mobile_de`, `autoscout24`, `autoscout24_es` y `coches_net` tienen implementaciones/parsings; los fixtures ES son explícitamente offline. Con `ES_DATA_MODE=live` se excluyen fixtures y no hay prueba realizada de resultados reales. Anti-bot, cambios HTML, límite de tasa y HTTP 403/zero-result siguen siendo riesgos operativos; no se intentó eludirlos.

## 17. Problemas económicos/fiscalidad

ProfitAnalyzer desglosa costes e IEDMT configurables y tiene tests unitarios, pero no es un cálculo fiscal validado por datos legales actuales ni por tipo de vendedor/régimen IVA/operación real. Mercado sustituye falta de comparables por precio objetivo y valores neutros (AUD-008); negotiation hereda esa señal. Debe impedir recomendaciones fuertes con baja confianza y almacenar supuestos/versiones.

## 18. Problemas de testing

| Comando | Resultado | Clasificación |
|---|---|---|
| `uv run pytest -q` | no inicia | F — lock inválido/ambiguo |
| `.venv\\Scripts\\python -m pytest -q` | collection error import inspección | A — bug de integración local |
| `.venv\\Scripts\\ruff check app tests` | 20 errores | A/QUALITY — cinco F821 y estilo |
| `npm run lint` en frontend | exit 0, 5 warnings | P3/QUALITY |
| `npm test` / `npm run test:run` frontend | iniciado, sin final en ventana | D — ejecución no concluyente |
| `npm run build` frontend | compiló, sin exit final en ventana | D — ejecución no concluyente |
| `docker compose config` | exit 0 | configuración sintáctica válida, no prueba runtime |

## 19. Problemas Docker/CI/CD

Compose configura API, frontend, PostgreSQL y Redis con healthchecks; `docker compose config` fue válido. No se levantó stack para evitar mutar/afectar el entorno. Dockerfile instala grupo dev en runtime, ampliando superficie/tamaño. CI no cubre build/lint frontend ni E2E, y el deploy no valida migración/rollback de forma explícita antes de publicar.

## 20. Código muerto/duplicado

`ai-business-platform/` es copia no trackeada y causa 115 errores si se hace lint recursivo. Dentro del árbol principal: auth multiusuario es residual para modo personal; hay providers fixture y live paralelos; el job duplica DI; existen servicios/UI de agents/approvals/workflows sin API. `pass` en constructores de `NegotiationEngine` y `OpportunityFinder` es inocuo pero evidencia scaffolding. No se borró nada.

## 21. Matriz funcional

| Funcionalidad | Código | Integrada | Test | Real | Estado |
|---|---:|---:|---:|---:|---|
| Personal mode | Sí | Contradictoria Docker/UI | parcial | local | 🔴 |
| Search/orders | Sí | parcial | bloqueado | no probado | 🟡 |
| mobile.de / AS24 / coches.net | Sí | parcial | fixtures/unit | no probado live | 🟡 |
| Normalización/scoring | Sí | sí en pipeline | unit | fixture | 🟡 |
| Market | Sí | sí | unit | no probado | 🟡 |
| Profit/fiscalidad | Sí | sí | unit | supuestos | 🟡 |
| Opportunity | Sí | parcial | parcial | no | 🟡 |
| Negotiation | Sí | pipeline | unit | no | ⚠️ |
| Inspection | Sí | aislada | bloqueado | no | ⚠️ |
| Deals | Sí | hasta WON | parcial | no | 🟡 |
| Jobs/Redis | Sí | duplicado | parcial | no | 🟡 |
| Docker | Sí | config válida | no runtime | no | 🟡 |
| Frontend | Sí | contratos rotos | lint | no E2E | 🔴 |
| CI/CD | Sí | parcial | no completo | no | 🟡 |

## 22. Grandes TASKS propuestos

1. **Core runtime y reproducibilidad** — lock, health, CRUD, DI inspección, auth personal coherente; tests de arranque.
2. **Integridad de datos y migraciones** — constraints, ownership explícito, transacciones de caso de uso, migraciones trackeadas y clean upgrade.
3. **Arquitectura de providers reales** — registry único, contratos, modos fixture/live, canarios legales y telemetría.
4. **Pipeline de búsqueda resiliente** — DI único, persistencia idempotente, errores parciales, órdenes/reintentos/locks.
5. **Mercado y motor económico auditable** — confianza mínima, supuestos/versionado, IVA/IEDMT/costes reales, profit previsto-real.
6. **Inspección a decisión** — defectos/reparaciones/evidencia que recalculen oportunidad, negociación y precio máximo.
7. **Lifecycle de negocio completo** — deal desde interés hasta venta, estados, documentos, costes/revenue reales y auditoría.
8. **Frontend y contratos API** — eliminar 404, cliente único, estados de error/offline y autenticidad modo personal.
9. **Calidad, test E2E y CI** — reparar colección, pruebas DB/Redis/API/UI, build/lint gates y contract testing.
10. **Operación segura y observabilidad** — secretos, headers compatibles, logging/correlación, backups/restore y alertas.
11. **Documentación y criterios operativos** — diferenciar fixture/live, runbooks, límites y declaración honesta de alcance.

## 23. Dependencias entre TASKS

`1 → 2 → (3,4) → 5 → 6 → 7 → 8 → 9 → 10 → 11`.

TASK 3 alimenta datos de TASK 4/5; TASK 2 establece constraints antes de persistencia; TASK 5 debe preceder a decisiones de TASK 6/7. TASK 8 puede avanzar en paralelo con 3–7 cuando se congelan contratos, pero su aceptación depende de TASK 9.

## 24. Orden recomendado de ejecución

1, 2, 3 y 4, 5, 6, 7, 8, 9, 10, 11. No implementar UI adicional ni afirmar disponibilidad de proveedores antes de resolver 1–5.

## 25. Criterio para considerar el proyecto realmente completo

Una instalación limpia debe sincronizar dependencias, migrar a head y pasar lint/tests. Debe existir un E2E reproducible con PostgreSQL/Redis y al menos proveedores autorizados verificados live o una UX explícita de indisponibilidad. Una oportunidad debe poder recorrer inspección, negociación, compra, transporte, matriculación y venta con estado/auditoría/coste e ingreso reales. Los cálculos deben conservar fuentes, fecha, moneda, régimen fiscal y confianza; UI y API deben compartir contrato probado. La observabilidad, backup/restore y runbooks deben estar probados, y no debe quedar pantalla o botón que apunte a una ruta inexistente.
