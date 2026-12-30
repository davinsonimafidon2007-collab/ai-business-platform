import { api } from "@/app/services/api/client";

export type ManualCandidateField = {
  value: any;
  status: "extracted" | "unavailable";
  confidence: number;
  source: string;
  evidence: string;
};

export type ManualCandidate = {
  id: string;
  session_id: string;
  source: string;
  original_url: string | null;
  extraction_status: string;
  deduplication_status: string;
  extracted: Record<string, ManualCandidateField>;
  economics: Record<string, any>;
  images: Array<{
    id: string;
    sha256: string;
    upload_order: number;
    storage_path: string;
    url: string;
  }>;
  created_at: string;
  updated_at: string;
};

export type CandidateCreate = {
  session_id: string;
  source?: string;
  original_url?: string;
};

export type TextExtractRequest = {
  text: string;
};

export type ExtractTextResponse = {
  candidate: ManualCandidate;
  provider: string;
  status: string;
};

export type AnalyzeResponse = {
  candidate: ManualCandidate;
  status: string;
  analysis: Record<string, any>;
  missing_fields?: string[];
};

export type GlobalRankingItem = {
  id: string;
  origin: "manual" | "automatic";
  source: string;
  brand: string | null;
  model: string | null;
  version: string | null;
  year: number | null;
  mileage: number | null;
  price: number | null;
  fuel_type: string | null;
  transmission: string | null;
  risk_adjusted_profit: number | null;
  net_profit: number | null;
  roi: number | null;
  confidence: number | null;
  extraction_status: string;
};

export async function createCandidate(
  body: CandidateCreate
): Promise<ManualCandidate> {
  const { data } = await api.post<ManualCandidate>("/manual-candidates", body);
  return data;
}

export async function getCandidate(
  candidateId: string
): Promise<ManualCandidate> {
  const { data } = await api.get<ManualCandidate>(
    `/manual-candidates/${candidateId}`
  );
  return data;
}

export async function extractCandidateText(
  candidateId: string,
  body: TextExtractRequest
): Promise<ExtractTextResponse> {
  const { data } = await api.post<ExtractTextResponse>(
    `/manual-candidates/${candidateId}/extract-text`,
    body
  );
  return data;
}

export async function analyzeCandidate(
  candidateId: string
): Promise<AnalyzeResponse> {
  const { data } = await api.post<AnalyzeResponse>(
    `/manual-candidates/${candidateId}/analyze`,
    {}
  );
  return data;
}

export async function getGlobalRanking(): Promise<{
  results: GlobalRankingItem[];
  total: number;
}> {
  const { data } = await api.get<{
    results: GlobalRankingItem[];
    total: number;
  }>("/manual-candidates/global-ranking");
  return data;
}

export async function createSession(sessionId?: string): Promise<{
  session_id: string;
  mode: string;
}> {
  const { data } = await api.post<{ session_id: string; mode: string }>(
    "/manual-candidates/sessions",
    { session_id: sessionId }
  );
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
