"use client";
import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  CompatibilityFilters,
  CompatibleComparison,
  ExtractedField,
  GlobalCandidate,
  ManualCandidateDetail,
  ManualCandidateImageRef,
  globalRankingService,
} from "@/app/services/global-ranking";

const euro = (n?: number | null) =>
  n == null ? "Sin dato" : new Intl.NumberFormat("es-ES", { style: "currency", currency: "EUR", maximumFractionDigits: 0 }).format(n);

const pct = (n?: number | null, decimals = 1) => (n == null ? "Sin dato" : `${n.toFixed(decimals)}%`);

const FIELD_LABELS: Record<string, string> = {
  brand: "Marca",
  model: "Modelo",
  version: "Versión",
  year: "Año",
  mileage: "Kilometraje",
  price: "Precio",
  fuel: "Combustible",
  power: "Potencia",
  transmission: "Transmisión",
  engine_capacity: "Cilindrada",
  location: "Ubicación",
  seller_type: "Vendedor",
  equipment: "Equipamiento",
  declared_defects: "Defectos declarados",
  maintenance: "Mantenimiento",
};

const SCENARIO_LABELS: Record<string, string> = {
  pessimistic: "Pesimista",
  base: "Base",
  optimistic: "Optimista",
};

const STATUS_BADGE: Record<string, string> = {
  verified: "bg-emerald-950 text-emerald-300 border-emerald-700",
  extracted: "bg-sky-950 text-sky-300 border-sky-700",
  estimated: "bg-amber-950 text-amber-300 border-amber-700",
  unavailable: "bg-[#1e1e2d] text-secondary-400 border-[#2a2a3d]",
};

function formatFieldValue(value: unknown): string {
  if (value == null || value === "") return "Sin dato";
  if (Array.isArray(value)) return value.length ? value.join(", ") : "Sin dato";
  return String(value);
}

function isIncompleteManual(detail: ManualCandidateDetail): boolean {
  if (detail.extraction_status === "INCOMPLETE") return true;
  const brand = detail.extracted?.brand?.value;
  const model = detail.extracted?.model?.value;
  const price = detail.extracted?.price?.value;
  return brand == null || brand === "" || model == null || model === "" || price == null || price === "";
}

function ComparisonBadge({ comparison }: { comparison?: CompatibleComparison }) {
  if (!comparison) return <span className="text-xs text-secondary-500">—</span>;
  if (!comparison.compatible_found) {
    return (
      <span className="inline-block rounded-md border border-amber-800/70 bg-amber-950/60 px-2 py-0.5 text-xs text-amber-300">
        Sin comparable compatible
      </span>
    );
  }
  if (comparison.better_than_compatible_automatic) {
    return (
      <span className="inline-block rounded-md border border-emerald-800/70 bg-emerald-950/60 px-2 py-0.5 text-xs text-emerald-300">
        Supera al compatible
      </span>
    );
  }
  return (
    <span className="inline-block rounded-md border border-[#2a2a3d] bg-[#1e1e2d] px-2 py-0.5 text-xs text-secondary-300">
      Por debajo del compatible
    </span>
  );
}

