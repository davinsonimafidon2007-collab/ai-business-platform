"use client";

import { useState } from "react";
import { useMutation, useQuery } from "@tanstack/react-query";
import type { AxiosError } from "axios";
import { calculateImport, listProfiles, eur, pct } from "@/app/services/importCalculator";
import { Button } from "@/app/components/ui/button";

const PROFILES = ["SPAIN", "ES", "PORTUGAL", "PT", "GERMANY", "DE", "DEFAULT"];

const riskColor = (risk?: string | null) => {
  switch (risk) {
    case "LOW":
      return "text-green-600 dark:text-green-400";
    case "MEDIUM":
      return "text-yellow-600 dark:text-yellow-400";
    case "HIGH":
      return "text-red-600 dark:text-red-400";
    default:
      return "text-secondary-500 dark:text-secondary-400";
  }
};

function getErrorMessage(err: Error): string {
  const axiosErr = err as AxiosError;
  if (axiosErr.response) {
    const detail = axiosErr.response.data as
      | { detail?: string }
      | string
      | undefined;
    if (typeof detail === "object" && detail?.detail) {
      return detail.detail;
    }
  }
  return err.message || "Error al calcular la importación.";
}

export function ImportCalculatorPanel() {
  const [purchasePrice, setPurchasePrice] = useState<string>("");
  const [sellerType, setSellerType] = useState<string>("private");
  const [co2Gkm, setCo2Gkm] = useState<string>("");
  const [estimatedSalePrice, setEstimatedSalePrice] = useState<string>("");
  const [profile, setProfile] = useState<string>("SPAIN");
  const [transportCost, setTransportCost] = useState<string>("");
  const [registrationCost, setRegistrationCost] = useState<string>("");
  const [inspectionCost, setInspectionCost] = useState<string>("");
  const [paperworkCost, setPaperworkCost] = useState<string>("");
  const [miscellaneousCost, setMiscellaneousCost] = useState<string>("");
  const [savedMsg, setSavedMsg] = useState<string | null>(null);
  const [saveError, setSaveError] = useState<string | null>(null);

  const { data: profiles, isLoading: profilesLoading } = useQuery({
    queryKey: ["import-calculator-profiles"],
    queryFn: listProfiles,
    retry: 1,
  });

  const calculate = useMutation({
    mutationFn: () =>
      calculateImport({
        purchase_price: purchasePrice ? Number(purchasePrice) : NaN,
        seller_type: sellerType || undefined,
        co2_gkm: co2Gkm ? Number(co2Gkm) : undefined,
        estimated_sale_price: estimatedSalePrice ? Number(estimatedSalePrice) : undefined,
        profile_name: profile || undefined,
        transport_cost: transportCost ? Number(transportCost) : undefined,
        registration_cost: registrationCost ? Number(registrationCost) : undefined,
        inspection_cost: inspectionCost ? Number(inspectionCost) : undefined,
        paperwork_cost: paperworkCost ? Number(paperworkCost) : undefined,
        miscellaneous_cost: miscellaneousCost ? Number(miscellaneousCost) : undefined,
      }),
  });

  return (
    <div className="mt-4 border-t border-secondary-200 pt-4 dark:border-secondary-700">
      <Button variant="outline" size="sm">
        Calculadora de importación
      </Button>

      <div className="mt-4 rounded-lg border border-secondary-200 bg-secondary-50 p-4 dark:border-secondary-700 dark:bg-secondary-900/40">
        <div className="flex flex-wrap items-end gap-3">
          <div className="flex flex-col gap-1">
            <label htmlFor="calc-purchase-price" className="text-xs font-medium text-secondary-600 dark:text-secondary-300">
              Precio de compra (EUR)
            </label>
            <input
              id="calc-purchase-price"
              type="number"
              min={0}
              step="0.01"
              value={purchasePrice}
              onChange={(e) => setPurchasePrice(e.target.value)}
              placeholder="ej. 18000"
              className="block w-44 rounded-md border border-secondary-300 bg-white px-3 py-1.5 text-sm text-secondary-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-secondary-600 dark:bg-secondary-900 dark:text-secondary-100"
            />
          </div>

          <div className="flex flex-col gap-1">
            <label htmlFor="calc-seller-type" className="text-xs font-medium text-secondary-600 dark:text-secondary-300">
              Vendedor
            </label>
            <select
              id="calc-seller-type"
              value={sellerType}
              onChange={(e) => setSellerType(e.target.value)}
              className="block rounded-md border border-secondary-300 bg-white px-3 py-1.5 text-sm text-secondary-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-secondary-600 dark:bg-secondary-900 dark:text-secondary-100"
            >
              <option value="private">Particular</option>
              <option value="dealer">Concesionario / profesional</option>
            </select>
          </div>

          <div className="flex flex-col gap-1">
            <label htmlFor="calc-co2" className="text-xs font-medium text-secondary-600 dark:text-secondary-300">
              CO₂ (g/km)
            </label>
            <input
              id="calc-co2"
              type="number"
              min={0}
              step={1}
              value={co2Gkm}
              onChange={(e) => setCo2Gkm(e.target.value)}
              placeholder="ej. 145"
              className="block w-32 rounded-md border border-secondary-300 bg-white px-3 py-1.5 text-sm text-secondary-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-secondary-600 dark:bg-secondary-900 dark:text-secondary-100"
            />
            <p className="text-[10px] text-secondary-400">
              Necesario para el IEDMT en España
            </p>
          </div>

          <div className="flex flex-col gap-1">
            <label htmlFor="calc-sale-price" className="text-xs font-medium text-secondary-600 dark:text-secondary-300">
              Precio de venta estimado (EUR)
            </label>
            <input
              id="calc-sale-price"
              type="number"
              min={0}
              step="0.01"
              value={estimatedSalePrice}
              onChange={(e) => setEstimatedSalePrice(e.target.value)}
              placeholder="ej. 24000"
              className="block w-44 rounded-md border border-secondary-300 bg-white px-3 py-1.5 text-sm text-secondary-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-secondary-600 dark:bg-secondary-900 dark:text-secondary-100"
            />
          </div>

          <div className="flex flex-col gap-1">
            <label htmlFor="calc-profile" className="text-xs font-medium text-secondary-600 dark:text-secondary-300">
              Perfil
            </label>
            <select
              id="calc-profile"
              value={profile}
              onChange={(e) => setProfile(e.target.value)}
              className="block rounded-md border border-secondary-300 bg-white px-3 py-1.5 text-sm text-secondary-900 focus:border-primary-500 focus:outline-none focus:ring-1 focus:ring-primary-500 dark:border-secondary-600 dark:bg-secondary-900 dark:text-secondary-100"
            >
              {profilesLoading ? (
                <option disabled>Cargando perfiles…</option>
              ) : (
                (profiles ?? []).map((p) => (
                  <option key={p.name} value={p.name}>
                    {p.name}{p.aliases.length ? ` (${p.aliases.join(", ")})` : ""}
                  </option>
                ))
              )}
            </select>
          </div>

          <Button
            variant="primary"
            size="sm"
            disabled={calculate.isPending || !purchasePrice}
            onClick={() => calculate.mutate()}
          >
            {calculate.isPending ? "Calculando…" : "Calcular"}
          </Button>
        </div>

        {calculate.isError && (
          <p className="mt-3 text-sm text-red-600 dark:text-red-400">
            {getErrorMessage(calculate.error)}
          </p>
        )}

        {calculate.data && (
          <div className="mt-4 space-y-4">
            <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
              <div>
                <p className="text-xs font-medium text-secondary-500 dark:text-secondary-400">
                  Coste total de importación
                </p>
                <p className="mt-1 text-xl font-bold text-secondary-900 dark:text-secondary-100">
                  {eur(calculate.data.total_cost)}
                </p>
              </div>
              <div>
                <p className="text-xs font-medium text-secondary-500 dark:text-secondary-400">
                  Precio de venta estimado
                </p>
                <p className="mt-1 font-semibold text-secondary-900 dark:text-secondary-100">
                  {eur(calculate.data.estimated_sale_price)}
                </p>
              </div>
              <div>
                <p className="text-xs font-medium text-secondary-500 dark:text-secondary-400">
                  Beneficio neto
                </p>
                <p className={`mt-1 text-xl font-bold ${
                  (calculate.data.net_profit ?? 0) >= 0
                    ? "text-green-700 dark:text-green-400"
                    : "text-red-600 dark:text-red-400"
                }`}>
                  {eur(calculate.data.net_profit)}
                </p>
              </div>
              <div>
                <p className="text-xs font-medium text-secondary-500 dark:text-secondary-400">
                  ROI
                </p>
                <p className="mt-1 font-semibold text-secondary-900 dark:text-secondary-100">
                  {pct(calculate.data.roi_percentage)}
                </p>
              </div>
              <div className="flex items-center gap-3">
                <span className={`text-sm font-medium ${riskColor(
                  calculate.data.risk_level
                )}`}>
                  Riesgo: {calculate.data.risk_label_es || calculate.data.risk_level}
                </span>
              </div>
              <div className="flex items-center gap-3">
                <span className={`text-sm font-medium ${
                  calculate.data.compensates
                    ? "text-green-600 dark:text-green-400"
                    : "text-amber-600 dark:text-amber-400"
                }`}>
                  {calculate.data.compensates ? "✓ Compensa" : "✗ No compensa"}
                </span>
              </div>
            </div>

            {(calculate.data.coherence_warnings?.length ?? 0) > 0 && (
              <ul className="mt-3 list-disc space-y-1 pl-4 text-xs text-amber-700 dark:text-amber-400">
                {calculate.data.coherence_warnings!.map((msg, i) => (
                  <li key={i}>{msg}</li>
                ))}
              </ul>
            )}

            <div>
              <p className="mb-2 text-xs font-medium text-secondary-500 dark:text-secondary-400">
                Desglose de costes
              </p>
              <div className="overflow-hidden rounded-lg border border-secondary-200 dark:border-secondary-700">
                <table className="w-full text-left text-sm">
                  <thead>
                    <tr className="bg-secondary-100 dark:bg-secondary-800/40">
                      <th className="px-3 py-2 text-xs font-medium text-secondary-600 dark:text-secondary-300">
                        Concepto
                      </th>
                      <th className="px-3 py-2 text-xs font-medium text-secondary-600 dark:text-secondary-300 text-right">
                        EUR
                      </th>
                    </tr>
                  </thead>
                  <tbody>
                    {calculate.data.cost_lines.map((line) => (
                      <tr
                        key={line.key}
                        className="odd:bg-white even:bg-secondary-50 dark:odd:bg-secondary-800 dark:even:bg-secondary-900/40 border-b border-secondary-200 dark:border-secondary-700/40"
                      >
                        <td className="px-3 py-2 text-secondary-600 dark:text-secondary-300">
                          {line.label_es}
                        </td>
                        <td className="px-3 py-2 text-right font-medium text-secondary-900 dark:text-secondary-100">
                          {eur(line.amount)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>

            {calculate.data.max_purchase_price != null && (
              <div className="pt-3 border-t border-secondary-200 dark:border-secondary-700">
                <p className="mb-2 text-xs font-medium text-secondary-500 dark:text-secondary-400">
                  Precio máximo de compra recomendado
                </p>
                <p className="text-xl font-bold text-secondary-900 dark:text-secondary-100">
                  {eur(calculate.data.max_purchase_price)}
                </p>
                <p className="text-[10px] text-secondary-400">
                  Límite por:{" "}
                  {calculate.data.max_purchase_price_binding_constraint === "roi"
                    ? "ROI mínimo"
                    : "margen mínimo"}
                </p>
              </div>
            )}

            <div className="flex flex-wrap items-center gap-3">
              {savedMsg && (
                <span className="text-sm font-medium text-green-600 dark:text-green-400">
                  {savedMsg}
                </span>
              )}
              {saveError && (
                <span className="text-sm font-medium text-red-600 dark:text-red-400">
                  {saveError}
                </span>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
