"""Tests de compatibilidad y contratos HTTP para candidatos manuales y ranking global."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

from fastapi.testclient import TestClient

from app.api.v1 import manual_candidates as mc_module
from app.database import get_db_session
from app.dependencies.auth import get_current_user
from app.main import app
from app.models.manual_candidate import ManualCandidate, ManualCandidateImage
from app.services.global_candidate_ranking import (
    CompatibilityContext,
    check_automatic_compatibility,
    select_best_automatic_compatible,
)

client = TestClient(app)


def test_compatibility_accepts_matching_candidate():
    ctx = CompatibilityContext(
        max_purchase_price=25000,
        fuel_type="diesel",
        transmission="automatic",
        min_year=2020,
        max_mileage=120000,
    )
    auto = {
        "price": 22000,
        "fuel_type": "Diésel",
        "transmission": "Automático",
        "year": 2021,
        "mileage": 85000,
    }
    ok, criteria, failures = check_automatic_compatibility(auto, context=ctx)
    assert ok is True
    assert set(criteria) == {"budget", "fuel", "transmission", "year", "mileage"}
    assert failures == []


def test_compatibility_rejects_over_budget():
    ctx = CompatibilityContext(max_purchase_price=20000)
    auto = {"price": 23500, "fuel_type": "diesel"}
    ok, criteria, failures = check_automatic_compatibility(auto, context=ctx)
    assert ok is False
    assert "budget" in criteria
    assert any("presupuesto" in f for f in failures)


def test_compatibility_rejects_fuel_mismatch():
    ctx = CompatibilityContext(fuel_type="diesel")
    auto = {"price": 18000, "fuel_type": "gasolina"}
    ok, criteria, failures = check_automatic_compatibility(auto, context=ctx)
    assert ok is False
    assert "fuel" in criteria
    assert any("combustible" in f for f in failures)


def test_select_best_automatic_compatible_without_filters_marks_global_unfiltered():
    manual = {"risk_adjusted_profit": 3500, "net_profit": 4000, "roi": 18.0}
    automatics = [
        {"id": "a1", "risk_adjusted_profit": 2800, "net_profit": 3100, "roi": 15.0, "price": 19000}
    ]
    res = select_best_automatic_compatible(manual, automatics, context=CompatibilityContext())
    assert res["comparison_scope"] == "global_unfiltered"
    assert res["compatibility_criteria_applied"] == []
    assert res["best_automatic_compatible"]["id"] == "a1"
    comp = res["comparison_to_best_automatic_compatible"]
    assert comp["compatible_found"] is True
    assert comp["better_than_compatible_automatic"] is True
    assert comp["risk_adjusted_profit_difference"] == 700.0


def test_select_best_automatic_compatible_without_automatics_never_claims_superiority():
    manual = {"risk_adjusted_profit": 3500, "net_profit": 4000, "roi": 18.0}
    res = select_best_automatic_compatible(manual, [], context=CompatibilityContext(max_purchase_price=20000))
    assert res["best_automatic_compatible"] is None
    comp = res["comparison_to_best_automatic_compatible"]
    assert comp["compatible_found"] is False
    assert comp["better_than_compatible_automatic"] is False
    assert comp["incompatible_reason"]


def test_select_best_automatic_compatible_rejects_superiority_when_all_automatics_incompatible():
    manual = {"risk_adjusted_profit": 3500, "net_profit": 4000, "roi": 18.0, "fuel_type": "diesel"}
    automatics = [
        {"id": "a1", "risk_adjusted_profit": 1000, "net_profit": 1200, "roi": 6.0, "price": 30000, "fuel_type": "gasoline"}
    ]
    res = select_best_automatic_compatible(
        manual,
        automatics,
        context=CompatibilityContext(max_purchase_price=20000),
    )
    assert res["best_automatic_compatible"] is None
    comp = res["comparison_to_best_automatic_compatible"]
    assert comp["compatible_found"] is False
    assert comp["better_than_compatible_automatic"] is False
    assert "Ningún candidato automático" in comp["incompatible_reason"]


def test_http_global_ranking_and_candidate_detail_contracts(monkeypatch):
    user = SimpleNamespace(id="user-1", email="u@example.com")
    candidate = ManualCandidate(
        id="cand-1",
        user_id="user-1",
        session_id="sess-1",
        source="coches_net",
        original_url="https://example.com/car-1",
        extraction_status="ANALYZED",
        deduplication_status="UNRESOLVED",
        created_at=datetime.now(UTC),
        updated_at=datetime.now(UTC),
    )
    candidate.extracted = {
        "brand": {"value": "BMW", "status": "verified", "confidence": 0.95, "basis": "Título del anuncio"},
        "model": {"value": "320d", "status": "extracted", "confidence": 0.9, "basis": "OCR ficha"},
        "price": {"value": 18500, "status": "verified", "confidence": 0.98, "basis": "Precio publicado"},
        "fuel": {"value": "diesel", "status": "extracted", "confidence": 0.9, "basis": "Ficha técnica"},
    }
    candidate._economics_json = json.dumps({
        "source": "manual",
        "risk_adjusted_profit": 3200.0,
        "net_profit": 3800.0,
        "roi": 16.5,
        "purchase_price": 18500.0,
        "total_cost": 23000.0,
        "estimated_sale_price": 26800.0,
        "risk_level": "LOW",
        "recommendation": "BUY",
        "scenarios": [
            {"label": "pessimistic", "sale_price": 25000.0, "net_profit": 2000.0, "roi_percentage": 8.7},
            {"label": "base", "sale_price": 26800.0, "net_profit": 3800.0, "roi_percentage": 16.5},
            {"label": "optimistic", "sale_price": 28500.0, "net_profit": 5500.0, "roi_percentage": 23.9},
        ],
    })
    candidate.images = [
        ManualCandidateImage(
            id="img-1",
            candidate_id="cand-1",
            storage_path="/tmp/fake/img1.bin",
            sha256="abc123",
            upload_order=0,
            created_at=datetime.now(UTC),
        )
    ]

    # Automático incompatible por presupuesto (28000 > 20000) y combustible (gasoline != diesel)
    incompatible_auto_link = SimpleNamespace(
        vehicle_id="auto-1",
        result_json=json.dumps({
            "vehicle": {
                "source": "autoscout24",
                "url": "https://autoscout24.de/1",
                "brand": "Audi",
                "model": "A4",
                "year": 2021,
                "mileage": 60000,
                "price": 28000,
                "fuel_type": "gasoline",
                "transmission": "automatic",
            },
            "profit_analysis": {"net_profit": 1500.0, "roi_percentage": 5.0},
            "risk_adjusted_profit": 1200.0,
            "market_estimation": {"confidence": 80.0},
        }),
    )

    fake_scalars = MagicMock()
    fake_scalars.all.return_value = [candidate]
    fake_exec_result = MagicMock()
    fake_exec_result.scalars.return_value = fake_scalars
    fake_exec_result.scalar_one_or_none.return_value = candidate

    fake_session = AsyncMock()
    fake_session.execute = AsyncMock(return_value=fake_exec_result)

    class FakeOrderRepo:
        def __init__(self, _session):
            pass

        async def list_by_user(self, _user_id, skip=0, limit=500):
            return [SimpleNamespace(id="ord-1", max_purchase_price=20000.0)]

        async def list_order_vehicles(self, _order_id, limit=500):
            return [incompatible_auto_link]

    monkeypatch.setattr(mc_module, "SearchOrderRepository", FakeOrderRepo)

    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_db_session] = lambda: fake_session
    try:
        res_ranking = client.get("/api/v1/manual-candidates/global-ranking?max_purchase_price=20000")
        assert res_ranking.status_code == 200
        data = res_ranking.json()
        assert data["comparison_scope"] == "filtered"
        assert "budget" in data["compatibility_criteria_applied"]
        assert data["best_automatic"]["id"] == "auto-1"
        assert data["best_automatic_compatible"] is None

        manual_row = next(item for item in data["results"] if item["origin"] == "manual")
        comp = manual_row["comparison_to_best_automatic_compatible"]
        assert comp["compatible_found"] is False
        assert comp["better_than_compatible_automatic"] is False
        assert comp["incompatible_reason"]

        res_detail = client.get("/api/v1/manual-candidates/cand-1?max_purchase_price=20000")
        assert res_detail.status_code == 200
        detail = res_detail.json()
        assert detail["id"] == "cand-1"
        assert detail["images"][0]["url"] == "/manual-candidates/cand-1/images/img-1"
        assert len(detail["economics"]["scenarios"]) == 3
        assert detail["comparison_to_best_automatic_compatible"]["better_than_compatible_automatic"] is False
    finally:
        app.dependency_overrides.clear()
