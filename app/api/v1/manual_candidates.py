"""Manual ad candidates: persistence and explicit extraction contract."""
from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from pydantic import AnyHttpUrl, BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.v1.dependencies import get_search_engine_service, get_vision_provider
from app.core.config import settings
from app.database import get_db_session
from app.dependencies.auth import get_current_user
from app.models.manual_candidate import ManualCandidate, ManualCandidateImage
from app.models.user import User
from app.models.vision import VisionImage
from app.repositories.search_order_repository import SearchOrderRepository
from app.services.global_candidate_ranking import (
    CompatibilityContext,
    check_automatic_compatibility,
    compare_candidates,
    rank_candidates,
    select_best_automatic_compatible,
)
from app.services.listing_extractor import extract_listing
from app.services.manual_candidate_adapter import missing_economic_fields, to_vehicle_search_result
from app.services.profit_coherence import build_coherence_warnings
from app.services.text_listing_extractor import extract_text_listing

router = APIRouter(prefix="/manual-candidates", tags=["manual-candidates"])
FIELDS = ("brand", "model", "version", "year", "mileage", "price", "fuel", "power", "transmission", "engine_capacity", "location", "seller_type", "equipment", "declared_defects", "maintenance")


def _field_values(extracted: dict[str, Any]) -> dict[str, Any]:
    return {key: (value.get("value") if isinstance(value, dict) else value) for key, value in extracted.items()}


class SessionCreate(BaseModel):
    session_id: str | None = Field(None, min_length=1, max_length=100)


class CandidateCreate(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=100)
    source: str = Field("other", max_length=40)
    original_url: AnyHttpUrl | None = None


class UrlUpdate(BaseModel):
    original_url: AnyHttpUrl | None = None


class TextExtractRequest(BaseModel):
    """Cuerpo de la petición de extracción desde texto pegado."""

    text: str = Field(..., min_length=1, description="Texto del anuncio pegado por el usuario.")


def _empty_extraction() -> dict[str, Any]:
    return {field: {"value": None, "status": "unavailable", "confidence": 0.0, "basis": "No se ha ejecutado un proveedor de extracción real."} for field in FIELDS}


def _read(candidate: ManualCandidate) -> dict[str, Any]:
    try:
        economics = json.loads(candidate._economics_json or "{}")
    except (TypeError, json.JSONDecodeError):
        economics = {}
    return {
        "id": candidate.id, "session_id": candidate.session_id, "source": candidate.source,
        "original_url": candidate.original_url, "extraction_status": candidate.extraction_status,
        "deduplication_status": candidate.deduplication_status, "extracted": candidate.extracted,
        "economics": economics,
        "images": [
            {
                "id": image.id,
                "sha256": image.sha256,
                "upload_order": image.upload_order,
                "storage_path": image.storage_path,
                "url": f"/manual-candidates/{candidate.id}/images/{image.id}",
            }
            for image in sorted(candidate.images, key=lambda img: img.upload_order)
        ],
        "created_at": candidate.created_at, "updated_at": candidate.updated_at,
    }


