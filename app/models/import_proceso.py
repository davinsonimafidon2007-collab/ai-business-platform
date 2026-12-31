"""Proceso de importación de 9 pasos (Fase 3.0, Epic 2).

Modelo que da seguimiento al proceso de verificación e importación de un
vehículo, organizado en los 9 pasos del flujo de importación DE → ES:

1. Buscar el coche
2. Mirar y probar el coche
3. Papeles en Alemania
4. La factura
5. Pagar y traerlo
6. ITV en España
7. Impuestos
8. Matricular en la DGT
9. Placas y seguro

Cada paso tiene un checklist de comprobaciones, preguntas para hacer al
vendedor en alemán (copiables), alertas de estafa y una opción "Necesito
ayuda" por fase. Complementa el expediente de documentos
(ImportExpediente): los documentos son "qué papel necesito", los pasos son
"qué hacer en cada fase". No se reemplazan, se unen.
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


class ProcesoStatus(str, Enum):
    """Estado general del proceso de importación."""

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


class CheckboxStatus(str, Enum):
    """Estado de una comprobación individual dentro de un paso."""

    PENDIENTE = "pendiente"
    COMPLETADO = "completado"

    @property
    def label_es(self) -> str:
        return {
            self.PENDIENTE: "Pendiente",
            self.COMPLETADO: "Completado",
        }[self]


class ImportProcess(Base):
    """Proceso de importación de 9 pasos asociado a un candidato manual.

    Un proceso por candidato (unique en candidate_id). Cada paso guarda sus
    comprobaciones como JSON, y a nivel proceso se guarda qué fases requieren
    ayuda profesional ("Necesito ayuda").
    """

    __tablename__ = "import_procesos"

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
    """Candidato manual al que pertenece este proceso."""

    status: Mapped[ProcesoStatus] = mapped_column(
        SAEnum(
            ProcesoStatus,
            name="proceso_status",
            values_callable=lambda e: [s.value for s in e],
        ),
        default=ProcesoStatus.BORRADOR,
        server_default=ProcesoStatus.BORRADOR.value,
        nullable=False,
    )
    """Estado general del proceso."""

    _pasos_json: Mapped[str | None] = mapped_column("pasos_json", Text, nullable=True)
    """Checklist de los 9 pasos como JSON:

    {
      "buscar": {
        "etiqueta": "Buscar el coche",
        "estado": "pendiente",
        "fecha": null,
        "notas": null,
        "checkboxes": [
          {"id": "portal", "texto": "Has elegido el coche en mobile.de o AutoScout24", "completado": false},
          ...
        ],
        "preguntas_aleman": [
          {"es": "¿Sigue disponible?", "de": "Ist das Fahrzeug noch verfügbar?"},
          ...
        ],
        "alertas": [
          "Te meten prisa o piden señal antes de enseñarte los papeles."
        ]
      },
      ...
    }
    """

    _ayuda_por_fase_json: Mapped[str | None] = mapped_column(
        "ayuda_por_fase_json", Text, nullable=True
    )
    """Fases para las que el usuario ha marcado "Necesito ayuda":

    {
      "buscar": true,
      "papeles": false,
      ...
    }
    """

    fecha_limite: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    """Fecha límite opcional para completar el proceso."""

    notas_globales: Mapped[str | None] = mapped_column(Text, nullable=True)
    """Notas libres del proceso."""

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
        "ManualCandidate", back_populates="import_proceso"
    )

    # ------------------------------------------------------------------
    # Pasos del proceso (claves y etiquetas, en orden)
    # ------------------------------------------------------------------

    PASOS: tuple[tuple[str, str], ...] = (
        ("buscar", "1. Buscar el coche"),
        ("probar", "2. Mirar y probar el coche"),
        ("papeles", "3. Papeles en Alemania"),
        ("factura", "4. La factura"),
        ("pagar_traer", "5. Pagar y traerlo"),
        ("itv", "6. ITV en España"),
        ("impuestos", "7. Impuestos"),
        ("matricular", "8. Matricular en la DGT"),
        ("placas_seguro", "9. Placas y seguro"),
    )

    @property
    def pasos(self) -> dict[str, dict[str, Any]]:
        try:
            value = json.loads(self._pasos_json or "{}")
            return value if isinstance(value, dict) else {}
        except (TypeError, json.JSONDecodeError):
            return {}

    @pasos.setter
    def pasos(self, value: dict[str, dict[str, Any]]) -> None:
        self._pasos_json = json.dumps(value, ensure_ascii=False, default=str)

    @property
    def ayuda_por_fase(self) -> dict[str, bool]:
        try:
            value = json.loads(self._ayuda_por_fase_json or "{}")
            return value if isinstance(value, dict) else {}
        except (TypeError, json.JSONDecodeError):
            return {}

    @ayuda_por_fase.setter
    def ayuda_por_fase(self, value: dict[str, bool]) -> None:
        self._ayuda_por_fase_json = json.dumps(value, ensure_ascii=False, default=str)

    def paso_estado(self, clave: str) -> str:
        """Devuelve el estado de un paso concreto."""
        return (self.pasos.get(clave) or {}).get("estado", CheckboxStatus.PENDIENTE.value)

    def paso_fecha(self, clave: str) -> str | None:
        return (self.pasos.get(clave) or {}).get("fecha")

    def paso_notas(self, clave: str) -> str | None:
        return (self.pasos.get(clave) or {}).get("notas")

    def paso_checkboxes(self, clave: str) -> list[dict[str, Any]]:
        return (self.pasos.get(clave) or {}).get("checkboxes", [])

    def paso_preguntas(self, clave: str) -> list[dict[str, str]]:
        return (self.pasos.get(clave) or {}).get("preguntas_aleman", [])

    def paso_alertas(self, clave: str) -> list[str]:
        return (self.pasos.get(clave) or {}).get("alertas", [])

    def fase_ayuda(self, clave: str) -> bool:
        """True si el usuario ha marcado "Necesito ayuda" para esta fase."""
        return bool(self.ayuda_por_fase.get(clave, False))

    def progreso(self) -> float:
        """Porcentaje de comprobaciones completadas (0-100)."""
        total = 0
        completadas = 0
        for clave, _ in self.PASOS:
            for cb in self.paso_checkboxes(clave):
                total += 1
                if cb.get("completado"):
                    completadas += 1
        if total == 0:
            return 0.0
        return round(completadas / total * 100, 2)

    def pasos_pendientes(self) -> list[str]:
        """Claves de pasos que aún tienen comprobaciones pendientes."""
        pendientes: list[str] = []
        for clave, _ in self.PASOS:
            cbs = self.paso_checkboxes(clave)
            if cbs and not all(cb.get("completado") for cb in cbs):
                pendientes.append(clave)
        return pendientes

    def puede_completarse(self) -> bool:
        """True si todos los pasos tienen todas sus comprobaciones completadas."""
        return all(
            all(cb.get("completado") for cb in self.paso_checkboxes(clave))
            for clave, _ in self.PASOS
        )

    def __init__(self, **kwargs: Any) -> None:
        super().__init__(**kwargs)

        now = datetime.now(UTC)
        if getattr(self, "id", None) is None:
            self.id = str(uuid4())
        if getattr(self, "status", None) is None:
            self.status = ProcesoStatus.BORRADOR
        if getattr(self, "created_at", None) is None:
            self.created_at = now
        if getattr(self, "updated_at", None) is None:
            self.updated_at = now

    def avanzar_estado(self, nuevo: ProcesoStatus) -> None:
        """Avanza el estado del proceso siguiendo el flujo
        borrador -> en_curso -> completado."""
        orden = {
            ProcesoStatus.BORRADOR: 0,
            ProcesoStatus.EN_CURSO: 1,
            ProcesoStatus.COMPLETADO: 2,
        }
        if orden[nuevo] > orden[self.status]:
            self.status = nuevo
            self.updated_at = datetime.now(UTC)
