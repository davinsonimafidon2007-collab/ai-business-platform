import { api } from "./api/client";

export interface GlobalCandidate {
  id: string;
  origin: "manual" | "automatic";
  source?: string;
  brand?: string;
  model?: string;
  version?: string;
  year?: number;
  mileage?: number;
  price?: number;
  max_purchase_price?: number;
  total_cost?: number;
  estimated_sale_price?: number;
  net_profit?: number;
  roi?: number;
  risk_adjusted_profit?: number;
  confidence?: number;
  extraction_status?: string;
  comparison_to_best_automatic?: { profit_difference: number; roi_difference: number; better_than_best_automatic: boolean };
}
export interface GlobalRankingResponse { results: GlobalCandidate[]; best_automatic?: GlobalCandidate | null; total: number; }

export const globalRankingService = {
  async list(): Promise<GlobalRankingResponse> {
    const { data } = await api.get<GlobalRankingResponse>("/manual-candidates/global-ranking");
    return data;
  },
  async matches(id: string): Promise<{ matches: Array<{ classification: string; score: number; reasons: string[]; automatic_id: string }> }> {
    const { data } = await api.get(`/manual-candidates/${id}/matches`);
    return data;
  },
};
