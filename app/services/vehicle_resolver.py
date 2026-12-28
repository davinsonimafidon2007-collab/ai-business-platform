from __future__ import annotations

from uuid import UUID

from fastapi import HTTPException, status

from app.models.user import User
from app.models.vehicle import Vehicle
from app.services.vehicle_service import VehicleService


def _looks_like_uuid(value: str) -> bool:
    try:
        UUID(str(value))
    except (TypeError, ValueError):
        return False
    return True


async def resolve_owned_vehicle(
    *,
    vehicle_ref: str,
    source: str | None,
    current_user: User,
    service: VehicleService,
) -> Vehicle:
    """Resuelve un vehículo del usuario por UUID interno o external_id + source."""
    vehicle = await service.get_vehicle(vehicle_ref)
    if vehicle is not None and vehicle.user_id == current_user.id:
        return vehicle

    if source:
        vehicle = await service.get_vehicle_by_external_id(
            source,
            vehicle_ref,
            str(current_user.id),
        )
        if vehicle is not None:
            return vehicle

    if not _looks_like_uuid(vehicle_ref) and source is None:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Se requiere el parámetro 'source' cuando vehicle_id es un identificador externo.",
        )

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Vehicle not found",
    )
