"""Global ranking, compatibility filtering, and conservative manual/automatic deduplication."""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlsplit, urlunsplit


def normalize_url(value: str | None) -> str | None:
    if not value:
        return None
    parts = urlsplit(value.strip())
    if not parts.netloc:
        return value.strip().rstrip("/").lower()
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path.rstrip("/"), "", ""))


def _norm(value: Any) -> str | None:
    if value in (None, ""):
        return None
    return re.sub(r"[^a-z0-9]", "", str(value).lower())


_FUEL_ALIASES = {
    "diesel": "diesel",
    "diésel": "diesel",
    "gasoil": "diesel",
    "gasóleo": "diesel",
    "gasoleo": "diesel",
    "tdi": "diesel",
    "gasolina": "gasoline",
    "gasoline": "gasoline",
    "petrol": "gasoline",
    "benzin": "gasoline",
    "híbrido": "hybrid",
    "hibrido": "hybrid",
    "hybrid": "hybrid",
    "phev": "hybrid",
    "hev": "hybrid",
    "mhev": "hybrid",
    "eléctrico": "electric",
    "electrico": "electric",
    "electric": "electric",
    "ev": "electric",
    "bev": "electric",
    "glp": "gas",
    "lpg": "gas",
    "gnc": "gas",
    "cng": "gas",
}

_TRANSMISSION_ALIASES = {
    "manual": "manual",
    "schaltgetriebe": "manual",
    "m": "manual",
    "automático": "automatic",
    "automatico": "automatic",
    "automatic": "automatic",
    "auto": "automatic",
    "automatik": "automatic",
    "dsg": "automatic",
    "tiptronic": "automatic",
    "cvt": "automatic",
    "stronic": "automatic",
    "a": "automatic",
}


def normalize_fuel(value: Any) -> str | None:
    if value in (None, ""):
        return None
    raw = str(value).strip().lower()
    if raw in _FUEL_ALIASES:
        return _FUEL_ALIASES[raw]
    compact = _norm(raw)
    if compact in _FUEL_ALIASES:
        return _FUEL_ALIASES[compact]
    return compact


def normalize_transmission(value: Any) -> str | None:
    if value in (None, ""):
        return None
    raw = str(value).strip().lower()
    if raw in _TRANSMISSION_ALIASES:
        return _TRANSMISSION_ALIASES[raw]
    compact = _norm(raw)
    if compact in _TRANSMISSION_ALIASES:
        return _TRANSMISSION_ALIASES[compact]
    return compact


@dataclass(frozen=True)
class Match:
    classification: str
    score: int
    reasons: tuple[str, ...]


@dataclass(frozen=True)
class CompatibilityContext:
    """Criterios activos de compatibilidad para comparar candidatos."""

    max_purchase_price: float | None = None
    brand: str | None = None
    model: str | None = None
    fuel_type: str | None = None
    transmission: str | None = None
    min_year: int | None = None
    max_year: int | None = None
    max_age_years: int | None = None
    min_mileage: int | None = None
    max_mileage: int | None = None
    vehicle_category: str | None = None

    def effective_max_year(self, current_year: int | None = None) -> int | None:
        if self.max_year is not None:
            return self.max_year
        if self.max_age_years is not None:
            year_now = current_year if current_year is not None else datetime.now(UTC).year
            return year_now - int(self.max_age_years)
        return None


