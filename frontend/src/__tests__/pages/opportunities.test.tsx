import React from "react";
import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";

vi.mock("@/app/services/global-ranking", () => ({
  globalRankingService: {
    list: vi.fn(),
    getById: vi.fn(),
    matches: vi.fn(),
    fetchImageBlobUrl: vi.fn(),
  },
}));

import OpportunitiesPage from "@/app/(app)/opportunities/page";
import { globalRankingService } from "@/app/services/global-ranking";

function renderWithQuery(ui: React.ReactElement) {
  const client = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  });
  return render(<QueryClientProvider client={client}>{ui}</QueryClientProvider>);
}

const sampleRanking = {
  total: 1,
  comparison_scope: "filtered" as const,
  compatibility_criteria_applied: ["budget", "fuel"],
  best_automatic: null,
  best_automatic_compatible: null,
  results: [
    {
      id: "cand-1",
      origin: "manual" as const,
      source: "coches_net",
      brand: "BMW",
      model: "320d",
      year: 2020,
      mileage: 95000,
      price: 18500,
      net_profit: 3800,
      roi: 16.5,
      risk_adjusted_profit: 3200,
      confidence: 92,
      extraction_status: "ANALYZED",
      comparison_to_best_automatic_compatible: {
        compatible_found: false,
        comparison_scope: "filtered" as const,
        compatibility_criteria_applied: ["budget", "fuel"],
        risk_adjusted_profit_difference: null,
        net_profit_difference: null,
        roi_difference: null,
        better_than_compatible_automatic: false,
        incompatible_reason: "Ningún candidato automático cumple la compatibilidad.",
      },
    },
  ],
};

describe("OpportunitiesPage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.mocked(globalRankingService.matches).mockResolvedValue({ candidate_id: "cand-1", matches: [] });
    vi.mocked(globalRankingService.fetchImageBlobUrl).mockResolvedValue("blob:http://localhost/fake-img");
  });

  it("aligns top metric with risk_adjusted_profit and does not mark superiority without compatible automatic", async () => {
    vi.mocked(globalRankingService.list).mockResolvedValue(sampleRanking);

    renderWithQuery(<OpportunitiesPage />);

    expect(await screen.findByText("Sin comparable compatible")).toBeInTheDocument();
    expect(screen.getByText("Mejor riesgo ajustado")).toBeInTheDocument();
    expect(screen.getAllByText(/3200|3\.200/).length).toBeGreaterThan(0);
    expect(screen.getByTestId("comparison-scope-badge")).toHaveTextContent(
      "Comparación compatible activa (budget, fuel)",
    );
  });

  it("loads full candidate detail by id (photos, field evidence, scenarios, risk) instead of using only ranking row", async () => {
    vi.mocked(globalRankingService.list).mockResolvedValue(sampleRanking);
    vi.mocked(globalRankingService.getById).mockResolvedValue({
      id: "cand-1",
      session_id: "sess-1",
      source: "coches_net",
      original_url: "https://example.com/bmw-320d",
      extraction_status: "ANALYZED",
      deduplication_status: "UNRESOLVED",
      created_at: "2026-12-29T10:00:00Z",
      updated_at: "2026-12-29T10:05:00Z",
      images: [
        {
          id: "img-1",
          sha256: "abc",
          upload_order: 0,
          storage_path: "/tmp/img1.bin",
          url: "/manual-candidates/cand-1/images/img-1",
        },
      ],
      extracted: {
        brand: { value: "BMW", status: "verified", confidence: 0.95, basis: "Título del anuncio" },
        model: { value: "320d", status: "extracted", confidence: 0.9, basis: "OCR ficha" },
        price: { value: 18500, status: "verified", confidence: 0.98, basis: "Precio publicado" },
      },
      economics: {
        risk_adjusted_profit: 3200,
        net_profit: 3800,
        roi: 16.5,
        purchase_price: 18500,
        total_cost: 23000,
        estimated_sale_price: 26800,
        risk_level: "LOW",
        recommendation: "BUY",
        cost_breakdown: {
          components: [{ key: "transport_cost", label: "Transporte", kind: "fixed", amount: 1200 }],
        },
        scenarios: [
          { label: "pessimistic", sale_price: 25000, net_profit: 2000, roi_percentage: 8.7 },
          { label: "base", sale_price: 26800, net_profit: 3800, roi_percentage: 16.5 },
        ],
      },
      comparison_to_best_automatic_compatible: sampleRanking.results[0].comparison_to_best_automatic_compatible,
    });

    renderWithQuery(<OpportunitiesPage />);
    fireEvent.click(await screen.findByText("Detalle"));

    await waitFor(() => {
      expect(globalRankingService.getById).toHaveBeenCalledWith("cand-1", expect.any(Object));
    });

    expect(await screen.findByText("Abrir anuncio original")).toBeInTheDocument();
    expect(screen.getByText(/Título del anuncio/)).toBeInTheDocument();
    expect(screen.getByText("Pesimista")).toBeInTheDocument();
    expect(screen.getByText("Transporte")).toBeInTheDocument();
    expect(screen.getByAltText("Foto 1 del candidato")).toBeInTheDocument();
  });

  it("shows loading, error, and incomplete candidate states explicitly", async () => {
    vi.mocked(globalRankingService.list).mockResolvedValue(sampleRanking);
    let rejectDetail!: (err: Error) => void;
    vi.mocked(globalRankingService.getById).mockImplementationOnce(
      () =>
        new Promise((_, reject) => {
          rejectDetail = reject;
        }),
    );

    renderWithQuery(<OpportunitiesPage />);
    fireEvent.click(await screen.findByText("Detalle"));

    expect(await screen.findByText("Cargando detalle completo del candidato…")).toBeInTheDocument();

    rejectDetail(new Error("Network error"));
    expect(await screen.findByText("No se pudo cargar el detalle completo del candidato.")).toBeInTheDocument();

    vi.mocked(globalRankingService.getById).mockResolvedValueOnce({
      id: "cand-1",
      session_id: "sess-1",
      source: "coches_net",
      original_url: null,
      extraction_status: "INCOMPLETE",
      deduplication_status: "UNRESOLVED",
      created_at: "2026-12-29T10:00:00Z",
      updated_at: "2026-12-29T10:05:00Z",
      images: [],
      extracted: {
        brand: { value: null, status: "unavailable", confidence: 0, basis: "No disponible" },
        model: { value: null, status: "unavailable", confidence: 0, basis: "No disponible" },
        price: { value: null, status: "unavailable", confidence: 0, basis: "No disponible" },
      },
      economics: {},
    });

    fireEvent.click(screen.getByText("Reintentar"));
    expect(
      await screen.findByText(/Candidato incompleto: faltan datos esenciales/),
    ).toBeInTheDocument();
    expect(screen.getByText("Sin fotografías almacenadas.")).toBeInTheDocument();
  });
});
