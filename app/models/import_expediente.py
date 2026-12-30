"""Expediente de importación de un vehículo (Fase 3.0, Epic 1).

Modelo que da seguimiento al expediente de importación de un candidato manual,
desde la decisión de compra hasta la matriculación en la DGT.

Incluye un checklist de documentos (alemães y españoles) con estado por
documento, el estado general del expediente (borrador → en curso →
completado) y un cálculo automático de progreso.
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from enum import Enum
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Text, Uuid, func
from sqlalchemy import Enum as SAEnum
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base

if TYPE_CHECKING:
    from app.models.manual_candidate import ManualCandidate


class ExpedienteStatus(str, Enum):
    """Estado general del expediente de importación."""

    BORRADOR = "borrador"
    EN_CURSO = "en_curso"
    COMPLETADO = "completado"

    @property
    def label_es(self) -> str:
        return {
            self.BORRADOR: "Borrador",
            self.EN_CURSO: "En curso",
            self.COMPLETADO: "Completado",
        }[self]


class DocumentoStatus(str, Enum):
    """Estado de un documento individual dentro del expediente."""

    PENDIENTE = "pendiente"
    COMPLETADO = "completado"
    NO_APLICA = "no_aplica"

    @property
    def label_es(self) -> str:
        return {
            self.PENDIENTE: "Pendiente",
            self.COMPLETADO: "Completado",
            self.NO_APLICA: "No aplica",
        }[self]


class ImportExpediente(Base):
    """Expediente de importación asociado a un candidato manual.

    Un expediente por candidato (unique en candidate_id). El usuario marca
    qué documentos tiene ya y cuáles faltan; el progreso se calcula como el
    porcentaje de documentos completados (excluyendo los "no aplica").
    """

    __tablename__ = "import_expedientes"

    id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False), primary_key=True, default=lambda: str(uuid4())
    )
    candidate_id: Mapped[str] = mapped_column(
        Uuid(as_uuid=False),
        ForeignKey("manual_candidates.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    """Candidato manual al que pertenece este expediente."""

    status: Mapped[ExpedienteStatus] = mapped_column(
        SAEnum(
            ExpedienteStatus,
            name="expediente_status",
            values_callable=lambda e: [s.value for s in e],
        ),
        default=ExpedienteStatus.BORRADOR,
        server_default=ExpedienteStatus.BORRADOR.value,
        nullable=False,
    )
    """Estado general del expediente."""

    _documentos_json: Mapped[str | None] = mapped_column(
        "documentos_json", Text, nullable=True
    )
    """Checklist de documentos como JSON:

    {
      "teil_i": {"estado": "pendiente", "fecha": null, "notas": null},
      "teil_ii": {"estado": "pendiente", "fecha": null, "notas": null},
      "coc": {"estado": "completado", "fecha": "2026-01-15", "notas": "Recibido del vendedor"},
      "factura_compra": {...},
      "iedmt_576": {...},
      "itv_importacion": {...},
      "matriculacion_dgt": {...},
      "placas_exportacion": {...}
    }
    """

    fecha_limite: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    """Fecha límite opcional para completar el expediente."""

    notas_globales: Mapped[str | None] = mapped_column(Text, nullable=True)
    """Notas libres del expediente."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )

    candidate: Mapped[ManualCandidate] = relationship(
        "ManualCandidate", back_populates="import_expediente"
    )

    # ------------------------------------------------------------------
    # Documentos del expediente (claves del checklist)
    # ------------------------------------------------------------------

    DOCUMENTOS_ALEMANES = (
        ("teil_i", "Teil I (documento de registro alemán)"),
        ("teil_ii", "Teil II (certificado de matriculación alemán)"),
        ("coc", "COC (Certificado de Conformidad)"),
        ("factura_compra", "Factura de compra"),
    )

    DOCUMENTOS_ESPANA = (
        ("iedmt_576", "IEDMT - Modelo 576 (impuesto de matriculación)"),
        ("itv_importacion", "ITV de importación"),
        ("matriculacion_dgt", "Matrícula en la DGT"),
        ("placas_exportacion", "Placas de exportación / tránsito"),
    )

    TODOS_LOS_DOCUMENTOS = DOCUMENTOS_ALEMANES + DOCUMENTOS_ESPANA

    @property
    def documentos(self) -> dict[str, dict[str, Any]]:
        try:
            value = json.loads(self._documentos_json or "{}")
            return value if isinstance(value, dict) else {}
        except (TypeError, json.JSONDecodeError):
            return {}

    @documentos.setter
    def documentos(self, value: dict[str, dict[str, Any]]) -> None:
        self._documentos_json = json.dumps(value, ensure_ascii=False, default=str)

    def documento_estado(self, clave: str) -> str:
        """Devuelve el estado de un documento concreto."""
        return (self.documentos.get(clave) or {}).get("estado", DocumentoStatus.PENDIENTE.value)

    def documento_fecha(self, clave: str) -> str | None:
        return (self.documentos.get(clave) or {}).get("fecha")

    def documento_notas(self, clave: str) -> str | None:
        return (self.documentos.get(clave) or {}).get("notas")

    def progreso(self) -> float:
        """Porcentaje de documentos completados (0-100), excluyendo 'no aplica'."""
        docs = self.documentos
        if not docs:
            return 0.0
        total = 0
        completados = 0
        for clave, _ in self.TODOS_LOS_DOCUMENTOS:
            doc = docs.get(clave)
            if not doc:
                continue
            estado = doc.get("estado", DocumentoStatus.PENDIENTE.value)
            total += 1
            if estado == DocumentoStatus.COMPLETADO.value:
                completados += 1
        if total == 0:
            return 0.0
        return round(completados / total * 100, 2)

    def documentos_pendientes(self) -> list[str]:
        """Claves de documentos pendientes (sin completar y sin 'no aplica')."""
        pendientes: list[str] = []
        for clave, _ in self.TODOS_LOS_DOCUMENTOS:
            if self.documento_estado(clave) == DocumentoStatus.PENDIENTE.value:
                pendientes.append(clave)
        return pendientes

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)
        now = datetime.now(UTC)
        if getattr(self, "id", None) is None:
            self.id = str(uuid4())
        if getattr(self, "status", None) is None:
            self.status = ExpedienteStatus.BORRADOR
        if getattr(self, "created_at", None) is None:
            self.created_at = now
        if getattr(self, "updated_at", None) is None:
            self.updated_at = now

    def avanzar_estado(self, nuevo: ExpedienteStatus) -> None:
        """Avanza el estado del expediente siguiendo el flujo
        borrador -> en_curso -> completado."""
        orden = {
            ExpedienteStatus.BORRADOR: 0,
            ExpedienteStatus.EN_CURSO: 1,
            ExpedienteStatus.COMPLETADO: 2,
        }
        if orden[nuevo] > orden[self.status]:
            self.status = nuevo
            self.updated_at = datetime.now(UTC)

    def puede_completarse(self) -> bool:
        """True si todos los documentos aplicables están completados."""
        return all(
            self.documento_estado(clave) != DocumentoStatus.PENDIENTE.value
            for clave, _ in self.TODOS_LOS_DOCUMENTOS
        )
