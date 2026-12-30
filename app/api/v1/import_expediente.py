"""Router del expediente de importación (Fase 3.0, Epic 1).

Endpoints para gestionar el expediente de importación de un candidato manual:
checklist de documentos, estado general, progreso y notas.

No hace scraping ni accede a terceros: solo persiste el estado del expediente
que el usuario va actualizando a medida que avanza en los trámites de
importación (desde Teil I/II y COC hasta la matrícula en la DGT).
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import get_db_session
from app.api.v1.schemas.import_expediente import (
    DocumentoUpdate,
    ExpedienteUpdate,
    ImportExpedienteResponse,
)
from app.dependencies.auth import get_current_user
from app.models.import_expediente import ImportExpediente
from app.models.user import User
from app.services.import_expediente_service import ImportExpedienteService

router = APIRouter(prefix="/import-expediente", tags=["import-expediente"])


def _service(session: AsyncSession = Depends(get_db_session)) -> ImportExpedienteService:
    return ImportExpedienteService(session)


@router.get(
    "/{candidate_id}",
    response_model=ImportExpedienteResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener expediente de importación de un candidato",
    description="Devuelve el expediente de importación asociado a un candidato manual, con el checklist de documentos, estado general y progreso.",
)
async def get_expediente(
    candidate_id: str = Path(..., description="ID del candidato manual"),
    service: ImportExpedienteService = Depends(_service),
    user: User = Depends(get_current_user),
) -> ImportExpedienteResponse:
    """Obtiene el expediente de importación de un candidato."""
    expediente = await service.get_for_candidate(candidate_id)
    if expediente is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe expediente para el candidato {candidate_id}",
        )
    return ImportExpedienteResponse(**service.resumen(expediente))


@router.post(
    "/{candidate_id}",
    response_model=ImportExpedienteResponse,
    status_code=status.HTTP_200_OK,
    summary="Crear o actualizar expediente de importación",
    description="Crea un expediente en borrador si no existe, o actualiza sus campos generales (estado, fecha límite, notas).",
)
async def crear_o_actualizar_expediente(
    body: ExpedienteUpdate,
    candidate_id: str = Path(..., description="ID del candidato manual"),
    service: ImportExpedienteService = Depends(_service),
    user: User = Depends(get_current_user),
) -> ImportExpedienteResponse:
    """Crea o actualiza el expediente de importación de un candidato."""
    expediente = await service.get_or_create_for_candidate(candidate_id)

    if body.status is not None:
        expediente = await service.set_estado_expediente(expediente, body.status)
    if body.fecha_limite is not None or body.notas_globales is not None:
        if body.fecha_limite is not None:
            expediente = await service.set_fecha_limite(
                expediente, body.fecha_limite
            )
        if body.notas_globales is not None:
            expediente = await service.set_notas_globales(
                expediente, body.notas_globales
            )

    return ImportExpedienteResponse(**service.resumen(expediente))


@router.patch(
    "/{candidate_id}/documentos/{clave}",
    response_model=ImportExpedienteResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar estado de un documento del expediente",
    description="Marca un documento del checklist como pendiente/completado/no_aplica, con fecha y notas opcionales.",
)
async def actualizar_documento(
    body: DocumentoUpdate,
    candidate_id: str = Path(..., description="ID del candidato manual"),
    clave: str = Path(..., description="Clave del documento (teil_i, coc, iedmt_576, etc.)"),
    service: ImportExpedienteService = Depends(_service),
    user: User = Depends(get_current_user),
) -> ImportExpedienteResponse:
    """Actualiza el estado de un documento dentro del expediente."""
    expediente = await service.get_or_create_for_candidate(candidate_id)
    expediente = await service.set_documento(
        expediente, clave, body.estado, body.fecha, body.notas
    )
    return ImportExpedienteResponse(**service.resumen(expediente))


@router.get(
    "/{candidate_id}/progreso",
    status_code=status.HTTP_200_OK,
    summary="Obtener progreso del expediente",
    description="Devuelve el porcentaje de progreso y la lista de documentos pendientes del expediente.",
)
async def get_progreso(
    candidate_id: str = Path(..., description="ID del candidato manual"),
    service: ImportExpedienteService = Depends(_service),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Devuelve el progreso del expediente de importación."""
    expediente = await service.get_for_candidate(candidate_id)
    if expediente is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe expediente para el candidato {candidate_id}",
        )
    return {
        "candidate_id": candidate_id,
        "progreso": expediente.progreso(),
        "documentos_pendientes": expediente.documentos_pendientes(),
        "puede_completarse": expediente.puede_completarse(),
        "status": expediente.status.value,
        "documentos_total": len(ImportExpediente.TODOS_LOS_DOCUMENTOS),
    }
