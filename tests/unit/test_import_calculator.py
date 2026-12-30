"""Tests del router POST /import-calculator y GET /import-calculator/profiles (Fase 3)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

from app.api.v1 import import_calculator as import_calculator_module
from app.dependencies.auth import get_current_user
from app.main import app
from app.models.user import User
from app.services.profit_analyzer import (
    MaxPurchasePriceResult,
    ProfitAnalysis,
    ProfitAnalyzer,
    ProfitRecommendation,
    RiskLevel,
)

client = TestClient(app)


def _make_analysis() -> ProfitAnalysis:
    cost_breakdown = SimpleNamespace(
        purchase_price=18000.0,
        transport_cost=1200.0,
        registration_cost=450.0,
        taxes=1800.0,
        inspection_cost=90.0,
        repair_estimate=540.0,
        commission_cost=720.0,
        miscellaneous_cost=480.0,
        total_cost=23280.0,
        _COMPONENTS=(
            ("purchase_price", "Precio de compra", "fixed"),
            ("transport_cost", "Transporte", "fixed"),
            ("registration_cost", "Matriculación", "fixed"),
            ("inspection_cost", "ITV / inspección", "fixed"),
            ("miscellaneous_cost", "Gestoría + otros", "fixed"),
            ("taxes", "Impuestos (sobre compra)", "variable"),
            ("commission_cost", "Comisión", "variable"),
            ("repair_estimate", "Reparaciones estimadas", "variable"),
        ),
    )

    def as_dict() -> dict[str, float]:
        return {
            "purchase_price": 18000.0,
            "transport_cost": 1200.0,
            "registration_cost": 450.0,
            "taxes": 1800.0,
            "inspection_cost": 90.0,
            "repair_estimate": 540.0,
            "commission_cost": 720.0,
            "miscellaneous_cost": 480.0,
            "total_cost": 23280.0,
        }

    cost_breakdown.as_dict = as_dict
    return ProfitAnalysis(
        purchase_price=18000.0,
        transport_cost=1200.0,
        registration_cost=450.0,
        taxes=1800.0,
        inspection_cost=90.0,
        repair_estimate=540.0,
        commission_cost=720.0,
        miscellaneous_cost=480.0,
        total_cost=23280.0,
        estimated_sale_price=24000.0,
        gross_profit=6000.0,
        net_profit=720.0,
        roi_percentage=3.09,
        profit_margin_percentage=3.0,
        risk_level=RiskLevel.MEDIUM,
        recommendation=ProfitRecommendation.CONSIDER,
        cost_breakdown=cost_breakdown,
        break_even_sale_price=22200.0,
        warnings=[],
    )


@pytest.fixture
def override_deps() -> None:
    current_user = User(id="user-1", email="test@example.com", hashed_password="x")

    async def _get_current_user() -> User:
        return current_user

    def _get_profit_analyzer() -> ProfitAnalyzer:
        analyzer = MagicMock(spec=ProfitAnalyzer)
        analyzer.analyze = MagicMock(return_value=_make_analysis())
        analyzer.calculate_max_purchase_price = MagicMock(
            return_value=MaxPurchasePriceResult(
                max_purchase_price=15000.0,
                binding_constraint="margin",
                effective_sale_price=24000.0,
                estimated_sale_price=24000.0,
                fixed_costs=2220.0,
                variable_rate=0.17,
                is_dealer=False,
            )
        )
        return analyzer

    app.dependency_overrides[get_current_user] = _get_current_user
    app.dependency_overrides[
        import_calculator_module.get_profit_analyzer
    ] = _get_profit_analyzer
    yield
    app.dependency_overrides.clear()


def test_import_calculator_returns_200(override_deps: None) -> None:
    response = client.post(
        "/api/v1/import-calculator",
        json={
            "purchase_price": 18000,
            "estimated_sale_price": 24000,
            "profile_name": "ES",
            "seller_type": "particular",
            "co2_gkm": 140,
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["profile_name"] == "ES"
    assert data["purchase_price"] == 18000.0
    assert data["estimated_sale_price"] == 24000.0
    assert data["total_cost"] == 23280.0
    assert data["net_profit"] == 720.0
    assert data["roi_percentage"] == 3.09
    assert data["compensates"] is True
    assert data["max_purchase_price"] == 15000.0
    assert data["max_purchase_price_binding_constraint"] == "margin"
    assert "cost_lines" in data
    assert isinstance(data["cost_lines"], list)


def test_import_calculator_profiles_returns_200() -> None:
    response = client.get("/api/v1/import-calculator/profiles")
    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, list)
    assert len(data) >= 1
    # Cada perfil debe tener los campos esperados
    profile = data[0]
    assert "name" in profile
    assert "aliases" in profile
    assert "destination_country" in profile
    assert "applies_iedmt" in profile


def test_import_calculator_invalid_price_returns_422(override_deps: None) -> None:
    response = client.post(
        "/api/v1/import-calculator",
        json={
            "purchase_price": 0,
            "estimated_sale_price": 24000,
            "profile_name": "ES",
        },
    )
    assert response.status_code == 422
