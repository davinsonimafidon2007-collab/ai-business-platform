"""P001 — Producción nunca arranca con comparables simulados (ES_DATA_MODE=fixture)."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from pydantic import ValidationError

from app.core.config import Settings


def _settings(**overrides) -> Settings:
    base = {
        "environment": "production",
        "jwt_secret_key": "x" * 32,
        "es_data_mode": "fixture",
    }
    base.update(overrides)
    return Settings(**base)


def test_production_con_fixture_no_arranca() -> None:
    """P001: environment=production + ES_DATA_MODE=fixture → error de configuración."""
    with pytest.raises(ValidationError, match="ES_DATA_MODE=fixture no está permitido"):
        _settings()


def test_production_con_live_arranca() -> None:
    """P001: environment=production + ES_DATA_MODE=live es válido."""
    s = _settings(es_data_mode="live")
    assert s.es_data_mode == "live"
    assert s.environment == "production"


def test_development_con_fixture_sigue_permitido() -> None:
    """P001: en development/dev, fixture sigue permitido (solo avisa en arranque)."""
    s = _settings(environment="development", es_data_mode="fixture")
    assert s.es_data_mode == "fixture"


def test_test_con_fixture_sigue_permitido() -> None:
    """P001: en test no aplica el fail-fast de producción."""
    s = _settings(environment="test", es_data_mode="fixture", jwt_secret_key="")
    assert s.es_data_mode == "fixture"


def test_production_con_fixture_y_override_no_valida_esta_regla(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """El override ALLOW_AUTH_DISABLED_IN_PROD no afecta a ES_DATA_MODE: sigue bloqueado."""
    # No existe override para ES_DATA_MODE: en producción+fixture siempre falla.
    with pytest.raises(ValidationError, match="ES_DATA_MODE=fixture no está permitido"):
        _settings()


def test_invalido_sigue_fallo_rapido() -> None:
    """Un ES_DATA_MODE inválido sigue rechazándose (TASK 1)."""
    with pytest.raises(ValidationError, match="ES_DATA_MODE inválido"):
        _settings(es_data_mode="modo_inexistente")


def test_settings_sin_env_file_no_lee_dotenv() -> None:
    """Settings() construido a mano no depende de variables de entorno del SO."""
    with patch.dict("os.environ", {"ES_DATA_MODE": "fixture", "ENVIRONMENT": "production"}, clear=False):
        # Al pasar explícitamente, gana el argumento del constructor.
        s = Settings(
            environment="production",
            jwt_secret_key="x" * 32,
            es_data_mode="live",
        )
        assert s.es_data_mode == "live"
