"""Tests del router del expediente de importación (Fase 3.0, Epic 1).

Endpoints: GET/POST /api/v1/import-expediente/{candidate_id},
PATCH /api/v1/import-expediente/{candidate_id}/documentos/{clave},
GET /api/v1/import-expediente/{candidate_id}/progreso.

No toca base de datos real: se hace override de get_db_session con un fake
en memoria y se inyecta un usuario local (auth desactivado por diseño).
"""

from __future__ import annotations

from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.api.v1.dependencies import get_db_session
from app.dependencies.auth import get_current_user
from app.main import app
from app.models.import_expediente import ExpedienteStatus, ImportExpediente
from app.models.user import User

client = TestClient(app)

CANDIDATE_ID = "cand-expediente-1"


class _FakeResult:
    """Resultado simulado de session.execute(select(...))."""

    def __init__(self, value) -> None:
        self._value = value

    def scalar_one_or_none(self):
        return self._value


class _FakeSession:
    """Sesión simulada que guarda un expediente en memoria."""

    def __init__(self, expediente: ImportExpediente | None) -> None:
        self.expediente = expediente
        self.added: list = []
        self.flush_count = 0

    async def execute(self, *args, **kwargs):
        return _FakeResult(self.expediente)

    async def flush(self, *args, **kwargs):
        self.flush_count += 1

    def add(self, obj) -> None:
        self.added.append(obj)
        if isinstance(obj, ImportExpediente) and self.expediente is None:
            self.expediente = obj


def _install_overrides(session: _FakeSession, user: User) -> None:
    app.dependency_overrides[get_db_session] = lambda: session
    app.dependency_overrides[get_current_user] = lambda: user


def _clear_overrides() -> None:
    app.dependency_overrides.clear()


def _expediente_en_borrador() -> ImportExpediente:
    return ImportExpediente(candidate_id=CANDIDATE_ID)


def _documento_por_clave(data: dict, clave: str) -> dict:
    return next(d for d in data["documentos"] if d["clave"] == clave)


@pytest.fixture(autouse=True)
def _clear_overrides_after_each_test():
    yield
    _clear_overrides()


def test_get_expediente_no_existente_retorna_404() -> None:
    user = User(id="user-1", email="test@example.com", hashed_password="x")
    _install_overrides(_FakeSession(None), user)
    try:
        response = client.get(f"/api/v1/import-expediente/{CANDIDATE_ID}")
        assert response.status_code == 404
    finally:
        _clear_overrides()