def _sniff_image_media_type(content: bytes) -> str:
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if content.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return "image/webp"
    if content[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    return "application/octet-stream"


def _build_compatibility_context(
    *,
    max_purchase_price: float | None = None,
    brand: str | None = None,
    model: str | None = None,
    fuel_type: str | None = None,
    transmission: str | None = None,
    min_year: int | None = None,
    max_year: int | None = None,
    max_age_years: int | None = None,
    min_mileage: int | None = None,
    max_mileage: int | None = None,
    vehicle_category: str | None = None,
) -> CompatibilityContext:
    return CompatibilityContext(
        max_purchase_price=max_purchase_price,
        brand=brand,
        model=model,
        fuel_type=fuel_type,
        transmission=transmission,
        min_year=min_year,
        max_year=max_year,
        max_age_years=max_age_years,
        min_mileage=min_mileage,
        max_mileage=max_mileage,
        vehicle_category=vehicle_category,
    )


def _manual_summary(candidate: ManualCandidate) -> dict[str, Any]:
    economics = json.loads(candidate._economics_json or "{}") if candidate._economics_json else {}
    fields = _field_values(candidate.extracted)
    return {
        "id": candidate.id,
        "origin": "manual",
        "source": candidate.source,
        "brand": fields.get("brand"),
        "model": fields.get("model"),
        "version": fields.get("version"),
        "year": fields.get("year"),
        "mileage": fields.get("mileage"),
        "price": fields.get("price"),
        "fuel_type": fields.get("fuel"),
        "transmission": fields.get("transmission"),
        "risk_adjusted_profit": economics.get("risk_adjusted_profit"),
        "net_profit": economics.get("net_profit"),
        "roi": economics.get("roi"),
        "extraction_status": candidate.extraction_status,
        "confidence": min(
            (float(v.get("confidence", 0)) for v in candidate.extracted.values() if isinstance(v, dict)),
            default=0.0,
        ),
    }


async def _load_automatic_items(session: AsyncSession, user_id: str) -> list[dict[str, Any]]:
    order_repo = SearchOrderRepository(session)
    orders = await order_repo.list_by_user(user_id, skip=0, limit=500)
    items: list[dict[str, Any]] = []
    for order in orders:
        for link in await order_repo.list_order_vehicles(order.id, limit=500):
            try:
                raw = json.loads(link.result_json or "{}")
            except json.JSONDecodeError:
                continue
            vehicle = raw.get("vehicle") or {}
            profit = raw.get("profit_analysis") or {}
            items.append({
                "id": str(link.vehicle_id),
                "origin": "automatic",
                "order_id": str(order.id),
                "order_max_purchase_price": order.max_purchase_price,
                "source": vehicle.get("source"),
                "url": vehicle.get("url"),
                "brand": vehicle.get("brand"),
                "model": vehicle.get("model"),
                "version": vehicle.get("version"),
                "year": vehicle.get("year"),
                "mileage": vehicle.get("mileage"),
                "price": vehicle.get("price"),
                "fuel_type": vehicle.get("fuel_type") or vehicle.get("fuel"),
                "transmission": vehicle.get("transmission"),
                "vehicle_category": vehicle.get("category") or vehicle.get("vehicle_type"),
                "risk_adjusted_profit": raw.get("risk_adjusted_profit"),
                "net_profit": profit.get("net_profit"),
                "roi": profit.get("roi_percentage"),
                "confidence": (raw.get("market_estimation") or {}).get("confidence"),
            })
    return items


def _build_economics_payload(result: Any) -> dict[str, Any]:
    pa = getattr(result, "profit_analysis", None)
    me = getattr(result, "market_estimation", None)
    risk_level = getattr(pa, "risk_level", None) if pa is not None else None
    if risk_level is not None and hasattr(risk_level, "value"):
        risk_level = risk_level.value
    recommendation = getattr(pa, "recommendation", None) if pa is not None else None
    if recommendation is not None and hasattr(recommendation, "value"):
        recommendation = recommendation.value

    cb = getattr(pa, "cost_breakdown", None) if pa is not None else None
    cost_breakdown = None
    if cb is not None:
        cost_breakdown = {
            "purchase_price": getattr(cb, "purchase_price", None),
            "transport_cost": getattr(cb, "transport_cost", None),
            "registration_cost": getattr(cb, "registration_cost", None),
            "taxes": getattr(cb, "taxes", None),
            "inspection_cost": getattr(cb, "inspection_cost", None),
            "repair_estimate": getattr(cb, "repair_estimate", None),
            "commission_cost": getattr(cb, "commission_cost", None),
            "miscellaneous_cost": getattr(cb, "miscellaneous_cost", None),
            "total_fixed_costs": getattr(cb, "total_fixed_costs", None),
            "total_variable_costs": getattr(cb, "total_variable_costs", None),
            "total_cost": getattr(cb, "total_cost", None),
            "components": cb.components() if hasattr(cb, "components") else [],
        }

    scenarios = [
        {
            "label": getattr(s, "label", "unknown"),
            "sale_price": getattr(s, "sale_price", None),
            "net_profit": getattr(s, "net_profit", None),
            "roi_percentage": getattr(s, "roi_percentage", None),
        }
        for s in (getattr(pa, "uncertainty", ()) or ())
    ] if pa is not None else []

    market_price = getattr(me, "market_price", None) if me is not None else None
    if market_price is not None and market_price <= 0:
        market_price = None
    coherence_warnings = build_coherence_warnings(
        purchase_price=getattr(pa, "purchase_price", None) if pa is not None else None,
        total_cost=getattr(pa, "total_cost", None) if pa is not None else None,
        estimated_profit=getattr(pa, "net_profit", None) if pa is not None else None,
        roi=getattr(pa, "roi_percentage", None) if pa is not None else None,
        market_price=market_price,
    )

    return {
        "source": "manual",
        "risk_adjusted_profit": getattr(result, "risk_adjusted_profit", None),
        "net_profit": getattr(pa, "net_profit", None) if pa is not None else None,
        "roi": getattr(pa, "roi_percentage", None) if pa is not None else None,
        "profit_margin_percentage": getattr(pa, "profit_margin_percentage", None) if pa is not None else None,
        "purchase_price": getattr(pa, "purchase_price", None) if pa is not None else None,
        "total_cost": getattr(pa, "total_cost", None) if pa is not None else None,
        "estimated_sale_price": getattr(pa, "estimated_sale_price", None) if pa is not None else None,
        "gross_profit": getattr(pa, "gross_profit", None) if pa is not None else None,
        "break_even_sale_price": getattr(pa, "break_even_sale_price", None) if pa is not None else None,
        "target_sale_price": getattr(pa, "target_sale_price", None) if pa is not None else None,
        "sale_price_source": getattr(pa, "sale_price_source", None) if pa is not None else None,
        "risk_level": risk_level,
        "recommendation": recommendation,
        "warnings": list(getattr(pa, "warnings", []) or []) if pa is not None else [],
        "coherence_warnings": coherence_warnings,
        "cost_breakdown": cost_breakdown,
        "scenarios": scenarios,
    }


async def _owned(candidate_id: str, user: User, session: AsyncSession) -> ManualCandidate:
    result = await session.execute(
        select(ManualCandidate)
        .options(selectinload(ManualCandidate.images))
        .where(ManualCandidate.id == candidate_id, ManualCandidate.user_id == str(user.id))
    )
    candidate = result.scalar_one_or_none()
    if candidate is None:
        raise HTTPException(status_code=404, detail="Candidato manual no encontrado")
    return candidate


@router.post("/sessions", status_code=status.HTTP_201_CREATED)
async def create_session(data: SessionCreate, user: User = Depends(get_current_user)) -> dict[str, str]:
    return {"session_id": data.session_id or str(uuid4()), "mode": "manual"}


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_candidate(data: CandidateCreate, session: AsyncSession = Depends(get_db_session), user: User = Depends(get_current_user)) -> dict[str, Any]:
    candidate = ManualCandidate(user_id=str(user.id), session_id=data.session_id, source=data.source, original_url=str(data.original_url) if data.original_url else None, extraction_status="PENDING")
    candidate.extracted = _empty_extraction()
    session.add(candidate)
    await session.commit()
    await session.refresh(candidate)
    return _read(candidate)


@router.patch("/{candidate_id}/url")
async def update_url(candidate_id: str, data: UrlUpdate, session: AsyncSession = Depends(get_db_session), user: User = Depends(get_current_user)) -> dict[str, Any]:
    candidate = await _owned(candidate_id, user, session)
    candidate.original_url = str(data.original_url) if data.original_url else None
    candidate.updated_at = datetime.now(UTC)
    await session.commit()
    return _read(candidate)


@router.post("/{candidate_id}/images", status_code=status.HTTP_201_CREATED)
async def upload_images(candidate_id: str, files: list[UploadFile] = File(...), session: AsyncSession = Depends(get_db_session), user: User = Depends(get_current_user)) -> dict[str, Any]:
    candidate = await _owned(candidate_id, user, session)
    upload_dir = Path(settings.upload_dir) / "manual-candidates" / candidate.id
    upload_dir.mkdir(parents=True, exist_ok=True)
    existing_hashes = {image.sha256 for image in candidate.images}
    order = len(candidate.images)
    max_bytes = max(1, int(settings.max_upload_size_mb)) * 1024 * 1024
    added, duplicates = [], []
    for file in files:
        if not (file.content_type or "").startswith("image/"):
            raise HTTPException(status_code=415, detail="Solo se admiten imágenes")
        content = await file.read(max_bytes + 1)
        if len(content) > max_bytes:
            raise HTTPException(status_code=413, detail="Imagen demasiado grande")
        digest = ManualCandidateImage.hash_bytes(content)
        if digest in existing_hashes:
            duplicates.append(digest)
            continue
        path = upload_dir / f"{digest}.bin"
        path.write_bytes(content)
        image = ManualCandidateImage(candidate_id=candidate.id, storage_path=str(path), sha256=digest, upload_order=order)
        session.add(image)
        candidate.images.append(image)
        existing_hashes.add(digest)
        order += 1
        added.append(digest)
    if added:
        candidate.extraction_status = "READY_FOR_EXTRACTION"
        candidate.updated_at = datetime.now(UTC)
    await session.commit()
    return {"candidate": _read(candidate), "added": added, "duplicates": duplicates, "extraction": "not_started"}


@router.get("/global-ranking", include_in_schema=False)
async def global_ranking_route(
    max_purchase_price: float | None = None,
    brand: str | None = None,
    model: str | None = None,
    fuel_type: str | None = None,
    transmission: str | None = None,
    min_year: int | None = None,
    max_year: int | None = None,
    max_age_years: int | None = None,
    min_mileage: int | None = None,
    max_mileage: int | None = None,
    vehicle_category: str | None = None,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    return await global_ranking(
        max_purchase_price=max_purchase_price,
        brand=brand,
        model=model,
        fuel_type=fuel_type,
        transmission=transmission,
        min_year=min_year,
        max_year=max_year,
        max_age_years=max_age_years,
        min_mileage=min_mileage,
        max_mileage=max_mileage,
        vehicle_category=vehicle_category,
        session=session,
        user=user,
    )


@router.get("/{candidate_id}/images/{image_id}")
async def get_candidate_image(
    candidate_id: str,
    image_id: str,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> Response:
    candidate = await _owned(candidate_id, user, session)
    image = next((img for img in candidate.images if img.id == image_id), None)
    if image is None:
        raise HTTPException(status_code=404, detail="Imagen no encontrada")
    path = Path(image.storage_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Archivo de imagen no disponible")
    content = path.read_bytes()
    return Response(content=content, media_type=_sniff_image_media_type(content))


@router.get("/{candidate_id}")
async def get_candidate(
    candidate_id: str,
    max_purchase_price: float | None = None,
    brand: str | None = None,
    model: str | None = None,
    fuel_type: str | None = None,
    transmission: str | None = None,
    min_year: int | None = None,
    max_year: int | None = None,
    max_age_years: int | None = None,
    min_mileage: int | None = None,
    max_mileage: int | None = None,
    vehicle_category: str | None = None,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    candidate = await _owned(candidate_id, user, session)
    ctx = _build_compatibility_context(
        max_purchase_price=max_purchase_price,
        brand=brand,
        model=model,
        fuel_type=fuel_type,
        transmission=transmission,
        min_year=min_year,
        max_year=max_year,
        max_age_years=max_age_years,
        min_mileage=min_mileage,
        max_mileage=max_mileage,
        vehicle_category=vehicle_category,
    )
    automatics = await _load_automatic_items(session, str(user.id))
    compat = select_best_automatic_compatible(_manual_summary(candidate), automatics, context=ctx)
    return {**_read(candidate), **compat}


@router.get("/global-ranking")
async def global_ranking(
    max_purchase_price: float | None = None,
    brand: str | None = None,
    model: str | None = None,
    fuel_type: str | None = None,
    transmission: str | None = None,
    min_year: int | None = None,
    max_year: int | None = None,
    max_age_years: int | None = None,
    min_mileage: int | None = None,
    max_mileage: int | None = None,
    vehicle_category: str | None = None,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Reúne snapshots automáticos y candidatos manuales persistidos con comparación compatible."""
    ctx = _build_compatibility_context(
        max_purchase_price=max_purchase_price,
        brand=brand,
        model=model,
        fuel_type=fuel_type,
        transmission=transmission,
        min_year=min_year,
        max_year=max_year,
        max_age_years=max_age_years,
        min_mileage=min_mileage,
        max_mileage=max_mileage,
        vehicle_category=vehicle_category,
    )
    manual_rows = (
        await session.execute(select(ManualCandidate).where(ManualCandidate.user_id == str(user.id)))
    ).scalars().all()
    manual_items = [_manual_summary(candidate) for candidate in manual_rows]
    automatic_items = await _load_automatic_items(session, str(user.id))

    ranked = rank_candidates([*manual_items, *automatic_items])
    best_auto = next((item for item in ranked if item["origin"] == "automatic"), None)
    global_compat = select_best_automatic_compatible(None, automatic_items, context=ctx)

    for item in ranked:
        if item["origin"] == "manual":
            compat = select_best_automatic_compatible(item, automatic_items, context=ctx)
            item["best_automatic_compatible"] = compat["best_automatic_compatible"]
            item["compatibility_criteria_applied"] = compat["compatibility_criteria_applied"]
            item["comparison_scope"] = compat["comparison_scope"]
            item["comparison_to_best_automatic_compatible"] = compat["comparison_to_best_automatic_compatible"]

    return {
        "results": ranked,
        "best_automatic": best_auto,
        "best_automatic_compatible": global_compat["best_automatic_compatible"],
        "compatibility_criteria_applied": global_compat["compatibility_criteria_applied"],
        "comparison_scope": global_compat["comparison_scope"],
        "total": len(ranked),
    }


@router.get("/{candidate_id}/matches")
async def candidate_matches(
    candidate_id: str,
    max_purchase_price: float | None = None,
    brand: str | None = None,
    model: str | None = None,
    fuel_type: str | None = None,
    transmission: str | None = None,
    min_year: int | None = None,
    max_year: int | None = None,
    max_age_years: int | None = None,
    min_mileage: int | None = None,
    max_mileage: int | None = None,
    vehicle_category: str | None = None,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    candidate = await _owned(candidate_id, user, session)
    manual = {**_field_values(candidate.extracted), "original_url": candidate.original_url, "external_id": f"manual:{candidate.id}"}
    ctx = _build_compatibility_context(
        max_purchase_price=max_purchase_price,
        brand=brand,
        model=model,
        fuel_type=fuel_type,
        transmission=transmission,
        min_year=min_year,
        max_year=max_year,
        max_age_years=max_age_years,
        min_mileage=min_mileage,
        max_mileage=max_mileage,
        vehicle_category=vehicle_category,
    )
    repo = SearchOrderRepository(session)
    matches = []
    for order in await repo.list_by_user(str(user.id), skip=0, limit=500):
        for link in await repo.list_order_vehicles(order.id, limit=500):
            try:
                raw = json.loads(link.result_json or "{}")
            except json.JSONDecodeError:
                continue
            vehicle = raw.get("vehicle") or {}
            match = compare_candidates(manual, vehicle)
            if match.classification != "NO_MATCH":
                is_compat, criteria, reasons = check_automatic_compatibility(vehicle, context=ctx, manual=manual)
                matches.append({
                    "automatic_id": str(link.vehicle_id),
                    "classification": match.classification,
                    "score": match.score,
                    "reasons": match.reasons,
                    "compatible": is_compat,
                    "compatibility_criteria_applied": criteria,
                    "incompatible_reasons": reasons,
                })
    return {"candidate_id": candidate.id, "matches": matches}


@router.post("/{candidate_id}/extract")
async def extract_candidate(candidate_id: str, session: AsyncSession = Depends(get_db_session), user: User = Depends(get_current_user), provider=Depends(get_vision_provider)) -> dict[str, Any]:
    candidate = await _owned(candidate_id, user, session)
    images = [VisionImage(photo_id=image.id, file_path=image.storage_path) for image in candidate.images]
    extraction = await extract_listing(provider, images)
    candidate.extraction_status = extraction["status"]
    candidate.extracted = extraction.get("fields") or _empty_extraction()
    candidate.updated_at = datetime.now(UTC)
    await session.commit()
    return {"candidate": _read(candidate), "provider": extraction.get("provider"), "status": extraction["status"]}


@router.post("/{candidate_id}/extract-text")
async def extract_candidate_from_text(
    candidate_id: str,
    data: TextExtractRequest,
    session: AsyncSession = Depends(get_db_session),
    user: User = Depends(get_current_user),
    provider=Depends(get_vision_provider),
) -> dict[str, Any]:
    """Extrae campos de un anuncio desde texto pegado por el usuario.

    El usuario pega la descripción de un anuncio (por ejemplo, copiada de
    mobile.de o AutoScout24 en su navegador) y el sistema extrae los campos
    estructurados (marca, modelo, precio, año, km, combustible, etc.) para
    rellenar el candidato manual. No hace scraping ni accede a anuncios de
    terceros: solo procesa el texto que el usuario proporciona.
    """
    candidate = await _owned(candidate_id, user, session)
    extraction = await extract_text_listing(provider, data.text.strip())
    candidate.extraction_status = extraction["status"]
    candidate.extracted = extraction.get("fields") or _empty_extraction()
    candidate.updated_at = datetime.now(UTC)
    await session.commit()
    return {
        "candidate": _read(candidate),
        "provider": extraction.get("provider"),
        "status": extraction["status"],
    }


@router.post("/{candidate_id}/analyze")
async def analyze_candidate(candidate_id: str, session: AsyncSession = Depends(get_db_session), user: User = Depends(get_current_user), engine=Depends(get_search_engine_service)) -> dict[str, Any]:
    """Pasa un candidato extraído por el pipeline económico existente."""
    candidate = await _owned(candidate_id, user, session)
    vehicle = to_vehicle_search_result(candidate)
    missing = missing_economic_fields(vehicle)
    if missing:
        candidate.extraction_status = "INCOMPLETE"
        await session.commit()
        return {"candidate": _read(candidate), "status": "INCOMPLETE", "missing_fields": missing, "message": "Faltan datos esenciales; no se calcula rentabilidad."}
    result = await engine.analyze_manual_vehicle(vehicle)
    payload = _build_economics_payload(result)
    candidate._economics_json = json.dumps(payload, ensure_ascii=False)
    candidate.extraction_status = "ANALYZED"
    candidate.updated_at = datetime.now(UTC)
    await session.commit()
    return {"candidate": _read(candidate), "status": "ANALYZED", "analysis": payload}
