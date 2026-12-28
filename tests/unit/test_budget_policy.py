from app.services.budget_policy import build_budget_plan, risk_adjusted_profit


def test_budget_plan_reserves_fixed_amount_before_purchase():
    plan = build_budget_plan(15_000, reserve_amount=2_500, profile_name="SPAIN")
    assert plan.reserve_amount == 2_500
    assert plan.fixed_costs > 0
    assert plan.max_purchase_price < 12_500


def test_budget_plan_percentage_is_editable():
    low = build_budget_plan(15_000, reserve_percentage=0.10)
    high = build_budget_plan(15_000, reserve_percentage=0.25)
    assert low.max_purchase_price > high.max_purchase_price


def test_risk_adjusted_profit_penalizes_risk_and_low_confidence():
    low_risk = risk_adjusted_profit(3_000, 90, "LOW")
    high_risk = risk_adjusted_profit(3_000, 90, "HIGH")
    low_confidence = risk_adjusted_profit(3_000, 40, "LOW")
    assert low_risk > high_risk
    assert low_risk > low_confidence