def test_crear_expediente_en_borrador() -> None:
    user = User(id="user-1", email="test@example.com", hashed_password="x")
    session = _FakeSession(None)
    _install_overrides(session, user)
    try:
        response = client.post(
            f"/api/v1/import-expediente/{CANDIDATE_ID}",
            json={"status": "borrador"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["candidate_id"] == CANDIDATE_ID
        assert data["status"] == ExpedienteStatus.BORRADOR.value
        assert data["status_label"] == "Borrador"
        assert data["progreso"] == 0.0
        assert data["documentos_pendientes"] == [
            clave for clave, _ in ImportExpediente.TODOS_LOS_DOCUMENTOS
        ]
        assert data["puede_completarse"] is False
        assert session.flush_count >= 1
        assert len(session.added) == 1
    finally:
        _clear_overrides()


def test_crear_expediente_con_estado_fecha_y_notas() -> None:
    user = User(id="user-1", email="test@example.com", hashed_password="x")
    session = _FakeSession(None)
    _install_overrides(session, user)
    try:
        response = client.post(
            f"/api/v1/import-expediente/{CANDIDATE_ID}",
            json={
                "status": "en_curso",
                "fecha_limite": "2026-02-15T00:00:00+01:00",
                "notas_globales": "Pendiente del COC del vendedor",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == ExpedienteStatus.EN_CURSO.value
        assert data["status_label"] == "En curso"
        assert data["fecha_limite"] == "2026-02-15T00:00:00+01:00"
        assert data["notas_globales"] == "Pendiente del COC del vendedor"
    finally:
        _clear_overrides()


def test_marcar_documento_completado_avanza_estado_a_en_curso() -> None:
    expediente = _expediente_en_borrador()
    user = User(id="user-1", email="test@example.com", hashed_password="x")
    _install_overrides(_FakeSession(expediente), user)
    try:
        response = client.patch(
            f"/api/v1/import-expediente/{CANDIDATE_ID}/documentos/teil_i",
            json={
                "estado": "completado",
                "fecha": "2026-01-10",
                "notas": "Recibido del vendedor alemán",
            },
        )
        assert response.status_code == 200
        data = response.json()
        # Al completar el primer documento desde borrador, el expediente pasa a en_curso
        assert data["status"] == ExpedienteStatus.EN_CURSO.value
        doc_teil_i = _documento_por_clave(data, "teil_i")
        assert doc_teil_i == {
            "clave": "teil_i",
            "etiqueta": "Teil I (documento de registro alemán)",
            "estado": "completado",
            "fecha": "2026-01-10",
            "notas": "Recibido del vendedor alemán",
        }
        assert data["progreso"] == 100.0  # 1 documento presente y completado
        assert "teil_i" not in data["documentos_pendientes"]
        assert len(data["documentos_pendientes"]) == 7
    finally:
        _clear_overrides()


def test_actualizar_documento_a_no_aplica_no_avanza_estado() -> None:
    expediente = _expediente_en_borrador()
    expediente.status = ExpedienteStatus.BORRADOR
    user = User(id="user-1", email="test@example.com", hashed_password="x")
    _install_overrides(_FakeSession(expediente), user)
    try:
        response = client.patch(
            f"/api/v1/import-expediente/{CANDIDATE_ID}/documentos/placas_exportacion",
            json={"estado": "no_aplica"},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == ExpedienteStatus.BORRADOR.value
        assert _documento_por_clave(data, "placas_exportacion")["estado"] == "no_aplica"
        assert "placas_exportacion" not in data["documentos_pendientes"]
    finally:
        _clear_overrides()


def test_progreso_con_documentos_completados() -> None:
    expediente = _expediente_en_borrador()
    expediente.documentos = {
        "teil_i": {"estado": "completado", "fecha": "2026-01-10", "notas": None},
        "coc": {"estado": "completado", "fecha": None, "notas": None},
        "factura_compra": {"estado": "pendiente", "fecha": None, "notas": None},
    }
    user = User(id="user-1", email="test@example.com", hashed_password="x")
    _install_overrides(_FakeSession(expediente), user)
    try:
        response = client.get(f"/api/v1/import-expediente/{CANDIDATE_ID}/progreso")
        assert response.status_code == 200
        data = response.json()
        assert data["candidate_id"] == CANDIDATE_ID
        assert data["progreso"] == 66.67  # 2 de 3 documentos presentes completados
        assert data["documentos_pendientes"] == [
            clave for clave, _ in ImportExpediente.TODOS_LOS_DOCUMENTOS
            if clave not in ("teil_i", "coc")
        ]
        assert data["puede_completarse"] is False
        assert data["status"] == ExpedienteStatus.BORRADOR.value
        assert data["documentos_total"] == len(ImportExpediente.TODOS_LOS_DOCUMENTOS) == 8
    finally:
        _clear_overrides()


def test_puede_completarse_cuando_todos_los_documentos_están_resueltos() -> None:
    expediente = _expediente_en_borrador()
    expediente.status = ExpedienteStatus.EN_CURSO
    expediente.documentos = {
        clave: {"estado": "completado", "fecha": None, "notas": None}
        for clave, _ in ImportExpediente.TODOS_LOS_DOCUMENTOS
    }
    user = User(id="user-1", email="test@example.com", hashed_password="x")
    _install_overrides(_FakeSession(expediente), user)
    try:
        response = client.get(f"/api/v1/import-expediente/{CANDIDATE_ID}/progreso")
        assert response.status_code == 200
        data = response.json()
        assert data["progreso"] == 100.0
        assert data["documentos_pendientes"] == []
        assert data["puede_completarse"] is True
    finally:
        _clear_overrides()


# TestClient relanza excepciones no manejadas del servidor por defecto;
# se usa una instancia con raise_server_exceptions=False para comprobar el 500.
_client_no_raise = TestClient(app, raise_server_exceptions=False)


def test_documento_con_estado_invalido_retorna_error() -> None:
    expediente = _expediente_en_borrador()
    user = User(id="user-1", email="test@example.com", hashed_password="x")
    _install_overrides(_FakeSession(expediente), user)
    try:
        response = _client_no_raise.patch(
            f"/api/v1/import-expediente/{CANDIDATE_ID}/documentos/coc",
            json={"estado": "estado_inexistente"},
        )
        # El servicio valida el estado y lanza ValueError; sin handler propio
        # FastAPI lo devuelve como error 500.
        assert response.status_code == 500
    finally:
        _clear_overrides()


def test_expediente_respuesta_incluye_fechas_isoformat() -> None:
    expediente = _expediente_en_borrador()
    expediente.created_at = datetime(2026, 1, 5, 10, 30, tzinfo=UTC)
    expediente.updated_at = datetime(2026, 1, 6, 12, 0, tzinfo=UTC)
    user = User(id="user-1", email="test@example.com", hashed_password="x")
    _install_overrides(_FakeSession(expediente), user)
    try:
        response = client.get(f"/api/v1/import-expediente/{CANDIDATE_ID}")
        assert response.status_code == 200
        data = response.json()
        assert data["created_at"] == "2026-01-05T10:30:00+00:00"
        assert data["updated_at"] == "2026-01-06T12:00:00+00:00"
    finally:
        _clear_overrides()
