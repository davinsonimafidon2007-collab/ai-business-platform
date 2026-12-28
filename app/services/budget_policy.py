"""Presupuesto operativo para búsquedas de importación."""

from __future__ import annotations

from dataclasses import dataclass

from app.config.import_costs import get_profile, resolve_profile_name


@dataclass(frozen=True)
class BudgetPlan:
    total_budget: float
    reserve_amount: float
    fixed_costs: float
    variable_rate: float
    max_purchase_price: float


def build_budget_plan(total_budget: float, *, profile_name: str = "SPAIN", reserve_amount: float | None = None, reserve_percentage: float = 0.15) -> BudgetPlan:
    if total_budget <= 0:
        raise ValueError("total_budget debe ser mayor que cero")
    if reserve_amount is not None and reserve_amount < 0:
        raise ValueError("reserve_amount no puede ser negativo")
    if not 0 <= reserve_percentage <= 1:
        raise ValueError("reserve_percentage debe estar entre 0 y 1")
    profile = get_profile(resolve_profile_name(profile_name))
    reserve = float(reserve_amount) if reserve_amount is not None else total_budget * reserve_percentage
    fixed = sum((profile.transport_cost, profile.registration_cost, profile.inspection_cost, profile.paperwork_cost, profile.miscellaneous_cost))
    variable_rate = profile.tax_rate + profile.commission_rate + profile.repair_estimate_rate
    available = max(0.0, total_budget - reserve - fixed)
    return BudgetPlan(round(total_budget, 2), round(reserve, 2), round(fixed, 2), variable_rate, round(available / (1 + variable_rate), 2))


def risk_adjusted_profit(net_profit: float, confidence: float, risk: object) -> float:
    risk_value = getattr(risk, "value", risk)
    risk_factor = {"LOW": 1.0, "MEDIUM": 0.75, "HIGH": 0.4}.get(str(risk_value or "UNKNOWN").upper(), 0.6)
    confidence_factor = max(0.0, min(1.0, float(confidence or 0.0) / 100.0))
    return round(float(net_profit or 0.0) * confidence_factor * risk_factor, 2)
