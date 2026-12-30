import { ImportCalculatorPanel } from "@/app/features/import-calculator/ImportCalculatorPanel";

export default function ImportCalculatorPage() {
  return (
    <div className="max-w-4xl mx-auto py-6 px-4 sm:px-6 lg:px-8">
      <h1 className="text-2xl font-bold text-secondary-900 dark:text-secondary-100 mb-2">
        Calculadora de importación DE → ES
      </h1>
      <p className="text-secondary-500 dark:text-secondary-400 mb-6">
        Calcula el coste total, el beneficio neto y el ROI de importar un
        vehículo de Alemania a España. Introduce los datos a mano y obtén el
        desglose de costes y si la operación compensa. Los valores son
        estimaciones, no asesoramiento fiscal.
      </p>
      <ImportCalculatorPanel />
    </div>
  );
}
