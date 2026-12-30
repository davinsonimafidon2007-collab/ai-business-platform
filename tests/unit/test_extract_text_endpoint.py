"""Tests del endpoint POST /manual-candidates/{id}/extract-text (Fase 3)."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.v1 import manual_candidates as manual_candidates_module
from app.api.v1.dependencies import get_db_session, get_vision_provider
from app.dependencies.auth import get_current_user
from app.main import app
from app.models.user import User

client = TestClient(app)


def _make_candidate() -> SimpleNamespace:
    return SimpleNamespace(
        id="candidate-1",
        session_id="session-1",
        source="web",
        original_url=None,
        extraction_status="EXTRACTED",
        deduplication_status=None,
        extracted={
            "brand": {"value": "BMW", "status": "extracted", "confidence": 0.9, "basis": "texto", "source": "llm"},
            "model": {"value": "320d", "status": "extracted", "confidence": 0.9, "basis": "texto", "source": "llm"},
            "price": {"value": 18000.0, "status": "extracted", "confidence": 0.9, "basis": "texto", "source": "llm"},
        },
        economics={},
        _economics_json="{}",
        images=[],
        created_at="2026-01-01T00:00:00Z",
        updated_at="2026-01-01T00:00:00Z",
    )


@pytest.fixture
def override_extract_deps() -> None:
    current_user = User(id="user-1", email="test@example.com", hashed_password="x")

    async def _get_current_user() -> User:
        return current_user

    async def _get_vision_provider():
        return MagicMock()

    async def _override_get_db_session():
        session = AsyncMock(spec=AsyncSession)
        yield session

    app.dependency_overrides[get_current_user] = _get_current_user
    app.dependency_overrides[get_vision_provider] = _get_vision_provider
    app.dependency_overrides[get_db_session] = _override_get_db_session
    yield
    app.dependency_overrides.clear()


def test_extract_text_returns_200(override_extract_deps: None) -> None:
    fake_extraction = {
        "status": "EXTRACTED",
        "provider": "mock",
        "fields": {
            "brand": {"value": "BMW", "status": "extracted", "confidence": 0.9},
            "model": {"value": "320d", "status": "extracted", "confidence": 0.9},
            "price": {"value": 18000.0, "status": "extracted", "confidence": 0.9},
        },
    }

    candidate = _make_candidate()

    with patch.object(
        manual_candidates_module, "_owned", return_value=candidate
    ), patch(
        "app.api.v1.manual_candidates.extract_text_listing",
        return_value=fake_extraction,
    ):
        response = client.post(
            "/api/v1/manual-candidates/candidate-1/extract-text",
            json={"text": "BMW 320d año 2018, 80000 km, precio 18000 euros"},
        )

    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "EXTRACTED"
    assert data["provider"] == "mock"
    assert data["candidate"]["id"] == "candidate-1"
    assert data["candidate"]["extraction_status"] == "EXTRACTED"


def test_extract_text_empty_text_returns_422(override_extract_deps: None) -> None:
    response = client.post(
        "/api/v1/manual-candidates/candidate-1/extract-text",
        json={"text": ""},
    )
    assert response.status_code == 422
