from __future__ import annotations

import pytest

from shared.config.env_manager import EnvManager

pytestmark = pytest.mark.unit


@pytest.fixture
def config_path(tmp_path):
    path = tmp_path / "environments.yaml"
    path.write_text(
        """
defaults:
  timeout: 30
  retry_attempts: 3
  retry_backoff: 1.5

environments:
  local:
    app:
      base_url: http://localhost:8000
    external:
      base_url: ${EXTERNAL_BASE_URL}
""",
        encoding="utf-8",
    )
    return path


def test_get_service_config_merges_defaults(config_path):
    manager = EnvManager(env_name="local", config_path=config_path)
    config = manager.get_service_config("app")
    assert config["base_url"] == "http://localhost:8000"
    assert config["timeout"] == 30
    assert config["retry_attempts"] == 3


def test_get_service_config_raises_for_unknown_service(config_path):
    manager = EnvManager(env_name="local", config_path=config_path)
    with pytest.raises(KeyError, match="Service 'missing' not found"):
        manager.get_service_config("missing")


def test_unknown_environment_raises_keyerror(config_path):
    with pytest.raises(KeyError, match="unknown environment 'staging'"):
        EnvManager(env_name="staging", config_path=config_path)


def test_interpolates_env_var_in_string_values(config_path, monkeypatch):
    monkeypatch.setenv("EXTERNAL_BASE_URL", "https://external.example.com")
    manager = EnvManager(env_name="local", config_path=config_path)
    config = manager.get_service_config("external")
    assert config["base_url"] == "https://external.example.com"


def test_interpolation_leaves_placeholder_when_env_var_unset(config_path, monkeypatch):
    monkeypatch.delenv("EXTERNAL_BASE_URL", raising=False)
    manager = EnvManager(env_name="local", config_path=config_path)
    config = manager.get_service_config("external")
    assert config["base_url"] == "${EXTERNAL_BASE_URL}"


def test_env_name_defaults_to_app_env_var(config_path, monkeypatch):
    monkeypatch.setenv("APP_ENV", "local")
    manager = EnvManager(config_path=config_path)
    assert manager.env_name == "local"


def test_default_properties(config_path):
    manager = EnvManager(env_name="local", config_path=config_path)
    assert manager.timeout == 30
    assert manager.retry_attempts == 3
    assert manager.retry_backoff == 1.5
