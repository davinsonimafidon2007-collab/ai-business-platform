"""Router del proceso de importación de 9 pasos (Fase 3.0, Epic 2).

Endpoints para gestionar el proceso de verificación e importación de un
vehículo, organizado en los 9 pasos del flujo DE → ES:

1. Buscar el coche
2. Mirar y probar el coche
3. Papeles en Alemania
4. La factura
5. Pagar y traerlo
6. ITV en España
7. Impuestos
8. Matricular en la DGT
9. Placas y seguro

Complementa el expediente de documentos (ImportExpediente): los documentos son
"qué papel necesito", los pasos son "qué hacer en cada fase". No se
reemplazan, se unen.

No hace scraping ni accede a terceros: solo persiste el estado del proceso
que el usuario va actualizando a medida que avanza en los trámites.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Path, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1.dependencies import get_db_session
from app.api.v1.schemas.import_proceso import (
    AyudaFaseUpdate,
    ImportProcessResponse,
    PasoUpdate,
    ProcessUpdate,
)
from app.dependencies.auth import get_current_user
from app.models.import_proceso import ImportProcess
from app.models.user import User
from app.services.import_proceso_service import ImportProcessService

router = APIRouter(prefix="/import-proceso", tags=["import-proceso"])


def _service(session: AsyncSession = Depends(get_db_session)) -> ImportProcessService:
    return ImportProcessService(session)


@router.get(
    "/{candidate_id}",
    response_model=ImportProcessResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener proceso de importación de un candidato",
    description="Devuelve el proceso de importación de 9 pasos asociado a un candidato manual, con comprobaciones, preguntas en alemán, alertas y progreso.",
)
async def get_proceso(
    candidate_id: str = Path(..., description="ID del candidato manual"),
    service: ImportProcessService = Depends(_service),
    user: User = Depends(get_current_user),
) -> ImportProcessResponse:
    """Obtiene el proceso de importación de un candidato."""
    proceso = await service.get_for_candidate(candidate_id)
    if proceso is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe proceso de importación para el candidato {candidate_id}",
        )
    return ImportProcessResponse(**service.resumen(proceso))


@router.post(
    "/{candidate_id}",
    response_model=ImportProcessResponse,
    status_code=status.HTTP_200_OK,
    summary="Crear o actualizar proceso de importación",
    description="Crea un proceso en borrador si no existe, o actualiza sus campos generales (estado, fecha límite, notas).",
)
async def crear_o_actualizar_proceso(
    body: ProcessUpdate,
    candidate_id: str = Path(..., description="ID del candidato manual"),
    service: ImportProcessService = Depends(_service),
    user: User = Depends(get_current_user),
) -> ImportProcessResponse:
    """Crea o actualiza el proceso de importación de un candidato."""
    proceso = await service.get_or_create_for_candidate(candidate_id)

    if body.status is not None:
        proceso = await service.set_estado_proceso(proceso, body.status)
    if body.fecha_limite is not None or body.notas_globales is not None:
        if body.fecha_limite is not None:
            proceso = await service.set_fecha_limite(
                proceso, body.fecha_limite
            )
        if body.notas_globales is not None:
            proceso = await service.set_notas_globales(
                proceso, body.notas_globales
            )

    return ImportProcessResponse(**service.resumen(proceso))


@router.patch(
    "/{candidate_id}/pasos/{clave}",
    response_model=ImportProcessResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar estado de un paso del proceso",
    description="Actualiza las comprobaciones de un paso del proceso de importación, con estado, fecha y notas opcionales.",
)
async def actualizar_paso(
    body: PasoUpdate,
    candidate_id: str = Path(..., description="ID del candidato manual"),
    clave: str = Path(..., description="Clave del paso (buscar, probar, papeles, factura, ...)"),
    service: ImportProcessService = Depends(_service),
    user: User = Depends(get_current_user),
) -> ImportProcessResponse:
    """Actualiza el estado de un paso dentro del proceso de importación."""
    proceso = await service.get_or_create_for_candidate(candidate_id)
    proceso = await service.set_paso(
        proceso,
        clave,
        estado=body.estado,
        fecha=body.fecha,
        notas=body.notas,
        checkboxes=(
            [cb.model_dump() for cb in body.checkboxes] if body.checkboxes else None
        ),
    )
    return ImportProcessResponse(**service.resumen(proceso))


@router.patch(
    "/{candidate_id}/ayuda/{clave}",
    response_model=ImportProcessResponse,
    status_code=status.HTTP_200_OK,
    summary="Marcar 'Necesito ayuda' para una fase",
    description="Marca o desmarca si el usuario necesita ayuda profesional en una fase concreta del proceso de importación.",
)
async def marcar_ayuda_fase(
    body: AyudaFaseUpdate,
    candidate_id: str = Path(..., description="ID del candidato manual"),
    clave: str = Path(..., description="Clave de la fase (buscar, probar, papeles, ...)"),
    service: ImportProcessService = Depends(_service),
    user: User = Depends(get_current_user),
) -> ImportProcessResponse:
    """Marca o desmarca "Necesito ayuda" para una fase del proceso."""
    proceso = await service.get_or_create_for_candidate(candidate_id)
    proceso = await service.set_ayuda_fase(proceso, clave, body.necesita_ayuda)
    return ImportProcessResponse(**service.resumen(proceso))


@router.get(
    "/{candidate_id}/progreso",
    status_code=status.HTTP_200_OK,
    summary="Obtener progreso del proceso de importación",
    description="Devuelve el porcentaje de progreso y la lista de pasos pendientes del proceso de importación.",
)
async def get_progreso_proceso(
    candidate_id: str = Path(..., description="ID del candidato manual"),
    service: ImportProcessService = Depends(_service),
    user: User = Depends(get_current_user),
) -> dict[str, Any]:
    """Devuelve el progreso del proceso de importación de un candidato."""
    proceso = await service.get_for_candidate(candidate_id)
    if proceso is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"No existe proceso de importación para el candidato {candidate_id}",
        )
    return {
        "candidate_id": candidate_id,
        "progreso": proceso.progreso(),
        "pasos_pendientes": proceso.pasos_pendientes(),
        "puede_completarse": proceso.puede_completarse(),
        "status": proceso.status.value,
        "pasos_total": len(ImportProcess.PASOS),
    }
