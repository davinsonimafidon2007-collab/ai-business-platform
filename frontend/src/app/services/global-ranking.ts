import { api } from "./api/client";

export interface CompatibleComparison {
  compatible_found: boolean;
  comparison_scope: "filtered" | "global_unfiltered";
  compatibility_criteria_applied: string[];
  risk_adjusted_profit_difference: number | null;
  net_profit_difference: number | null;
  roi_difference: number | null;
  profit_difference?: number | null;
  better_than_compatible_automatic: boolean;
  incompatible_reason: string | null;
}

export interface GlobalCandidate {
  id: string;
  origin: "manual" | "automatic";
  source?: string;
  url?: string | null;
  brand?: string | null;
  model?: string | null;
  version?: string | null;
  year?: number | null;
  mileage?: number | null;
  price?: number | null;
  fuel_type?: string | null;
  transmission?: string | null;
  max_purchase_price?: number | null;
  total_cost?: number | null;
  estimated_sale_price?: number | null;
  net_profit?: number | null;
  roi?: number | null;
  risk_adjusted_profit?: number | null;
  confidence?: number | null;
  extraction_status?: string | null;
  best_automatic_compatible?: GlobalCandidate | null;
  compatibility_criteria_applied?: string[];
  comparison_scope?: "filtered" | "global_unfiltered";
  comparison_to_best_automatic_compatible?: CompatibleComparison;
  comparison_to_best_automatic?: {
    profit_difference: number;
    roi_difference: number;
    better_than_best_automatic: boolean;
  };
}

export interface GlobalRankingResponse {
  results: GlobalCandidate[];
  best_automatic?: GlobalCandidate | null;
  best_automatic_compatible?: GlobalCandidate | null;
  compatibility_criteria_applied?: string[];
  comparison_scope?: "filtered" | "global_unfiltered";
  total: number;
}

export interface ExtractedField {
  value: unknown;
  status: string;
  confidence: number;
  basis?: string | null;
  evidence?: string | null;
  source?: string | null;
}

export interface ManualCandidateImageRef {
  id: string;
  sha256: string;
  upload_order: number;
  storage_path: string;
  url?: string;
}

export interface CostBreakdownComponent {
  key: string;
  label: string;
  kind: string;
  amount: number;
}

export interface ManualCandidateEconomics {
  source?: string;
  risk_adjusted_profit?: number | null;
  net_profit?: number | null;
  roi?: number | null;
  profit_margin_percentage?: number | null;
  purchase_price?: number | null;
  total_cost?: number | null;
  estimated_sale_price?: number | null;
  gross_profit?: number | null;
  break_even_sale_price?: number | null;
  target_sale_price?: number | null;
  sale_price_source?: string | null;
  risk_level?: string | null;
  recommendation?: string | null;
  warnings?: string[];
  coherence_warnings?: string[];
  cost_breakdown?: {
    purchase_price?: number | null;
    transport_cost?: number | null;
    registration_cost?: number | null;
    taxes?: number | null;
    inspection_cost?: number | null;
    repair_estimate?: number | null;
    commission_cost?: number | null;
    miscellaneous_cost?: number | null;
    total_fixed_costs?: number | null;
    total_variable_costs?: number | null;
    total_cost?: number | null;
    components?: CostBreakdownComponent[];
  } | null;
  scenarios?: Array<{
    label: string;
    sale_price: number | null;
    net_profit: number | null;
    roi_percentage: number | null;
  }>;
}

export interface ManualCandidateDetail {
  id: string;
  session_id: string;
  source: string;
  original_url: string | null;
  extraction_status: string;
  deduplication_status: string;
  extracted: Record<string, ExtractedField>;
  economics: ManualCandidateEconomics;
  images: ManualCandidateImageRef[];
  created_at: string;
  updated_at: string;
  best_automatic_compatible?: GlobalCandidate | null;
  compatibility_criteria_applied?: string[];
  comparison_scope?: "filtered" | "global_unfiltered";
  comparison_to_best_automatic_compatible?: CompatibleComparison;
}

export interface CandidateMatch {
  automatic_id: string;
  classification: string;
  score: number;
  reasons: string[];
  compatible?: boolean;
  compatibility_criteria_applied?: string[];
  incompatible_reasons?: string[];
}

export interface CompatibilityFilters {
  max_purchase_price?: number;
  fuel_type?: string;
  transmission?: string;
  max_age_years?: number;
  max_mileage?: number;
}

function cleanParams(filters?: CompatibilityFilters): Record<string, string | number> | undefined {
  if (!filters) return undefined;
  const params: Record<string, string | number> = {};
  if (filters.max_purchase_price != null && !Number.isNaN(filters.max_purchase_price)) {
    params.max_purchase_price = filters.max_purchase_price;
  }
  if (filters.fuel_type) params.fuel_type = filters.fuel_type;
  if (filters.transmission) params.transmission = filters.transmission;
  if (filters.max_age_years != null && !Number.isNaN(filters.max_age_years)) {
    params.max_age_years = filters.max_age_years;
  }
  if (filters.max_mileage != null && !Number.isNaN(filters.max_mileage)) {
    params.max_mileage = filters.max_mileage;
  }
  return Object.keys(params).length > 0 ? params : undefined;
}

export const globalRankingService = {
  async list(filters?: CompatibilityFilters): Promise<GlobalRankingResponse> {
    const params = cleanParams(filters);
    const { data } = await api.get<GlobalRankingResponse>(
      "/manual-candidates/global-ranking",
      params ? { params } : undefined,
    );
    return data;
  },
  async getById(id: string, filters?: CompatibilityFilters): Promise<ManualCandidateDetail> {
    const params = cleanParams(filters);
    const { data } = await api.get<ManualCandidateDetail>(
      `/manual-candidates/${id}`,
      params ? { params } : undefined,
    );
    return data;
  },
  async matches(
    id: string,
    filters?: CompatibilityFilters,
  ): Promise<{ candidate_id?: string; matches: CandidateMatch[] }> {
    const params = cleanParams(filters);
    const { data } = await api.get<{ candidate_id?: string; matches: CandidateMatch[] }>(
      `/manual-candidates/${id}/matches`,
      params ? { params } : undefined,
    );
    return data;
  },
  async fetchImageBlobUrl(url: string): Promise<string> {
    const { data } = await api.get<Blob>(url, { responseType: "blob" });
    return URL.createObjectURL(data);
  },
};
