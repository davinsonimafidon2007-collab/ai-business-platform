"use client";

import React, { useState } from "react";
import type { InspectionSummary as InspectionSummaryData } from "../../types/inspection";

interface InspectionSummaryProps {
  summary: InspectionSummaryData;
  onExport?: () => void;
  onNewInspection?: () => void;
}

function getRiskLevelColor(level: string): string {
  switch (level.toLowerCase()) {
    case "critical":
    case "high":
      return "bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300";
    case "medium":
      return "bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-300";
    case "low":
      return "bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300";
    default:
      return "bg-gray-100 text-gray-800 dark:bg-secondary-700 dark:text-secondary-300";
  }
}

function getConditionColor(condition: number | null): string {
  if (condition === null) return "bg-gray-100 text-gray-800 dark:bg-secondary-700 dark:text-secondary-300";
  if (condition >= 8) return "bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300";
  if (condition >= 5) return "bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-300";
  return "bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300";
}

export function InspectionSummary({
  summary,
  onExport,
  onNewInspection,
}: InspectionSummaryProps) {
  const [scriptCopied, setScriptCopied] = useState(false);
  const [copyError, setCopyError] = useState(false);

  const copyInPersonScript = async () => {
    if (!summary.negotiation) return;
    const negotiation = summary.negotiation;
    const script = negotiation.negotiation_script;
    const text = [
      script.opening,
      ...script.defect_based_points,
      ...script.market_based_points,
      `Oferta inicial: ${negotiation.recommended_initial_offer.toFixed(0)} €`,
      `Precio objetivo: ${negotiation.recommended_counter_offer.toFixed(0)} €`,
      `Máximo absoluto: ${negotiation.maximum_purchase_price.toFixed(0)} €`,
      script.closing,
    ].filter(Boolean).join("\n");
    try {
      await navigator.clipboard.writeText(text);
      setScriptCopied(true);
      setCopyError(false);
    } catch (error) {
      console.error("No se pudo copiar el guion presencial", error);
      setScriptCopied(false);
      setCopyError(true);
    }
  };

  return (
    <div className="space-y-6">
      <div className="rounded-lg bg-white p-6 shadow dark:bg-secondary-900 dark:shadow-none dark:ring-1 dark:ring-primary-900/20">
        <h2 className="text-xl font-semibold text-secondary-900 dark:text-secondary-100">Resumen de Inspección</h2>

        <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
          <div className="rounded-lg bg-gray-50 dark:bg-secondary-800 p-3">
            <p className="text-sm text-secondary-500 dark:text-secondary-400">Estado general</p>
            <p
              className={`mt-1 inline-block rounded-full px-2 py-0.5 text-sm font-medium ${getConditionColor(summary.overall_condition)}`}
            >
              {summary.overall_condition !== null
                ? `${summary.overall_condition}/10`
                : "N/A"}
            </p>
          </div>

          <div className="rounded-lg bg-gray-50 dark:bg-secondary-800 p-3">
            <p className="text-sm text-secondary-500 dark:text-secondary-400">Riesgo</p>
            <p
              className={`mt-1 inline-block rounded-full px-2 py-0.5 text-sm font-medium ${getRiskLevelColor(summary.risk_level)}`}
            >
              {summary.risk_level}
            </p>
          </div>

          <div className="rounded-lg bg-gray-50 dark:bg-secondary-800 p-3">
            <p className="text-sm text-secondary-500 dark:text-secondary-400">Defectos totales</p>
            <p className="mt-1 text-lg font-semibold text-secondary-900 dark:text-secondary-100">
              {summary.defects.total}
            </p>
          </div>

          <div className="rounded-lg bg-gray-50 dark:bg-secondary-800 p-3">
            <p className="text-sm text-secondary-500 dark:text-secondary-400">Coste reparación</p>
            <p className="mt-1 text-lg font-semibold text-secondary-900 dark:text-secondary-100">
              {summary.costs.total_repair_cost.toFixed(2)} €
            </p>
          </div>
        </div>

        <div className="mt-4">
          <p className="text-sm text-secondary-500 dark:text-secondary-400">Recomendación</p>
          <p className="mt-1 text-secondary-900 dark:text-secondary-100">{summary.recommendation}</p>
        </div>
      </div>

      <div className="rounded-lg bg-white p-6 shadow dark:bg-secondary-900 dark:shadow-none dark:ring-1 dark:ring-primary-900/20">
        <h3 className="text-lg font-semibold text-secondary-900 dark:text-secondary-100">
          Desglose de defectos
        </h3>

        <div className="mt-3 grid grid-cols-3 gap-3">
          <div className="rounded-lg bg-green-50 p-3 text-center dark:bg-green-900/20">
            <p className="text-2xl font-bold text-green-600 dark:text-green-400">{summary.defects.good}</p>
            <p className="text-sm text-green-700 dark:text-green-400">Correctos</p>
          </div>
          <div className="rounded-lg bg-yellow-50 p-3 text-center dark:bg-yellow-900/20">
            <p className="text-2xl font-bold text-yellow-600 dark:text-yellow-400">
              {summary.defects.warning}
            </p>
            <p className="text-sm text-yellow-700 dark:text-yellow-400">Advertencias</p>
          </div>
          <div className="rounded-lg bg-red-50 p-3 text-center dark:bg-red-900/20">
            <p className="text-2xl font-bold text-red-600 dark:text-red-400">{summary.defects.bad}</p>
            <p className="text-sm text-red-700 dark:text-red-400">Defectos</p>
          </div>
        </div>

        <div className="mt-4">
          <h4 className="font-medium text-secondary-700 dark:text-secondary-300">Defectos críticos</h4>
          <p className="text-2xl font-bold text-red-600">
            {summary.defects.critical}
          </p>
        </div>
      </div>

      <div className="rounded-lg bg-white p-6 shadow dark:bg-secondary-900 dark:shadow-none dark:ring-1 dark:ring-primary-900/20">
        <h3 className="text-lg font-semibold text-secondary-900 dark:text-secondary-100">
          Desglose de costes
        </h3>
        <div className="mt-3 space-y-2">
          <div className="flex justify-between">
            <span className="text-secondary-600 dark:text-secondary-400">Piezas</span>
            <span className="font-medium">
              {summary.costs.parts_cost.toFixed(2)} €
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-secondary-600 dark:text-secondary-400">Mano de obra</span>
            <span className="font-medium">
              {summary.costs.labor_cost.toFixed(2)} €
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-secondary-600 dark:text-secondary-400">Pintura y carrocería</span>
            <span className="font-medium">
              {summary.costs.paint_and_body_cost.toFixed(2)} €
            </span>
          </div>
          <hr className="border-secondary-200 dark:border-secondary-700" />
          <div className="flex justify-between text-lg font-semibold">
            <span>Total</span>
            <span>{summary.costs.total_repair_cost.toFixed(2)} €</span>
          </div>
        </div>
      </div>

      <div className="rounded-lg bg-white p-6 shadow dark:bg-secondary-900 dark:shadow-none dark:ring-1 dark:ring-primary-900/20">
        <h3 className="text-lg font-semibold text-secondary-900 dark:text-secondary-100">
          Progreso de revisión
        </h3>
        <div className="mt-3">
          <div className="flex items-center justify-between text-sm text-secondary-600 dark:text-secondary-400">
            <span>
              Revisados: {summary.progress.reviewed_items} /{" "}
              {summary.progress.total_items}
            </span>
            <span>{summary.progress.percentage.toFixed(0)}%</span>
          </div>
          <div className="mt-2 h-2 w-full rounded-full bg-gray-200 dark:bg-secondary-800">
            <div
              className="h-full rounded-full bg-primary-500 transition-all"
              style={{ width: `${summary.progress.percentage}%` }}
            />
          </div>
        </div>
      </div>

      {summary.negotiation && (
        <div className="rounded-lg bg-white p-6 shadow dark:bg-secondary-900 dark:shadow-none dark:ring-1 dark:ring-primary-900/20">
          <h3 className="text-lg font-semibold text-secondary-900 dark:text-secondary-100">Estrategia de Negociación</h3>

          <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
            <div className="rounded-lg bg-blue-50 p-3 dark:bg-blue-900/20">
              <p className="text-sm text-secondary-500 dark:text-secondary-400">Valor estimado</p>
              <p className="mt-1 text-lg font-bold text-blue-700 dark:text-blue-400">{summary.negotiation.estimated_vehicle_value.toFixed(0)} €</p>
            </div>
            <div className="rounded-lg bg-green-50 p-3 dark:bg-green-900/20">
              <p className="text-sm text-secondary-500 dark:text-secondary-400">Oferta inicial</p>
              <p className="mt-1 text-lg font-bold text-green-700 dark:text-green-400">{summary.negotiation.recommended_initial_offer.toFixed(0)} €</p>
            </div>
            <div className="rounded-lg bg-orange-50 p-3 dark:bg-orange-900/20">
              <p className="text-sm text-secondary-500 dark:text-secondary-400">Precio máximo</p>
              <p className="mt-1 text-lg font-bold text-orange-700 dark:text-orange-400">{summary.negotiation.maximum_purchase_price.toFixed(0)} €</p>
            </div>
            <div className="rounded-lg bg-red-50 p-3 dark:bg-red-900/20">
              <p className="text-sm text-secondary-500 dark:text-secondary-400">Walk-away price</p>
              <p className="mt-1 text-lg font-bold text-red-700 dark:text-red-400">{summary.negotiation.walk_away_price.toFixed(0)} €</p>
            </div>
          </div>

          <div className="mt-4 grid grid-cols-2 gap-4 sm:grid-cols-4">
            <div className="rounded-lg bg-gray-50 dark:bg-secondary-800 p-3">
              <p className="text-sm text-secondary-500 dark:text-secondary-400">Beneficio estimado</p>
              <p className={`mt-1 text-lg font-bold ${summary.negotiation.expected_profit >= 0 ? 'text-green-700 dark:text-green-400' : 'text-red-700 dark:text-red-400'}`}>
                {summary.negotiation.expected_profit.toFixed(0)} €
              </p>
            </div>
            <div className="rounded-lg bg-gray-50 dark:bg-secondary-800 p-3">
              <p className="text-sm text-secondary-500 dark:text-secondary-400">ROI estimado</p>
              <p className="mt-1 text-lg font-bold text-secondary-900 dark:text-secondary-100">{summary.negotiation.expected_roi.toFixed(1)}%</p>
            </div>
            <div className="rounded-lg bg-gray-50 dark:bg-secondary-800 p-3">
              <p className="text-sm text-secondary-500 dark:text-secondary-400">Apalancamiento</p>
              <p className="mt-1 text-lg font-bold text-secondary-900 dark:text-secondary-100">{summary.negotiation.leverage_score.toFixed(0)}/100</p>
            </div>
            <div className="rounded-lg bg-gray-50 dark:bg-secondary-800 p-3">
              <p className="text-sm text-secondary-500 dark:text-secondary-400">Descuento necesario</p>
              <p className="mt-1 text-lg font-bold text-secondary-900 dark:text-secondary-100">{summary.negotiation.discount_needed.toFixed(1)}%</p>
            </div>
          </div>

          <div className="mt-4">
            <p className="text-sm text-secondary-500 dark:text-secondary-400">Recomendación</p>
            <p className={`mt-1 inline-block rounded-full px-3 py-1 text-sm font-bold ${
              summary.negotiation.recommendation === 'BUY' ? 'bg-green-100 text-green-800 dark:bg-green-900/30 dark:text-green-300' :
              summary.negotiation.recommendation === 'NEGOTIATE' ? 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900/30 dark:text-yellow-300' :
              'bg-red-100 text-red-800 dark:bg-red-900/30 dark:text-red-300'
            }`}>
              {summary.negotiation.recommendation === 'BUY' ? 'COMPRAR' :
               summary.negotiation.recommendation === 'NEGOTIATE' ? 'NEGOCIAR' :
               'ABANDONAR'}
            </p>
          </div>

          {summary.negotiation.negotiation_arguments.length > 0 && (
            <div className="mt-4">
              <p className="text-sm font-medium text-secondary-700 dark:text-secondary-300">Argumentos principales</p>
              <ul className="mt-2 space-y-1">
                {summary.negotiation.negotiation_arguments.slice(0, 5).map((arg, i) => (
                  <li key={i} className="rounded-md bg-gray-50 dark:bg-secondary-800 p-2 text-sm text-secondary-700 dark:text-secondary-300">
                    <span className="font-medium text-secondary-900 dark:text-secondary-100">{arg.argument}</span>
                    <span className="ml-2 text-blue-600 dark:text-blue-400">({arg.economic_impact.toFixed(0)} €)</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {summary.negotiation.negotiation_script.opening && (
            <div className="mt-4">
              <p className="text-sm font-medium text-secondary-700 dark:text-secondary-300">Guión de negociación</p>
              <button
                type="button"
                onClick={() => void copyInPersonScript()}
                className="mt-2 rounded-md bg-primary-600 px-3 py-2 text-sm font-medium text-white hover:bg-primary-700"
              >
                {scriptCopied ? "Guion copiado" : "Copiar guion presencial"}
              </button>
              {copyError && <p role="alert" className="mt-1 text-xs text-red-700">No se pudo copiar el guion; revisa permisos del navegador.</p>}
              <details className="mt-2">
                <summary className="cursor-pointer text-sm text-blue-600 hover:text-blue-800 dark:text-blue-400 dark:hover:text-blue-300">Ver guión completo</summary>
                <div className="mt-2 space-y-2 rounded-md bg-gray-50 dark:bg-secondary-800 p-3 text-sm text-secondary-700 dark:text-secondary-300">
                  <p><span className="font-medium">Apertura:</span> {summary.negotiation.negotiation_script.opening}</p>
                  {summary.negotiation.negotiation_script.defect_based_points.length > 0 && (
                    <div>
                      <p className="font-medium">Puntos por defectos:</p>
                      <ul className="ml-4 list-disc">
                        {summary.negotiation.negotiation_script.defect_based_points.map((point, i) => (
                          <li key={i}>{point}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  <p className="mt-3 rounded-md border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900 dark:border-amber-700 dark:bg-amber-950/30 dark:text-amber-200">
                    La inspección visual no sustituye una revisión mecánica, diagnóstico OBD ni comprobación independiente del VIN y la documentación.
                  </p>
                  {summary.negotiation.negotiation_script.market_based_points.length > 0 && (
                    <div>
                      <p className="font-medium">Puntos de mercado:</p>
                      <ul className="ml-4 list-disc">
                        {summary.negotiation.negotiation_script.market_based_points.map((point, i) => (
                          <li key={i}>{point}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  <p><span className="font-medium">Cierre:</span> {summary.negotiation.negotiation_script.closing}</p>
                </div>
              </details>
            </div>
          )}
        </div>
      )}

      {(onExport || onNewInspection) && (
        <div className="flex gap-3">
          {onExport && (
            <button
              onClick={onExport}
              className="rounded-md bg-primary-600 px-4 py-2 text-sm font-medium text-white hover:bg-primary-500"
            >
              Exportar resumen
            </button>
          )}
          {onNewInspection && (
            <button
              onClick={onNewInspection}
              className="rounded-md border border-gray-300 bg-white px-4 py-2 text-sm font-medium text-secondary-700 dark:text-secondary-300 hover:bg-gray-50 dark:border-secondary-600 dark:bg-secondary-800 dark:hover:bg-secondary-700"
            >
              Nueva inspección
            </button>
          )}
        </div>
      )}
    </div>
  );
}
