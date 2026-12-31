"""Servicio de proceso de importación de 9 pasos (Fase 3.0, Epic 2).

Gestiona el ciclo de vida del proceso de importación asociado a un candidato
manual: crear/obtener, actualizar estado de pasos y comprobaciones, marcar
fases con "Necesito ayuda", calcular progreso y avanzar el estado general.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.import_proceso import (
    CheckboxStatus,
    ImportProcess,
    ProcesoStatus,
)


class ImportProcessService:
    """Operaciones sobre el proceso de importación de un candidato."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_or_create_for_candidate(
        self, candidate_id: str
    ) -> ImportProcess:
        """Devuelve el proceso del candidato, o crea uno en borrador si no existe."""
        from sqlalchemy import select

        result = await self.session.execute(
            select(ImportProcess).where(ImportProcess.candidate_id == candidate_id)
        )
        proceso = result.scalar_one_or_none()
        if proceso is not None:
            return proceso

        proceso = ImportProcess(candidate_id=candidate_id)
        self.session.add(proceso)
        await self.session.flush()
        return proceso

    async def get_for_candidate(self, candidate_id: str) -> ImportProcess | None:
        """Devuelve el proceso del candidato, o None si no existe."""
        from sqlalchemy import select

        result = await self.session.execute(
            select(ImportProcess).where(ImportProcess.candidate_id == candidate_id)
        )
        return result.scalar_one_or_none()

    async def set_paso(
        self,
        proceso: ImportProcess,
        clave: str,
        estado: str | None = None,
        fecha: str | None = None,
        notas: str | None = None,
        checkboxes: list[dict[str, Any]] | None = None,
    ) -> ImportProcess:
        """Actualiza el estado de un paso dentro del proceso.

        Valida que ``clave`` sea una clave de paso conocida y que ``estado``
        sea un valor válido de CheckboxStatus/ProcesoStatus cuando se provee.
        """
        claves_validas = {c for c, _ in ImportProcess.PASOS}
        if clave not in claves_validas:
            raise ValueError(f"Clave de paso no válida: {clave}")

        pasos = dict(proceso.pasos)
        paso_actual = pasos.get(clave, {})

        if estado is not None:
            try:
                CheckboxStatus(estado)
            except ValueError:
                raise ValueError(f"Estado de paso no válido: {estado}") from None
            paso_actual["estado"] = estado

        if fecha is not None:
            paso_actual["fecha"] = fecha
        if notas is not None:
            paso_actual["notas"] = notas
        if checkboxes is not None:
            paso_actual["checkboxes"] = checkboxes

        # Calcular estado del paso basado en checkboxes si no se dio explícito
        if checkboxes is not None and estado is None:
            if all(cb.get("completado") for cb in checkboxes):
                paso_actual["estado"] = CheckboxStatus.COMPLETADO.value
            elif any(cb.get("completado") for cb in checkboxes):
                paso_actual["estado"] = "en_curso"
            else:
                paso_actual["estado"] = CheckboxStatus.PENDIENTE.value

        pasos[clave] = paso_actual
        proceso.pasos = pasos
        proceso.updated_at = datetime.now(UTC)

        # Si el proceso está en borrador y se marca al menos una comprobación
        # como completada, pasarlo a "en_curso".
        if proceso.status == ProcesoStatus.BORRADOR:
            if any(
                cb.get("completado")
                for cb in (paso_actual.get("checkboxes") or [])
            ):
                proceso.avanzar_estado(ProcesoStatus.EN_CURSO)

        await self.session.flush()
        return proceso

    async def set_ayuda_fase(
        self,
        proceso: ImportProcess,
        clave: str,
        necesita_ayuda: bool,
    ) -> ImportProcess:
        """Marca o desmarca "Necesito ayuda" para una fase del proceso."""
        claves_validas = {c for c, _ in ImportProcess.PASOS}
        if clave not in claves_validas:
            raise ValueError(f"Clave de fase no válida: {clave}")

        ayuda = dict(proceso.ayuda_por_fase)
        ayuda[clave] = necesita_ayuda
        proceso.ayuda_por_fase = ayuda
        proceso.updated_at = datetime.now(UTC)

        await self.session.flush()
        return proceso

    async def set_estado_proceso(
        self,
        proceso: ImportProcess,
        estado: str,
    ) -> ImportProcess:
        """Avanza el estado general del proceso."""
        try:
            nuevo = ProcesoStatus(estado)
        except ValueError:
            raise ValueError(f"Estado de proceso no válido: {estado}") from None

        proceso.avanzar_estado(nuevo)
        await self.session.flush()
        return proceso

    async def set_fecha_limite(
        self,
        proceso: ImportProcess,
        fecha_limite: str | None,
    ) -> ImportProcess:
        """Establece o limpia la fecha límite del proceso."""
        if fecha_limite is not None:
            proceso.fecha_limite = datetime.fromisoformat(fecha_limite)
        else:
            proceso.fecha_limite = None
        proceso.updated_at = datetime.now(UTC)
        await self.session.flush()
        return proceso

    async def set_notas_globales(
        self,
        proceso: ImportProcess,
        notas: str | None,
    ) -> ImportProcess:
        """Establece las notas globales del proceso."""
        proceso.notas_globales = notas
        proceso.updated_at = datetime.now(UTC)
        await self.session.flush()
        return proceso

    def resumen(self, proceso: ImportProcess) -> dict[str, Any]:
        """Devuelve una representación serializable del proceso."""
        pasos_detalle = []
        for clave, etiqueta in ImportProcess.PASOS:
            paso = proceso.pasos.get(clave, {})
            pasos_detalle.append(
                {
                    "clave": clave,
                    "etiqueta": etiqueta,
                    "estado": paso.get(
                        "estado", CheckboxStatus.PENDIENTE.value
                    ),
                    "fecha": paso.get("fecha"),
                    "notas": paso.get("notas"),
                    "checkboxes": paso.get("checkboxes", []),
                    "preguntas_aleman": paso.get("preguntas_aleman", []),
                    "alertas": paso.get("alertas", []),
                }
            )

        return {
            "id": proceso.id,
            "candidate_id": proceso.candidate_id,
            "status": proceso.status.value,
            "status_label": proceso.status.label_es,
            "progreso": proceso.progreso(),
            "pasos": pasos_detalle,
            "pasos_pendientes": proceso.pasos_pendientes(),
            "puede_completarse": proceso.puede_completarse(),
            "ayuda_por_fase": proceso.ayuda_por_fase,
            "fecha_limite": (
                proceso.fecha_limite.isoformat() if proceso.fecha_limite else None
            ),
            "notas_globales": proceso.notas_globales,
            "created_at": (
                proceso.created_at.isoformat() if proceso.created_at else None
            ),
            "updated_at": (
                proceso.updated_at.isoformat() if proceso.updated_at else None
            ),
        }
