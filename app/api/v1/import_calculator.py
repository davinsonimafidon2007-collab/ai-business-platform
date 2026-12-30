"""Calculadora independiente de importación de vehículos.

Endpoint ``POST /import-calculator`` que permite calcular el coste total y
la rentabilidad de importar un vehículo **sin necesidad de un vehicle_id
previo**. El usuario introduce los datos a mano (precio, país, vendedor,
CO₂, costes personalizados…) y obtiene el desglose, el precio final en
destino y si compensa.

Inspirado en la calculadora "¿Te compensa?" de servicios de importación,
pero construido desde cero sobre el motor económico existente
(``ProfitAnalyzer`` + perfiles de costes de ``app/config/import_costs.py``).

No hace scraping ni accede a anuncios de terceros: solo calcula sobre datos
que el usuario proporciona explícitamente.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.v1.dependencies import get_profit_analyzer
from app.api.v1.schemas.common import CostLineSchema
from app.api.v1.schemas.import_calculator import (
    ImportCalculatorRequest,
    ImportCalculatorResponse,
    ProfileInfo,
)
from app.config.import_costs import PROFILE_ALIASES, PROFILES
from app.services.profit_analyzer import ProfitAnalyzer

router = APIRouter(prefix="/import-calculator", tags=["import-calculator"])


# ---------------------------------------------------------------------------
# Helper: objeto VehicleData ad-hoc para ProfitAnalyzer
# ---------------------------------------------------------------------------


class _AdHocVehicle:
    """Vehículo mínimo construido desde los inputs de la calculadora."""

    def __init__(
        self,
        purchase_price: float,
        seller_type: str | None,
        co2_gkm: float | None,
        currency: str = "EUR",
    ) -> None:
        self.price = purchase_price
        self.brand: str | None = None
        self.model: str | None = None
        self.year: int | None = None
        self.mileage: int | None = None
        self.seller_type = seller_type
        self.emissions = f"{co2_gkm} g/km" if co2_gkm else None
        self.currency = currency


def _recommendation_label_es(value: str) -> str:
    return {
        "BUY": "Comprar",
        "CONSIDER": "Considerar",
        "REJECT": "Rechazar",
    }.get(value, value)


def _risk_label_es(value: str) -> str:
    return {
        "LOW": "Bajo",
        "MEDIUM": "Medio",
        "HIGH": "Alto",
    }.get(value, value)


def _build_cost_lines(costs: Any, purchase_price: float) -> list[dict[str, Any]]:
    """Construye líneas de desglose legibles para el frontend."""
    return [
        {"key": "purchase_price", "label_es": "Precio de compra", "amount": costs.purchase_price},
        {"key": "transport_cost", "label_es": "Transporte", "amount": costs.transport_cost},
        {"key": "registration_cost", "label_es": "Matriculación", "amount": costs.registration_cost},
        {"key": "taxes", "label_es": "Impuestos", "amount": costs.taxes},
        {"key": "inspection_cost", "label_es": "Inspección (ITV)", "amount": costs.inspection_cost},
        {"key": "commission_cost", "label_es": "Comisión", "amount": costs.commission_cost},
        {"key": "repair_estimate", "label_es": "Reparaciones estimadas", "amount": costs.repair_estimate},
        {"key": "miscellaneous_cost", "label_es": "Gestoría + otros", "amount": costs.miscellaneous_cost},
        {"key": "total_cost", "label_es": "Coste total", "amount": costs.total_cost},
    ]


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.post(
    "",
    response_model=ImportCalculatorResponse,
    status_code=status.HTTP_200_OK,
    summary="Calcular importación (datos manuales)",
    description=(
        "Calcula el coste total, el beneficio neto, el ROI y la recomendación "
        "de importar un vehículo con los datos introducidos manualmente. "
        "No requiere vehicle_id ni acceso a anuncios de terceros."
    ),
)
async def calculate_import(
    body: ImportCalculatorRequest,
    profit_analyzer: ProfitAnalyzer = Depends(get_profit_analyzer),
) -> ImportCalculatorResponse:
    """Calcula la rentabilidad de importar un vehículo desde datos manuales."""

    # Construir vehículo ad-hoc desde los inputs del usuario
    vehicle = _AdHocVehicle(
        purchase_price=body.purchase_price,
        seller_type=body.seller_type,
        co2_gkm=body.co2_gkm,
    )

    # Costes adicionales personalizados (solo los que el usuario envía)
    extra_costs: dict[str, float] = {}
    if body.transport_cost is not None:
        extra_costs["transport_cost"] = body.transport_cost  # type: ignore[arg-type]
    if body.registration_cost is not None:
        extra_costs["registration_cost"] = body.registration_cost  # type: ignore[arg-type]
    if body.inspection_cost is not None:
        extra_costs["inspection_cost"] = body.inspection_cost  # type: ignore[arg-type]
    if body.paperwork_cost is not None:
        extra_costs["paperwork_cost"] = body.paperwork_cost  # type: ignore[arg-type]
    if body.miscellaneous_cost is not None:
        extra_costs["miscellaneous_cost"] = body.miscellaneous_cost  # type: ignore[arg-type]

    try:
        analysis = profit_analyzer.analyze(
            vehicle,
            profile_name=body.profile_name,
            estimated_sale_price=body.estimated_sale_price,
            seller_type=body.seller_type,
            **extra_costs,
        )
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=str(exc),
        ) from exc

    costs = analysis.cost_breakdown

    # Cálculo inverso: precio máximo de compra que cumple requisitos mínimos
    max_purchase_price = None
    max_purchase_price_binding = None
    if analysis.estimated_sale_price and analysis.estimated_sale_price > 0:
        try:
            max_price_result = profit_analyzer.calculate_max_purchase_price(
                analysis.estimated_sale_price,
                profile_name=body.profile_name,
                seller_type=body.seller_type,
                co2_gkm=body.co2_gkm,
            )
            max_purchase_price = max_price_result.max_purchase_price
            max_purchase_price_binding = max_price_result.binding_constraint
        except ValueError:
            pass

    compensates = (
        analysis.net_profit > 0 and analysis.roi_percentage > 0
    )

    return ImportCalculatorResponse(
        profile_name=body.profile_name.upper(),
        origin_country=body.origin_country,
        destination_country=body.destination_country,
        purchase_price=analysis.purchase_price,
        total_cost=analysis.total_cost,
        estimated_sale_price=analysis.estimated_sale_price,
        net_profit=analysis.net_profit,
        roi_percentage=analysis.roi_percentage,
        profit_margin_percentage=analysis.profit_margin_percentage,
        risk_level=str(getattr(analysis.risk_level, "value", analysis.risk_level)),
        recommendation=str(getattr(analysis.recommendation, "value", analysis.recommendation)),
        recommendation_label_es=_recommendation_label_es(
            str(getattr(analysis.recommendation, "value", analysis.recommendation))
        ),
        risk_label_es=_risk_label_es(
            str(getattr(analysis.risk_level, "value", analysis.risk_level))
        ),
        break_even_sale_price=analysis.break_even_sale_price,
        compensates=compensates,
        coherence_warnings=list(analysis.warnings or []),
        cost_breakdown=costs.as_dict(),
        cost_lines=[CostLineSchema(**line) for line in _build_cost_lines(costs, body.purchase_price)],
        max_purchase_price=max_purchase_price,
        max_purchase_price_binding_constraint=max_purchase_price_binding,
    )


@router.get(
    "/profiles",
    response_model=list[ProfileInfo],
    status_code=status.HTTP_200_OK,
    summary="Listar perfiles de costes disponibles",
    description="Devuelve los perfiles de costes de importación configurados, con sus alias y destino.",
)
async def list_profiles() -> list[ProfileInfo]:
    """Lista los perfiles de costes disponibles para la calculadora."""

    # Mapeo de perfil canónico → país de destino (inferido del nombre/config)
    dest_map = {
        "SPAIN": "ES",
        "PORTUGAL": "PT",
        "GERMANY": "DE",
        "FRANCE": "FR",
        "DEFAULT": "ES",
    }

    # Agrupar alias por nombre canónico
    aliases_by_canonical: dict[str, list[str]] = {}
    for alias, canonical in PROFILE_ALIASES.items():
        aliases_by_canonical.setdefault(canonical, []).append(alias)

    result: list[ProfileInfo] = []
    for name, profile in PROFILES.items():
        result.append(
            ProfileInfo(
                name=name,
                aliases=sorted(
                    a for a in aliases_by_canonical.get(name, []) if a != name.lower()
                ),
                destination_country=dest_map.get(name, "ES"),
                applies_iedmt=profile.applies_iedmt,
                transport_cost=profile.transport_cost,
                registration_cost=profile.registration_cost,
                tax_rate=profile.tax_rate,
            )
        )

    result.sort(key=lambda p: p.name)
    return result
