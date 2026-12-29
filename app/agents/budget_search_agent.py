"""Budget Search Agent — Busca vehículos según capital total disponible."""

from __future__ import annotations

from app.agents.base import BaseAgent
from app.agents.schemas import BudgetSearchAgentInput, BudgetSearchAgentOutput
from app.models.search import SearchRequest, SearchResult
from app.services.budget_policy import build_budget_plan, risk_adjusted_profit
from app.services.search_engine import SearchEngineService


class BudgetSearchAgent(BaseAgent[BudgetSearchAgentInput, BudgetSearchAgentOutput]):
    """Busca vehículos que encajen en un capital total del usuario.

    El usuario introduce su capital total (incluye compra + matriculación +
    viaje + costes de importación). La app calcula cuánto queda para el
    vehículo en sí y busca oportunidades reales con el SearchEngineService,
    filtrando por beneficio neto postventa mínimo (``profit_margin_min``).
    """

    name = "budget_search_agent"
    role = "search"
    description = (
        "Convierte capital total disponible en un precio máximo de compra "
        "(restando costes de importación) y ejecuta una búsqueda real acotada, "
        "filtrando por beneficio neto mínimo."
    )
    input_type = BudgetSearchAgentInput
    output_type = BudgetSearchAgentOutput
    default_timeout_seconds = 120.0

    def __init__(
        self,
        search_engine: SearchEngineService | None = None,
        profile_name: str = "SPAIN",
        timeout_seconds: float | None = None,
    ) -> None:
        """Args:
        search_engine: Motor de búsqueda (obligatorio en ``run`` si es None aquí).
        profile_name: Perfil de costes de importación (SPAIN, GERMANY...).

        Nota (AUDIT.AGENTS.1): se eliminaron los parámetros muertos
        ``search_agent``, ``profit_analyzer`` y ``opportunity_finder``, que se
        instanciaban y nunca se usaban.
        """
        super().__init__(timeout_seconds=timeout_seconds)
        self._search_engine = search_engine
        self.profile_name = profile_name

    def calculate_max_purchase_price(self, total_budget: float, *, reserve_amount: float | None = None, reserve_percentage: float = 0.15) -> float:
        """Calcula el precio máximo de compra del vehículo.

        Resta del capital total los costes fijos del perfil de importación
        y un margen para variables (impuestos, comisión, reparaciones).
        """
        normalized_reserve = reserve_percentage / 100.0 if reserve_percentage > 1 else reserve_percentage
        return build_budget_plan(
            total_budget,
            profile_name=self.profile_name,
            reserve_amount=reserve_amount,
            reserve_percentage=normalized_reserve,
        ).max_purchase_price

    @staticmethod
    def _risk_adjusted_profit(result: SearchResult) -> float:
        net_profit = getattr(result.profit_analysis, "net_profit", 0.0)
        confidence = getattr(result.market_estimation, "confidence", 0.0)
        risk = getattr(result.profit_analysis, "risk_level", "UNKNOWN")
        return risk_adjusted_profit(net_profit, confidence, risk)

    async def _execute(self, input_data: BudgetSearchAgentInput) -> BudgetSearchAgentOutput:
        engine = self._require_engine()
        normalized_reserve = (
            input_data.reserve_percentage / 100.0
            if input_data.reserve_percentage > 1
            else input_data.reserve_percentage
        )
        plan = build_budget_plan(
            input_data.total_budget,
            profile_name=self.profile_name,
            reserve_percentage=normalized_reserve,
        )
        max_price = plan.max_purchase_price

        if max_price <= 0:
            return BudgetSearchAgentOutput(
                status="budget_too_low",
                total_budget=input_data.total_budget,
                max_purchase_price=max_price,
                reserve_amount=plan.reserve_amount,
                estimated_fixed_costs=plan.fixed_costs,
                estimated_variable_costs=0.0,
                reserve_percentage=input_data.reserve_percentage,
                query=input_data.query,
            )

        request_kwargs: dict[str, object] = {
            "query": input_data.query,
            "max_results": input_data.max_results,
            "budget_max": max_price,
            "budget_min": input_data.min_price,
            "country": input_data.country,
            "brand": input_data.brand,
            "model": input_data.model,
            "min_year": input_data.min_year,
            "max_year": input_data.max_year,
            "min_mileage": input_data.min_mileage,
            "max_mileage": input_data.max_mileage,
            "fuel_type": input_data.fuel_type,
            "transmission": input_data.transmission,
        }
        if input_data.providers is not None:
            request_kwargs["providers"] = input_data.providers
        request = SearchRequest(**request_kwargs)
        engine_result = await engine.search(request)
        results, filtered_out = self._filter_by_min_profit(
            engine_result.results, input_data.profit_margin_min
        )

        return BudgetSearchAgentOutput(
            status="ok",
            total_budget=input_data.total_budget,
            max_purchase_price=max_price,
            reserve_amount=plan.reserve_amount,
            estimated_fixed_costs=plan.fixed_costs,
            estimated_variable_costs=round(max_price * plan.variable_rate, 2),
            reserve_percentage=input_data.reserve_percentage,
            query=input_data.query,
            results=results,
            summary=engine_result.summary,
            provider_issues=engine_result.provider_issues,
            filtered_out_count=filtered_out,
        )

    def _filter_by_min_profit(
        self,
        results: list[SearchResult],
        profit_margin_min: float,
    ) -> tuple[list[SearchResult], int]:
        """Aplica el filtro de beneficio neto mínimo (parametro antes muerto).

        Devuelve (resultados que pasan, cantidad descartada). Un resultado sin
        análisis de rentabilidad no se descarta (no se puede evaluar).
        """
        if profit_margin_min <= 0:
            return results, 0
        kept: list[SearchResult] = []
        discarded = 0
        for result in results:
            net_profit = getattr(result.profit_analysis, "net_profit", None)
            if net_profit is None or float(net_profit) >= profit_margin_min:
                kept.append(result)
            else:
                discarded += 1
        if discarded:
            self._logger.info(
                "BudgetSearchAgent descartó %d resultado(s) con beneficio < %.2f EUR",
                discarded,
                profit_margin_min,
            )
        return kept, discarded

    def _require_engine(self) -> SearchEngineService:
        if self._search_engine is None:
            raise ValueError(
                "No hay SearchEngineService disponible: la búsqueda por presupuesto "
                "requiere un motor de búsqueda real (inyéctalo o usa "
                "get_budget_search_agent() del DI)."
            )
        return self._search_engine
