"""Esquemas Pydantic para el proceso de importación de 9 pasos (Fase 3.0, Epic 2)."""

from __future__ import annotations

from pydantic import BaseModel, Field


class CheckboxItem(BaseModel):
    """Una comprobación individual dentro de un paso del proceso."""

    id: str = Field(..., description="Identificador único de la comprobación")
    texto: str = Field(..., description="Texto de la comprobación en español")
    completado: bool = Field(False, description="Si la comprobación está marcada")


class PreguntaAleman(BaseModel):
    """Pregunta para hacer al vendedor, en español y alemán."""

    es: str = Field(..., description="Pregunta en español")
    de: str = Field(..., description="Pregunta en alemán")


class PasoItem(BaseModel):
    """Información de un paso del proceso de importación."""

    clave: str
    etiqueta: str
    estado: str
    fecha: str | None = None
    notas: str | None = None
    checkboxes: list[CheckboxItem] = []
    preguntas_aleman: list[PreguntaAleman] = []
    alertas: list[str] = []


class PasoUpdate(BaseModel):
    """Actualización del estado de un paso dentro del proceso."""

    estado: str | None = Field(
        None, description="Estado del paso: pendiente | en_curso | completado"
    )
    fecha: str | None = Field(
        None, description="Fecha en que se completó el paso (ISO 8601)"
    )
    notas: str | None = Field(None, description="Notas libres sobre el paso")
    checkboxes: list[CheckboxItem] | None = Field(
        None, description="Lista de comprobaciones con su estado de completado"
    )


class AyudaFaseUpdate(BaseModel):
    """Marcar o desmarcar "Necesito ayuda" para una fase."""

    necesita_ayuda: bool = Field(
        ..., description="True si se necesita ayuda profesional en esta fase"
    )


class ProcessUpdate(BaseModel):
    """Actualización de campos generales del proceso."""

    status: str | None = Field(
        None, description="Estado del proceso: borrador | en_curso | completado"
    )
    fecha_limite: str | None = Field(
        None, description="Fecha límite para completar el proceso (ISO 8601)"
    )
    notas_globales: str | None = Field(None, description="Notas libres del proceso")


class ImportProcessResponse(BaseModel):
    """Respuesta serializable del proceso de importación."""

    id: str
    candidate_id: str
    status: str
    status_label: str
    progreso: float
    pasos: list[PasoItem]
    pasos_pendientes: list[str]
    puede_completarse: bool
    ayuda_por_fase: dict[str, bool]
    fecha_limite: str | None = None
    notas_globales: str | None = None
    created_at: str | None = None
    updated_at: str | None = None
