"""Multi-environment config resolution (local/staging/prod).

Complements the real `.env`/`BASE_URL`/`DUMMYJSON_URL` wiring already used by
`myapp.config.Settings`.
"""

from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any

import yaml
from dotenv import load_dotenv

_DEFAULT_CONFIG_PATH = Path(__file__).resolve().parent / "environments.yaml"
_INTERP_RE = re.compile(r"\$\{([^}]+)\}")


class EnvManager:
    def __init__(self, env_name: str | None = None, config_path: str | Path | None = None) -> None:
        load_dotenv()
        self.env_name = env_name or os.getenv("APP_ENV", "local")
        self._raw = self._load(Path(config_path) if config_path else _DEFAULT_CONFIG_PATH)
        self._defaults: dict[str, Any] = self._raw.get("defaults", {})
        environments = self._raw.get("environments", {})
        if self.env_name not in environments:
            raise KeyError(f"unknown environment '{self.env_name}' (known: {sorted(environments)})")
        self._env_block: dict[str, Any] = environments[self.env_name]

    @staticmethod
    def _load(path: Path) -> dict[str, Any]:
        with open(path, encoding="utf-8") as f:
            return yaml.safe_load(f) or {}

    def get_service_config(self, service: str) -> dict[str, Any]:
        if service not in self._env_block:
            raise KeyError(
                f"Service '{service}' not found in env '{self.env_name}'. "
                f"Available: {sorted(self._env_block)}"
            )
        merged = {**self._defaults, **self._env_block[service]}
        return {key: self._interpolate(value) for key, value in merged.items()}

    def _interpolate(self, value: Any) -> Any:
        if isinstance(value, str):
            return _INTERP_RE.sub(lambda m: os.environ.get(m.group(1), m.group(0)), value)
        return value

    @property
    def timeout(self) -> float:
        return self._defaults.get("timeout", 30)

    @property
    def retry_attempts(self) -> int:
        return self._defaults.get("retry_attempts", 3)

    @property
    def retry_backoff(self) -> float:
        return self._defaults.get("retry_backoff", 1.5)
