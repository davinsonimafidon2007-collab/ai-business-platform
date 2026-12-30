"""Servicio de expediente de importación (Fase 3.0, Epic 1).

Gestiona el ciclo de vida del expediente de importación asociado a un
candidato manual: crear/obtener, actualizar estado de documentos, calcular
progreso y avanzar el estado general del expediente.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.import_expediente import (
    DocumentoStatus,
    ExpedienteStatus,
    ImportExpediente,
)


class ImportExpedienteService:
    """Operaciones sobre el expediente de importación de un candidato."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_or_create_for_candidate(
        self, candidate_id: str
    ) -> ImportExpediente:
        """Devuelve el expediente del candidato, o crea uno en borrador si no existe."""
        from sqlalchemy import select

        result = await self.session.execute(
            select(ImportExpediente).where(ImportExpediente.candidate_id == candidate_id)
        )
        expediente = result.scalar_one_or_none()
        if expediente is not None:
            return expediente

        expediente = ImportExpediente(candidate_id=candidate_id)
        self.session.add(expediente)
        await self.session.flush()
        return expediente

    async def get_for_candidate(self, candidate_id: str) -> ImportExpediente | None:
        """Devuelve el expediente del candidato, o None si no existe."""
        from sqlalchemy import select

        result = await self.session.execute(
            select(ImportExpediente).where(ImportExpediente.candidate_id == candidate_id)
        )
        return result.scalar_one_or_none()

    async def set_documento(
        self,
        expediente: ImportExpediente,
        clave: str,
        estado: str,
        fecha: str | None = None,
        notas: str | None = None,
    ) -> ImportExpediente:
        """Actualiza el estado de un documento dentro del expediente.

        Valida que ``clave`` sea una clave de documento conocida y que
        ``estado`` sea un valor válido de DocumentoStatus.
        """
        claves_validas = {c for c, _ in ImportExpediente.TODOS_LOS_DOCUMENTOS}
        if clave not in claves_validas:
            raise ValueError(f"Clave de documento no válida: {clave}")

        try:
            DocumentoStatus(estado)
        except ValueError:
            raise ValueError(f"Estado de documento no válido: {estado}") from None

        documentos = dict(expediente.documentos)
        documentos[clave] = {
            "estado": estado,
            "fecha": fecha,
            "notas": notas,
        }
        expediente.documentos = documentos
        expediente.updated_at = datetime.now(UTC)

        # Si el expediente está en borrador y se marca al menos un documento
        # como completado, pasarlo a "en_curso".
        if expediente.status == ExpedienteStatus.BORRADOR:
            if any(
                d.get("estado") == DocumentoStatus.COMPLETADO.value
                for d in documentos.values()
            ):
                expediente.avanzar_estado(ExpedienteStatus.EN_CURSO)

        await self.session.flush()
        return expediente

    async def set_estado_expediente(
        self,
        expediente: ImportExpediente,
        estado: str,
    ) -> ImportExpediente:
        """Avanza el estado general del expediente."""
        try:
            nuevo = ExpedienteStatus(estado)
        except ValueError:
            raise ValueError(f"Estado de expediente no válido: {estado}") from None

        expediente.avanzar_estado(nuevo)
        await self.session.flush()
        return expediente

    async def set_fecha_limite(
        self,
        expediente: ImportExpediente,
        fecha_limite: str | None,
    ) -> ImportExpediente:
        """Establece o limpia la fecha límite del expediente."""
        if fecha_limite is not None:
            expediente.fecha_limite = datetime.fromisoformat(fecha_limite)
        else:
            expediente.fecha_limite = None
        expediente.updated_at = datetime.now(UTC)
        await self.session.flush()
        return expediente

    async def set_notas_globales(
        self,
        expediente: ImportExpediente,
        notas: str | None,
    ) -> ImportExpediente:
        """Establece las notas globales del expediente."""
        expediente.notas_globales = notas
        expediente.updated_at = datetime.now(UTC)
        await self.session.flush()
        return expediente

    def resumen(self, expediente: ImportExpediente) -> dict[str, Any]:
        """Devuelve una representación serializable del expediente."""
        documentos_detalle = []
        for clave, etiqueta in ImportExpediente.TODOS_LOS_DOCUMENTOS:
            doc = expediente.documentos.get(clave, {})
            documentos_detalle.append(
                {
                    "clave": clave,
                    "etiqueta": etiqueta,
                    "estado": doc.get("estado", DocumentoStatus.PENDIENTE.value),
                    "fecha": doc.get("fecha"),
                    "notas": doc.get("notas"),
                }
            )

        return {
            "id": expediente.id,
            "candidate_id": expediente.candidate_id,
            "status": expediente.status.value,
            "status_label": expediente.status.label_es,
            "progreso": expediente.progreso(),
            "documentos": documentos_detalle,
            "documentos_pendientes": expediente.documentos_pendientes(),
            "puede_completarse": expediente.puede_completarse(),
            "fecha_limite": expediente.fecha_limite.isoformat() if expediente.fecha_limite else None,
            "notas_globales": expediente.notas_globales,
            "created_at": expediente.created_at.isoformat() if expediente.created_at else None,
            "updated_at": expediente.updated_at.isoformat() if expediente.updated_at else None,
        }
