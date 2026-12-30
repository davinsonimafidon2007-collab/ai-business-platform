"""Esquemas Pydantic para el expediente de importación (Fase 3.0, Epic 1)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class DocumentoUpdate(BaseModel):
    """Actualización del estado de un documento dentro del expediente."""

    estado: str = Field(
        ...,
        description="Estado del documento: pendiente | completado | no_aplica",
    )
    fecha: str | None = Field(
        None,
        description="Fecha en que se completó el documento (ISO 8601)",
    )
    notas: str | None = Field(
        None,
        description="Notas libres sobre el documento",
    )


class ExpedienteUpdate(BaseModel):
    """Actualización de campos generales del expediente."""

    status: str | None = Field(
        None,
        description="Estado del expediente: borrador | en_curso | completado",
    )
    fecha_limite: str | None = Field(
        None,
        description="Fecha límite para completar el expediente (ISO 8601)",
    )
    notas_globales: str | None = Field(
        None,
        description="Notas libres del expediente",
    )


class DocumentoInfo(BaseModel):
    """Información de un documento del checklist."""

    clave: str
    etiqueta: str
    estado: str
    fecha: str | None = None
    notas: str | None = None


class ImportExpedienteResponse(BaseModel):
    """Respuesta serializable del expediente de importación."""

    id: str
    candidate_id: str
    status: str
    status_label: str
    progreso: float
    documentos: list[DocumentoInfo]
    documentos_pendientes: list[str]
    puede_completarse: bool
    fecha_limite: str | None = None
    notas_globales: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
