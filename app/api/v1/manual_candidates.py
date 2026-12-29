"""Manual ad candidates: persistence and explicit extraction contract."""
from __future__ import annotations

import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from pydantic import AnyHttpUrl, BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.database import get_db_session
from app.dependencies.auth import get_current_user
from app.api.v1.dependencies import get_search_engine_service
from app.api.v1.dependencies import get_vision_provider
from app.models.manual_candidate import ManualCandidate, ManualCandidateImage
from app.models.user import User
from app.services.manual_candidate_adapter import missing_economic_fields, to_vehicle_search_result
from app.models.vision import VisionImage
from app.services.listing_extractor import extract_listing

router = APIRouter(prefix="/manual-candidates", tags=["manual-candidates"])
FIELDS = ("brand", "model", "version", "year", "mileage", "price", "fuel", "power", "transmission", "engine_capacity", "location", "seller_type", "equipment", "declared_defects", "maintenance")


class SessionCreate(BaseModel):
    session_id: str | None = Field(None, min_length=1, max_length=100)


class CandidateCreate(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=100)
    source: str = Field("other", max_length=40)
    original_url: AnyHttpUrl | None = None


class UrlUpdate(BaseModel):
    original_url: AnyHttpUrl | None = None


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
        "images": [{"id": image.id, "sha256": image.sha256, "upload_order": image.upload_order} for image in candidate.images],
        "created_at": candidate.created_at, "updated_at": candidate.updated_at,
    }


async def _owned(candidate_id: str, user: User, session: AsyncSession) -> ManualCandidate:
    result = await session.execute(select(ManualCandidate).where(ManualCandidate.id == candidate_id, ManualCandidate.user_id == user.id))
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


@router.get("/{candidate_id}")
async def get_candidate(candidate_id: str, session: AsyncSession = Depends(get_db_session), user: User = Depends(get_current_user)) -> dict[str, Any]:
    return _read(await _owned(candidate_id, user, session))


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
    payload = {"source": "manual", "risk_adjusted_profit": result.risk_adjusted_profit, "net_profit": getattr(result.profit_analysis, "net_profit", None), "roi": getattr(result.profit_analysis, "roi_percentage", None)}
    candidate._economics_json = json.dumps(payload, ensure_ascii=False)
    candidate.extraction_status = "ANALYZED"
    candidate.updated_at = datetime.now(UTC)
    await session.commit()
    return {"candidate": _read(candidate), "status": "ANALYZED", "analysis": payload}