def _to_float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _to_int(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return None


def check_automatic_compatibility(
    automatic: dict[str, Any],
    *,
    context: CompatibilityContext | None = None,
    manual: dict[str, Any] | None = None,
) -> tuple[bool, list[str], list[str]]:
    """Evalúa si un candidato automático es compatible con el contexto y/o manual.

    Reglas:
    - budget: si ``context.max_purchase_price`` está activo, el precio del automático
      debe conocerse y ser <= ``max_purchase_price``.
    - fuel: si ``context.fuel_type`` o ``manual.fuel``/``manual.fuel_type`` está presente,
      el combustible del automático debe coincidir tras normalización.
    - transmission: si ``context.transmission`` o ``manual.transmission`` está presente,
      la transmisión del automático debe coincidir tras normalización.
    - year: si ``min_year`` / ``max_year`` / ``max_age_years`` está activo, el año del
      automático debe estar en rango.
    - mileage: si ``min_mileage`` / ``max_mileage`` está activo, el kilometraje debe estar en rango.
    - brand / model / category: si están activos en el contexto, deben coincidir.
    """
    ctx = context or CompatibilityContext()
    criteria_applied: list[str] = []
    failures: list[str] = []

    if ctx.max_purchase_price is not None:
        criteria_applied.append("budget")
        auto_price = _to_float(automatic.get("price"))
        if auto_price is None:
            failures.append("presupuesto: precio del automático no disponible")
        elif auto_price > float(ctx.max_purchase_price):
            failures.append(
                f"presupuesto: {auto_price:.0f} EUR supera máximo {float(ctx.max_purchase_price):.0f} EUR"
            )

    if ctx.brand:
        criteria_applied.append("brand")
        expected_brand = _norm(ctx.brand)
        auto_brand = _norm(automatic.get("brand"))
        if not auto_brand or auto_brand != expected_brand:
            failures.append(f"marca incompatible ({automatic.get('brand') or 'sin dato'} != {ctx.brand})")

    if ctx.model:
        criteria_applied.append("model")
        expected_model = _norm(ctx.model)
        auto_model = _norm(automatic.get("model"))
        if not auto_model or (expected_model not in auto_model and auto_model not in expected_model):
            failures.append(f"modelo incompatible ({automatic.get('model') or 'sin dato'} != {ctx.model})")

    expected_fuel_raw = ctx.fuel_type or (
        (manual.get("fuel_type") or manual.get("fuel")) if manual else None
    )
    expected_fuel = normalize_fuel(expected_fuel_raw)
    if expected_fuel:
        criteria_applied.append("fuel")
        auto_fuel = normalize_fuel(automatic.get("fuel_type") or automatic.get("fuel"))
        if not auto_fuel:
            failures.append("combustible no disponible en automático")
        elif auto_fuel != expected_fuel:
            failures.append(f"combustible incompatible ({auto_fuel} != {expected_fuel})")

    expected_trans_raw = ctx.transmission or (manual.get("transmission") if manual else None)
    expected_trans = normalize_transmission(expected_trans_raw)
    if expected_trans:
        criteria_applied.append("transmission")
        auto_trans = normalize_transmission(automatic.get("transmission"))
        if not auto_trans:
            failures.append("transmisión no disponible en automático")
        elif auto_trans != expected_trans:
            failures.append(f"transmisión incompatible ({auto_trans} != {expected_trans})")

    eff_max_year = ctx.effective_max_year()
    if ctx.min_year is not None or eff_max_year is not None:
        criteria_applied.append("year")
        auto_year = _to_int(automatic.get("year"))
        if auto_year is None:
            failures.append("año no disponible en automático")
        else:
            if ctx.min_year is not None and auto_year < int(ctx.min_year):
                failures.append(f"año {auto_year} < mínimo {ctx.min_year}")
            if eff_max_year is not None and auto_year > int(eff_max_year):
                failures.append(f"año {auto_year} > máximo {eff_max_year}")

    if ctx.min_mileage is not None or ctx.max_mileage is not None:
        criteria_applied.append("mileage")
        auto_km = _to_int(automatic.get("mileage"))
        if auto_km is None:
            failures.append("kilometraje no disponible en automático")
        else:
            if ctx.min_mileage is not None and auto_km < int(ctx.min_mileage):
                failures.append(f"kilometraje {auto_km} < mínimo {ctx.min_mileage}")
            if ctx.max_mileage is not None and auto_km > int(ctx.max_mileage):
                failures.append(f"kilometraje {auto_km} > máximo {ctx.max_mileage}")

    if ctx.vehicle_category:
        criteria_applied.append("category")
        expected_cat = _norm(ctx.vehicle_category)
        auto_cat = _norm(automatic.get("vehicle_category") or automatic.get("category"))
        if not auto_cat or auto_cat != expected_cat:
            failures.append("categoría de vehículo incompatible")

    return len(failures) == 0, criteria_applied, failures


def select_best_automatic_compatible(
    manual: dict[str, Any] | None,
    automatics: list[dict[str, Any]],
    *,
    context: CompatibilityContext | None = None,
) -> dict[str, Any]:
    """Selecciona el mejor automático compatible y construye la comparación económica."""
    ctx = context or CompatibilityContext()
    compatible: list[dict[str, Any]] = []
    criteria_applied: list[str] = []
    sample_failures: list[str] = []

    if not automatics:
        _, criteria_applied, _ = check_automatic_compatibility({}, context=ctx, manual=manual)
    else:
        for auto in automatics:
            ok, criteria, failures = check_automatic_compatibility(auto, context=ctx, manual=manual)
            if not criteria_applied and criteria:
                criteria_applied = criteria
            if ok:
                compatible.append(auto)
            elif len(sample_failures) < 3:
                sample_failures.extend(failures[:2])

    comparison_scope = "filtered" if criteria_applied else "global_unfiltered"
    ranked_compat = rank_candidates(compatible)
    best_compat = ranked_compat[0] if ranked_compat else None

    if best_compat is None:
        if not automatics:
            reason = "No hay candidatos automáticos disponibles para comparar."
        else:
            unique_reasons = list(dict.fromkeys(sample_failures))
            detail = "; ".join(unique_reasons[:3]) if unique_reasons else "criterios activos"
            reason = f"Ningún candidato automático cumple la compatibilidad ({detail})."
        comparison = {
            "compatible_found": False,
            "comparison_scope": comparison_scope,
            "compatibility_criteria_applied": criteria_applied,
            "risk_adjusted_profit_difference": None,
            "net_profit_difference": None,
            "roi_difference": None,
            "profit_difference": None,
            "better_than_compatible_automatic": False,
            "incompatible_reason": reason,
        }
    else:
        m_rap = _to_float(manual.get("risk_adjusted_profit")) if manual else None
        b_rap = _to_float(best_compat.get("risk_adjusted_profit"))
        m_net = _to_float(manual.get("net_profit")) if manual else None
        b_net = _to_float(best_compat.get("net_profit"))
        m_roi = _to_float(manual.get("roi")) if manual else None
        b_roi = _to_float(best_compat.get("roi"))

        rap_diff = (m_rap - b_rap) if (m_rap is not None and b_rap is not None) else None
        net_diff = (m_net - b_net) if (m_net is not None and b_net is not None) else None
        roi_diff = (m_roi - b_roi) if (m_roi is not None and b_roi is not None) else None
        better = bool(m_rap is not None and b_rap is not None and m_rap > b_rap)

        comparison = {
            "compatible_found": True,
            "comparison_scope": comparison_scope,
            "compatibility_criteria_applied": criteria_applied,
            "risk_adjusted_profit_difference": rap_diff,
            "net_profit_difference": net_diff,
            "roi_difference": roi_diff,
            "profit_difference": net_diff,
            "better_than_compatible_automatic": better,
            "incompatible_reason": None if manual is None or m_rap is not None else "Candidato manual sin análisis económico.",
        }

    return {
        "best_automatic_compatible": best_compat,
        "compatible_count": len(ranked_compat),
        "comparison_scope": comparison_scope,
        "compatibility_criteria_applied": criteria_applied,
        "comparison_to_best_automatic_compatible": comparison,
    }


def compare_candidates(manual: dict[str, Any], automatic: dict[str, Any]) -> Match:
    reasons: list[str] = []
    if normalize_url(manual.get("original_url")) and normalize_url(manual.get("original_url")) == normalize_url(automatic.get("url")):
        return Match("EXACT_MATCH", 100, ("url",))
    for key in ("vin", "registration", "license_plate", "external_id"):
        if _norm(manual.get(key)) and _norm(manual.get(key)) == _norm(automatic.get(key)):
            return Match("EXACT_MATCH", 100, (key,))
    fields = ("brand", "model", "version", "year", "mileage")
    score = 0
    for field in fields:
        if _norm(manual.get(field)) and _norm(manual.get(field)) == _norm(automatic.get(field)):
            score += 1
            reasons.append(field)
    if score >= 4:
        return Match("PROBABLE_MATCH", score * 20, tuple(reasons))
    return Match("NO_MATCH", score * 20, tuple(reasons))


def rank_candidates(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(items, key=lambda item: (float(item.get("risk_adjusted_profit") or 0), float(item.get("net_profit") or 0), float(item.get("roi") or 0)), reverse=True)