export default function OpportunitiesPage() {
  const [origin, setOrigin] = useState("all");
  const [sort, setSort] = useState("risk_adjusted_profit");
  const [selected, setSelected] = useState<GlobalCandidate | null>(null);

  const [maxBudgetInput, setMaxBudgetInput] = useState("");
  const [fuelFilter, setFuelFilter] = useState("");
  const [transmissionFilter, setTransmissionFilter] = useState("");
  const [maxAgeInput, setMaxAgeInput] = useState("");
  const [maxMileageInput, setMaxMileageInput] = useState("");

  const activeFilters: CompatibilityFilters = useMemo(
    () => ({
      max_purchase_price: maxBudgetInput.trim() ? Number(maxBudgetInput) : undefined,
      fuel_type: fuelFilter || undefined,
      transmission: transmissionFilter || undefined,
      max_age_years: maxAgeInput.trim() ? Number(maxAgeInput) : undefined,
      max_mileage: maxMileageInput.trim() ? Number(maxMileageInput) : undefined,
    }),
    [maxBudgetInput, fuelFilter, transmissionFilter, maxAgeInput, maxMileageInput],
  );

  const query = useQuery({
    queryKey: ["global-ranking", activeFilters],
    queryFn: () => globalRankingService.list(activeFilters),
    staleTime: 30000,
  });

  const items = useMemo(
    () =>
      [...(query.data?.results ?? [])]
        .filter((x) => origin === "all" || x.origin === origin)
        .sort((a, b) => {
          const av = a[sort as keyof GlobalCandidate];
          const bv = b[sort as keyof GlobalCandidate];
          return Number(bv ?? Number.NEGATIVE_INFINITY) - Number(av ?? Number.NEGATIVE_INFINITY);
        }),
    [query.data, origin, sort],
  );

  const manual = query.data?.results.filter((x) => x.origin === "manual").length ?? 0;
  const automatic = query.data?.results.filter((x) => x.origin === "automatic").length ?? 0;
  const topCandidate = query.data?.results[0];
  const criteria = query.data?.compatibility_criteria_applied ?? [];
  const scopeLabel =
    query.data?.comparison_scope === "filtered"
      ? `Comparación compatible activa (${criteria.join(", ")})`
      : "Comparación global sin filtros activos";

  return (
    <main className="mx-auto max-w-7xl space-y-5">
      <header className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <h1 className="text-xl font-bold text-white">Oportunidades</h1>
          <p className="text-sm text-secondary-500">Ranking global real de candidatos</p>
        </div>
        {query.data && (
          <span
            data-testid="comparison-scope-badge"
            className="rounded-lg border border-[#2a2a3d] bg-[#16161f] px-3 py-1.5 text-xs text-secondary-300"
          >
            {scopeLabel}
          </span>
        )}
      </header>

      <section className="grid grid-cols-2 gap-3 md:grid-cols-4">
        <Metric label="Candidatos" value={String(query.data?.total ?? 0)} />
        <Metric label="Manuales" value={String(manual)} />
        <Metric label="Automáticos" value={String(automatic)} />
        <Metric
          label="Mejor riesgo ajustado"
          value={euro(topCandidate?.risk_adjusted_profit)}
          subvalue={topCandidate?.net_profit != null ? `Neto: ${euro(topCandidate.net_profit)}` : undefined}
        />
      </section>

      <section className="flex flex-wrap gap-3 rounded-xl border border-[#1e1e2d] bg-[#16161f] p-3">
        <select
          aria-label="Procedencia"
          value={origin}
          onChange={(e) => setOrigin(e.target.value)}
          className="rounded-lg bg-[#0f0f17] px-3 py-2 text-sm text-white"
        >
          <option value="all">Todas</option>
          <option value="manual">Manuales</option>
          <option value="automatic">Automáticas</option>
        </select>
        <select
          aria-label="Ordenar"
          value={sort}
          onChange={(e) => setSort(e.target.value)}
          className="rounded-lg bg-[#0f0f17] px-3 py-2 text-sm text-white"
        >
          <option value="risk_adjusted_profit">Riesgo ajustado</option>
          <option value="net_profit">Beneficio neto</option>
          <option value="roi">ROI</option>
        </select>
        <input
          type="number"
          min={0}
          aria-label="Presupuesto máximo"
          placeholder="Presupuesto máx. (€)"
          value={maxBudgetInput}
          onChange={(e) => setMaxBudgetInput(e.target.value)}
          className="w-40 rounded-lg bg-[#0f0f17] px-3 py-2 text-sm text-white placeholder:text-secondary-500"
        />
        <select
          aria-label="Combustible"
          value={fuelFilter}
          onChange={(e) => setFuelFilter(e.target.value)}
          className="rounded-lg bg-[#0f0f17] px-3 py-2 text-sm text-white"
        >
          <option value="">Combustible (todos)</option>
          <option value="diesel">Diésel</option>
          <option value="gasoline">Gasolina</option>
          <option value="hybrid">Híbrido</option>
          <option value="electric">Eléctrico</option>
        </select>
        <select
          aria-label="Transmisión"
          value={transmissionFilter}
          onChange={(e) => setTransmissionFilter(e.target.value)}
          className="rounded-lg bg-[#0f0f17] px-3 py-2 text-sm text-white"
        >
          <option value="">Transmisión (todas)</option>
          <option value="manual">Manual</option>
          <option value="automatic">Automática</option>
        </select>
        <input
          type="number"
          min={0}
          aria-label="Antigüedad máxima"
          placeholder="Antigüedad máx. (años)"
          value={maxAgeInput}
          onChange={(e) => setMaxAgeInput(e.target.value)}
          className="w-40 rounded-lg bg-[#0f0f17] px-3 py-2 text-sm text-white placeholder:text-secondary-500"
        />
        <input
          type="number"
          min={0}
          aria-label="Kilometraje máximo"
          placeholder="Km máx."
          value={maxMileageInput}
          onChange={(e) => setMaxMileageInput(e.target.value)}
          className="w-32 rounded-lg bg-[#0f0f17] px-3 py-2 text-sm text-white placeholder:text-secondary-500"
        />
        <button
          onClick={() => query.refetch()}
          className="rounded-lg border border-[#2a2a3d] px-3 py-2 text-sm text-secondary-300"
        >
          Actualizar
        </button>
      </section>

      {query.isError && (
        <p className="rounded-lg border border-red-800 p-4 text-red-300">No se pudo cargar el ranking real.</p>
      )}
      {!query.isLoading && !query.isError && !items.length && (
        <p className="rounded-lg border border-[#1e1e2d] p-8 text-center text-secondary-400">
          No hay candidatos persistidos.
        </p>
      )}

      <div className="overflow-x-auto rounded-xl border border-[#1e1e2d] bg-[#16161f]">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-[#2a2a3d] text-xs uppercase text-secondary-500">
            <tr>
              {["Vehículo", "Origen", "Precio", "Beneficio", "ROI", "Riesgo ajustado", "Comparación compatible", "Confianza", ""].map((h) => (
                <th key={h} className="px-4 py-3">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={`${item.origin}-${item.id}`} className="border-b border-[#1e1e2d] text-secondary-200">
                <td className="px-4 py-3 font-medium text-white">
                  {item.brand || "Sin dato"} {item.model || ""} {item.version || ""}
                  <div className="text-xs text-secondary-500">
                    {item.year ?? "Sin dato"} · {item.mileage != null ? `${item.mileage.toLocaleString("es-ES")} km` : "Sin dato"}
                  </div>
                </td>
                <td className="px-4 py-3">{item.origin}</td>
                <td className="px-4 py-3">{euro(item.price)}</td>
                <td className="px-4 py-3">{euro(item.net_profit)}</td>
                <td className="px-4 py-3">{pct(item.roi)}</td>
                <td className="px-4 py-3 font-semibold">{euro(item.risk_adjusted_profit)}</td>
                <td className="px-4 py-3">
                  {item.origin === "manual" ? (
                    <ComparisonBadge comparison={item.comparison_to_best_automatic_compatible} />
                  ) : (
                    <span className="text-xs text-secondary-500">Referencia</span>
                  )}
                </td>
                <td className="px-4 py-3">{pct(item.confidence, 0)}</td>
                <td className="px-4 py-3">
                  <button onClick={() => setSelected(item)} className="text-primary-400">
                    Detalle
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {selected && <Detail item={selected} filters={activeFilters} close={() => setSelected(null)} />}
    </main>
  );
}

function Metric({ label, value, subvalue }: { label: string; value: string; subvalue?: string }) {
  return (
    <div className="rounded-xl border border-[#1e1e2d] bg-[#16161f] p-4">
      <p className="text-xs text-secondary-500">{label}</p>
      <p className="mt-1 text-lg font-semibold text-white">{value}</p>
      {subvalue && <p className="mt-0.5 text-xs text-secondary-400">{subvalue}</p>}
    </div>
  );
}

function CandidatePhoto({ image }: { image: ManualCandidateImageRef }) {
  const directUrl = image.url || image.storage_path;
  const isHttpUrl = directUrl.startsWith("http://") || directUrl.startsWith("https://");
  const [blobSrc, setBlobSrc] = useState<string | null>(null);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (isHttpUrl || !image.url) return;
    let active = true;
    let objectUrl: string | null = null;
    globalRankingService
      .fetchImageBlobUrl(image.url)
      .then((blobUrl) => {
        if (!active) {
          URL.revokeObjectURL(blobUrl);
          return;
        }
        objectUrl = blobUrl;
        setBlobSrc(blobUrl);
      })
      .catch(() => {
        if (active) setFailed(true);
      });
    return () => {
      active = false;
      if (objectUrl) URL.revokeObjectURL(objectUrl);
    };
  }, [image.url, isHttpUrl]);

  const src = isHttpUrl ? directUrl : blobSrc;

  if (failed || (!isHttpUrl && !image.url)) {
    return (
      <div className="flex h-28 items-center justify-center rounded-lg border border-[#2a2a3d] bg-[#0f0f17] text-xs text-secondary-500">
        Imagen no disponible
      </div>
    );
  }
  if (!src) {
    return (
      <div className="flex h-28 items-center justify-center rounded-lg border border-[#2a2a3d] bg-[#0f0f17] text-xs text-secondary-400">
        Cargando foto…
      </div>
    );
  }
  return (
    <img
      src={src}
      alt={`Foto ${image.upload_order + 1} del candidato`}
      className="h-28 w-full rounded-lg border border-[#2a2a3d] object-cover"
    />
  );
}

function Detail({
  item,
  filters,
  close,
}: {
  item: GlobalCandidate;
  filters: CompatibilityFilters;
  close: () => void;
}) {
  const isManual = item.origin === "manual";
  const detailQuery = useQuery({
    queryKey: ["manual-candidate-detail", item.id, filters],
    queryFn: () => globalRankingService.getById(item.id, filters),
    enabled: isManual,
  });
  const matchesQuery = useQuery({
    queryKey: ["candidate-matches", item.id, filters],
    queryFn: () => globalRankingService.matches(item.id, filters),
    enabled: isManual,
  });

  if (!isManual) {
    return (
      <div className="fixed inset-0 z-30 flex items-center justify-center bg-black/60 p-4" role="dialog" aria-modal="true">
        <div className="max-h-[85vh] w-full max-w-2xl overflow-y-auto rounded-xl border border-[#2a2a3d] bg-[#16161f] p-5 text-secondary-200">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-white">
              {item.brand || "Sin dato"} {item.model || ""} {item.version || ""}
            </h2>
            <button onClick={close} className="rounded-lg border border-[#2a2a3d] px-3 py-1 text-sm">
              Cerrar
            </button>
          </div>
          <div className="mt-4 grid grid-cols-2 gap-3">
            <Metric label="Precio" value={euro(item.price)} />
            <Metric label="Beneficio neto" value={euro(item.net_profit)} />
            <Metric label="ROI" value={pct(item.roi)} />
            <Metric label="Riesgo ajustado" value={euro(item.risk_adjusted_profit)} />
          </div>
          <p className="mt-4 text-sm text-secondary-400">Origen: automático ({item.source || "sin proveedor"})</p>
          {item.url && (
            <a
              href={item.url}
              target="_blank"
              rel="noopener noreferrer"
              className="mt-2 inline-block text-sm text-primary-400 underline"
            >
              Ver anuncio original
            </a>
          )}
        </div>
      </div>
    );
  }

  const detail = detailQuery.data;
  const incomplete = detail ? isIncompleteManual(detail) : false;
  const economics = detail?.economics ?? {};
  const comparison = detail?.comparison_to_best_automatic_compatible ?? item.comparison_to_best_automatic_compatible;
  const bestCompat = detail?.best_automatic_compatible ?? item.best_automatic_compatible;
  const extractedEntries = Object.entries(detail?.extracted ?? {});

  return (
    <div className="fixed inset-0 z-30 flex items-center justify-center bg-black/60 p-4" role="dialog" aria-modal="true">
      <div className="max-h-[90vh] w-full max-w-4xl space-y-5 overflow-y-auto rounded-xl border border-[#2a2a3d] bg-[#16161f] p-6 text-secondary-200">
        <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#2a2a3d] pb-3">
          <div>
            <h2 className="text-lg font-bold text-white">
              {String(detail?.extracted?.brand?.value ?? item.brand ?? "Candidato manual")}{" "}
              {String(detail?.extracted?.model?.value ?? item.model ?? "")}{" "}
              {String(detail?.extracted?.version?.value ?? item.version ?? "")}
            </h2>
            {detail && (
              <p className="mt-1 text-xs text-secondary-400">
                Extracción: <strong className="text-white">{detail.extraction_status}</strong> · Deduplicación:{" "}
                <strong className="text-white">{detail.deduplication_status}</strong> · Fuente: {detail.source}
              </p>
            )}
          </div>
          <button onClick={close} className="rounded-lg border border-[#2a2a3d] px-3 py-1 text-sm text-secondary-300">
            Cerrar
          </button>
        </div>

        {detailQuery.isLoading && (
          <p className="rounded-lg border border-[#2a2a3d] bg-[#0f0f17] p-4 text-sm text-secondary-300">
            Cargando detalle completo del candidato…
          </p>
        )}

        {detailQuery.isError && (
          <div className="flex items-center justify-between rounded-lg border border-red-800 bg-red-950/40 p-4 text-sm text-red-300">
            <span>No se pudo cargar el detalle completo del candidato.</span>
            <button onClick={() => detailQuery.refetch()} className="rounded border border-red-700 px-2.5 py-1 text-xs">
              Reintentar
            </button>
          </div>
        )}

        {detail && (
          <>
            <div className="flex flex-wrap items-center gap-4 text-sm">
              {detail.original_url ? (
                <a
                  href={detail.original_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-primary-400 underline"
                >
                  Abrir anuncio original
                </a>
              ) : (
                <span className="text-secondary-500">Sin URL original</span>
              )}
            </div>

            {incomplete && (
              <div className="rounded-lg border border-amber-700 bg-amber-950/40 p-4 text-sm text-amber-200">
                Candidato incompleto: faltan datos esenciales (marca, modelo o precio). No se muestra rentabilidad calculada.
              </div>
            )}

            <section className="space-y-2">
              <h3 className="text-sm font-semibold uppercase tracking-wide text-secondary-400">Fotografías</h3>
              {detail.images.length === 0 ? (
                <p className="rounded-lg border border-[#2a2a3d] bg-[#0f0f17] p-3 text-xs text-secondary-500">
                  Sin fotografías almacenadas.
                </p>
              ) : (
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  {detail.images.map((img) => (
                    <CandidatePhoto key={img.id} image={img} />
                  ))}
                </div>
              )}
            </section>

            {!incomplete && (
              <section className="space-y-3">
                <h3 className="text-sm font-semibold uppercase tracking-wide text-secondary-400">
                  Análisis económico y riesgo
                </h3>
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  <Metric label="Riesgo ajustado" value={euro(economics.risk_adjusted_profit)} />
                  <Metric label="Beneficio neto" value={euro(economics.net_profit)} />
                  <Metric label="ROI" value={pct(economics.roi)} />
                  <Metric label="Coste total" value={euro(economics.total_cost)} />
                  <Metric label="Precio compra" value={euro(economics.purchase_price)} />
                  <Metric label="Venta estimada" value={euro(economics.estimated_sale_price)} />
                  <Metric label="Riesgo" value={economics.risk_level || "Sin dato"} />
                  <Metric label="Recomendación" value={economics.recommendation || "Sin dato"} />
                </div>

                {economics.cost_breakdown?.components && economics.cost_breakdown.components.length > 0 && (
                  <div className="rounded-lg border border-[#2a2a3d] bg-[#0f0f17] p-3">
                    <p className="mb-2 text-xs font-semibold text-secondary-400">Desglose de costes</p>
                    <div className="grid grid-cols-2 gap-2 text-xs sm:grid-cols-4">
                      {economics.cost_breakdown.components.map((c) => (
                        <div key={c.key} className="flex justify-between gap-2 rounded bg-[#16161f] px-2.5 py-1.5">
                          <span className="text-secondary-400">{c.label}</span>
                          <span className="font-medium text-white">{euro(c.amount)}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {economics.scenarios && economics.scenarios.length > 0 && (
                  <div className="rounded-lg border border-[#2a2a3d] bg-[#0f0f17] p-3">
                    <p className="mb-2 text-xs font-semibold text-secondary-400">Escenarios</p>
                    <div className="grid grid-cols-1 gap-2 sm:grid-cols-3">
                      {economics.scenarios.map((s) => (
                        <div key={s.label} className="rounded border border-[#2a2a3d] bg-[#16161f] p-2.5 text-xs">
                          <p className="font-semibold text-white">{SCENARIO_LABELS[s.label] || s.label}</p>
                          <p className="mt-1 text-secondary-400">Venta: {euro(s.sale_price)}</p>
                          <p className="text-secondary-300">Beneficio neto: {euro(s.net_profit)}</p>
                          <p className="text-secondary-300">ROI: {pct(s.roi_percentage)}</p>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {((economics.warnings?.length ?? 0) > 0 || (economics.coherence_warnings?.length ?? 0) > 0) && (
                  <div className="rounded-lg border border-amber-800/70 bg-amber-950/30 p-3 text-xs text-amber-200">
                    <p className="font-semibold">Alertas de riesgo y coherencia</p>
                    <ul className="mt-1 list-disc pl-4">
                      {[...(economics.warnings ?? []), ...(economics.coherence_warnings ?? [])].map((w, idx) => (
                        <li key={idx}>{w}</li>
                      ))}
                    </ul>
                  </div>
                )}
              </section>
            )}

            <section className="space-y-2">
              <h3 className="text-sm font-semibold uppercase tracking-wide text-secondary-400">
                Comparación con el mejor automático compatible
              </h3>
              <div className="rounded-lg border border-[#2a2a3d] bg-[#0f0f17] p-3 text-xs space-y-1.5">
                {comparison?.compatible_found && bestCompat ? (
                  <>
                    <p className="text-white">
                      Comparable: <strong>{bestCompat.brand} {bestCompat.model}</strong> ({bestCompat.year ?? "—"}) ·{" "}
                      Precio: {euro(bestCompat.price)} · Riesgo ajustado: {euro(bestCompat.risk_adjusted_profit)}
                    </p>
                    <p className="text-secondary-300">
                      Diferencia riesgo ajustado: {euro(comparison.risk_adjusted_profit_difference)} · Beneficio neto:{" "}
                      {euro(comparison.net_profit_difference)} · ROI:{" "}
                      {comparison.roi_difference == null ? "Sin dato" : `${comparison.roi_difference.toFixed(1)} pp`}
                    </p>
                    <p className="text-secondary-400">
                      Criterios aplicados:{" "}
                      {comparison.compatibility_criteria_applied.length
                        ? comparison.compatibility_criteria_applied.join(", ")
                        : "global_unfiltered"}
                    </p>
                    <ComparisonBadge comparison={comparison} />
                  </>
                ) : (
                  <p className="text-amber-300">
                    {comparison?.incompatible_reason || "No hay ningún automático compatible para comparar."}
                  </p>
                )}
              </div>
            </section>

            <section className="space-y-2">
              <h3 className="text-sm font-semibold uppercase tracking-wide text-secondary-400">
                Datos extraídos y evidencia por campo
              </h3>
              {extractedEntries.length === 0 ? (
                <p className="text-xs text-secondary-500">Sin campos extraídos.</p>
              ) : (
                <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                  {extractedEntries.map(([key, field]: [string, ExtractedField]) => {
                    const badgeClass = STATUS_BADGE[field.status] ?? STATUS_BADGE.unavailable;
                    const evidence = field.evidence || field.basis || field.source;
                    return (
                      <div key={key} className="rounded-lg border border-[#2a2a3d] bg-[#0f0f17] p-2.5 text-xs">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-semibold text-white">{FIELD_LABELS[key] || key}</span>
                          <span className={`rounded border px-1.5 py-0.5 text-[11px] ${badgeClass}`}>{field.status}</span>
                        </div>
                        <p className="mt-1 text-secondary-200">{formatFieldValue(field.value)}</p>
                        <p className="mt-1 text-secondary-500">
                          Confianza: {Math.round((field.confidence ?? 0) * 100)}% · Evidencia:{" "}
                          {evidence || "Sin evidencia"}
                        </p>
                      </div>
                    );
                  })}
                </div>
              )}
            </section>

            <section className="space-y-2">
              <h3 className="text-sm font-semibold uppercase tracking-wide text-secondary-400">Coincidencias</h3>
              {matchesQuery.isLoading ? (
                <p className="text-xs text-secondary-400">Cargando coincidencias…</p>
              ) : matchesQuery.isError ? (
                <p className="text-xs text-red-300">No se pudieron cargar las coincidencias.</p>
              ) : (matchesQuery.data?.matches.length ?? 0) === 0 ? (
                <p className="text-xs text-secondary-500">Sin coincidencias con candidatos automáticos.</p>
              ) : (
                <ul className="space-y-1.5 text-xs">
                  {matchesQuery.data!.matches.map((m) => (
                    <li key={m.automatic_id} className="rounded-lg border border-[#2a2a3d] bg-[#0f0f17] p-2.5">
                      <span className="font-semibold text-white">{m.classification}</span> · Score {m.score} ·{" "}
                      Razones: {m.reasons.join(", ") || "—"}
                      {m.compatible === false && m.incompatible_reasons?.length ? (
                        <span className="block text-amber-300">
                          Incompatible: {m.incompatible_reasons.join("; ")}
                        </span>
                      ) : null}
                    </li>
                  ))}
                </ul>
              )}
            </section>
          </>
        )}
      </div>
    </div>
  );
}
