"""Adapters from manual extraction data to the existing search pipeline."""
from __future__ import annotations

from typing import Any

from app.providers.dto import VehicleSearchResult


def _value(data: dict[str, Any], key: str) -> Any:
    item = data.get(key) or {}
    return item.get("value") if isinstance(item, dict) else item


def to_vehicle_search_result(candidate: Any) -> VehicleSearchResult:
    data = candidate.extracted or {}
    return VehicleSearchResult(
        source="manual",
        external_id=f"manual:{candidate.id}",
        url=candidate.original_url,
        brand=_value(data, "brand"), model=_value(data, "model"), version=_value(data, "version"),
        year=_value(data, "year"), mileage=_value(data, "mileage"), price=_value(data, "price"),
        fuel_type=_value(data, "fuel"), transmission=_value(data, "transmission"),
        power_hp=_value(data, "power"), displacement_cc=_value(data, "engine_capacity"),
        location=_value(data, "location"), seller_type=_value(data, "seller_type"),
        equipment=_value(data, "equipment") or [], description=_value(data, "declared_defects"),
        raw_data={"manual_candidate_id": candidate.id, "field_provenance": data},
    )


def missing_economic_fields(vehicle: VehicleSearchResult) -> list[str]:
    missing = []
    for field in ("brand", "model", "price"):
        if getattr(vehicle, field, None) in (None, ""):
            missing.append(field)
    return missing
