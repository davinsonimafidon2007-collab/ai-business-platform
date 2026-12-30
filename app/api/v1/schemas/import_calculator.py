"""Esquemas de la calculadora independiente de importación DE→ES.

Permite calcular el coste total y la rentabilidad de importar un vehículo
sin necesidad de un vehicle_id previo: el usuario introduce los datos a mano
(o los pega desde un anuncio) y obtiene el desglose de costes, el precio
final en España y si compensa.

Todos los importes están en EUR. Los cálculos se delegan en
``ProfitAnalyzer`` con el perfil de costes correspondiente (SPAIN por
defecto para importación Alemania → España).
"""

from __future__ import annotations

from pydantic import BaseModel, Field, field_validator

from app.api.v1.schemas.common import CostLineSchema


class ImportCalculatorRequest(BaseModel):
    """Datos de entrada para la calculadora de importación."""

    purchase_price: float = Field(
        ...,
        gt=0,
        description="Precio de compra del vehículo en origen (EUR).",
    )
    origin_country: str = Field(
        "DE",
        max_length=2,
        description="Código ISO del país de origen (DE por defecto).",
    )
    destination_country: str = Field(
        "ES",
        max_length=2,
        description="Código ISO del país de destino (ES por defecto).",
    )
    seller_type: str = Field(
        "private",
        max_length=40,
        description="Tipo de vendedor: 'private' o 'dealer'/'professional'.",
    )
    co2_gkm: float | None = Field(
        None,
        ge=0,
        le=1000,
        description="Emisiones CO₂ en g/km (necesario para IEDMT en España).",
    )
    estimated_sale_price: float | None = Field(
        None,
        gt=0,
        description="Precio de venta estimado en destino. Si se omite, se usa el multiplicador por defecto (×1.4).",
    )
    profile_name: str = Field(
        "SPAIN",
        max_length=40,
        description="Perfil de costes a usar (SPAIN, GERMANY, PORTUGAL, DEFAULT...).",
    )
    # Costes personalizables (sobrescriben los del perfil cuando se envían)
    transport_cost: float | None = Field(
        None,
        ge=0,
        le=50000,
        description="Coste de transporte (EUR). Sobrescribe el del perfil.",
    )
    registration_cost: float | None = Field(
        None,
        ge=0,
        le=50000,
        description="Coste de matriculación (EUR). Sobrescribe el del perfil.",
    )
    inspection_cost: float | None = Field(
        None,
        ge=0,
        le=50000,
        description="Coste de ITV/inspección (EUR). Sobrescribe el del perfil.",
    )
    paperwork_cost: float | None = Field(
        None,
        ge=0,
        le=50000,
        description="Coste de gestoría/trámites (EUR). Sobrescribe el del perfil.",
    )
    miscellaneous_cost: float | None = Field(
        None,
        ge=0,
        le=50000,
        description="Otros costes fijos (EUR). Sobrescribe el del perfil.",
    )

    @field_validator("origin_country", "destination_country")
    @classmethod
    def _upper_country(cls, value: str) -> str:
        return value.strip().upper()


class ImportCalculatorResponse(BaseModel):
    """Resultado de la calculadora de importación."""

    profile_name: str = Field(..., description="Perfil de costes usado.")
    origin_country: str = Field(..., description="País de origen.")
    destination_country: str = Field(..., description="País de destino.")

    purchase_price: float = Field(..., description="Precio de compra (EUR).")
    total_cost: float = Field(..., description="Coste total de importación (EUR).")
    estimated_sale_price: float | None = Field(
        None, description="Precio de venta estimado en destino (EUR)."
    )
    net_profit: float | None = Field(
        None, description="Beneficio neto (EUR)."
    )
    roi_percentage: float | None = Field(None, description="ROI (%).")
    profit_margin_percentage: float | None = Field(
        None, description="Margen de beneficio sobre venta (%)."
    )
    risk_level: str = Field(..., description="Nivel de riesgo (LOW, MEDIUM, HIGH).")
    recommendation: str = Field(
        ..., description="Recomendación (BUY, CONSIDER, REJECT)."
    )
    recommendation_label_es: str = Field(
        "", description="Etiqueta legible en español de la recomendación."
    )
    risk_label_es: str = Field(
        "", description="Etiqueta legible en español del nivel de riesgo."
    )
    break_even_sale_price: float = Field(
        0.0, description="Precio mínimo de venta para no perder dinero (EUR)."
    )
    compensates: bool = Field(
        ..., description="True si el análisis indica que la importación compensa (ROI positivo y beneficio > 0)."
    )
    coherence_warnings: list[str] = Field(
        default_factory=list,
        description="Avisos de coherencia (no bloquean).",
    )

    cost_breakdown: dict = Field(
        ..., description="Desglose de costes por componente (EUR)."
    )
    cost_lines: list[CostLineSchema] = Field(
        default_factory=list,
        description="Desglose legible para el frontend.",
    )

    # Cálculo inverso: precio máximo de compra que cumple requisitos mínimos
    max_purchase_price: float | None = Field(
        None,
        description="Precio máximo de compra que cumple el margen/ROI mínimos (EUR).",
    )
    max_purchase_price_binding_constraint: str | None = Field(
        None,
        description="Restricción vinculante: 'margin' o 'roi'.",
    )


class ProfileInfo(BaseModel):
    """Información de un perfil de costes disponible."""

    name: str = Field(..., description="Nombre canónico del perfil.")
    aliases: list[str] = Field(
        default_factory=list, description="Alias aceptados (ES, DE, ...)."
    )
    destination_country: str = Field(
        ..., description="País de destino del perfil."
    )
    applies_iedmt: bool = Field(
        False, description="True si aplica IEDMT español (destino España)."
    )
    transport_cost: float = Field(..., description="Coste de transporte (EUR).")
    registration_cost: float = Field(..., description="Coste de matriculación (EUR).")
    tax_rate: float = Field(..., description="Tasa impositiva efectiva (fracción).")
