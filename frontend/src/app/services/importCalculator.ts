import { api } from "@/app/services/api/client";

export type ImportCalculatorRequest = {
  purchase_price: number;
  origin_country?: string; // "DE"
  destination_country?: string; // "ES"
  seller_type?: string; // "private" | "dealer"
  co2_gkm?: number;
  estimated_sale_price?: number;
  profile_name?: string; // "SPAIN" | "ES" | "PORTUGAL" | ...
  transport_cost?: number;
  registration_cost?: number;
  inspection_cost?: number;
  paperwork_cost?: number;
  miscellaneous_cost?: number;
};

export type CostLine = {
  key: string;
  label_es: string;
  amount: number;
};

export type ImportCalculatorResponse = {
  profile_name: string;
  origin_country: string;
  destination_country: string;
  purchase_price: number;
  total_cost: number;
  estimated_sale_price: number | null;
  net_profit: number | null;
  roi_percentage: number | null;
  profit_margin_percentage: number | null;
  risk_level: string;
  recommendation: string;
  recommendation_label_es: string;
  risk_label_es: string;
  break_even_sale_price: number;
  compensates: boolean;
  coherence_warnings: string[];
  cost_breakdown: Record<string, any>;
  cost_lines: CostLine[];
  max_purchase_price: number | null;
  max_purchase_price_binding_constraint: string | null;
};

export type ProfileInfo = {
  name: string;
  aliases: string[];
  destination_country: string;
  applies_iedmt: boolean;
  transport_cost: number;
  registration_cost: number;
  tax_rate: number;
};

export async function calculateImport(
  body: ImportCalculatorRequest
): Promise<ImportCalculatorResponse> {
  const { data } = await api.post<ImportCalculatorResponse>(
    "/import-calculator",
    body
  );
  return data;
}

export async function listProfiles(): Promise<ProfileInfo[]> {
  const { data } = await api.get<ProfileInfo[]>("/import-calculator/profiles");
  return data;
}

const eur = (n?: number | null) =>
  n == null
    ? "—"
    : new Intl.NumberFormat("es-ES", {
        style: "currency",
        currency: "EUR",
        maximumFractionDigits: 0,
      }).format(n);

const pct = (n?: number | null) =>
  n == null ? "—" : `${Number(n).toFixed(2)} %`;

export { eur, pct };
