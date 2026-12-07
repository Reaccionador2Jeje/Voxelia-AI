"""Provider/model presets and environment-only overrides for Voxelia AI."""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlsplit


DEFAULT_CONFIG = Path(__file__).resolve().parents[1] / "config" / "models.json"


@dataclass(frozen=True)
class ModelConfig:
    provider: str
    display_name: str
    model: str
    base_url: str
    api_key: str | None = None

    def safe_dict(self) -> dict[str, str | None]:
        """Return configuration safe for display; never reveal API keys."""
        return {
            "provider": self.provider,
            "display_name": self.display_name,
            "model": self.model,
            "base_url": self.base_url,
            "api_key": "configured" if self.api_key else None,
        }


def _validate_base_url(url: str) -> str:
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("base_url must be an absolute http(s) URL")
    host = (parsed.hostname or "").lower()
    local = host in {"localhost", "127.0.0.1", "::1"}
    if parsed.scheme != "https" and not local:
        raise ValueError("base_url must use HTTPS unless it points to localhost")
    if parsed.username or parsed.password or parsed.query or parsed.fragment:
        raise ValueError("base_url must not contain credentials, query parameters, or fragments")
    return url.rstrip("/")


def load_model_config(provider: str | None = None, *, environ=None, config_path: Path = DEFAULT_CONFIG) -> ModelConfig:
    """Load a named provider preset, then apply optional env overrides.

    API credentials are read only at runtime from VOXELIA_API_KEY and are
    deliberately excluded from serialization, logs, blueprints, and game packs.
    """
    env = os.environ if environ is None else environ
    data = json.loads(Path(config_path).read_text(encoding="utf-8"))
    selected = (provider or env.get("VOXELIA_PROVIDER") or data["active_provider"]).strip().lower()
    try:
        preset = data["providers"][selected]
    except KeyError as exc:
        raise ValueError(f"unknown model provider: {selected}") from exc

    model = env.get(preset.get("model_env", ""), preset["model"]).strip()
    base_url = env.get(preset.get("base_url_env", ""), preset["base_url"]).strip()
    if not model or model.startswith("YOUR_"):
        raise ValueError(f"set a real model ID for provider '{selected}' using {preset.get('model_env', 'model')}")
    if len(model) > 200 or any(ch.isspace() for ch in model):
        raise ValueError("model ID must be a non-empty identifier without whitespace")

    return ModelConfig(
        provider=selected,
        display_name=preset["display_name"],
        model=model,
        base_url=_validate_base_url(base_url),
        api_key=env.get(preset.get("api_key_env", "VOXELIA_API_KEY")) or None,
    )


def list_model_presets(*, config_path: Path = DEFAULT_CONFIG) -> list[dict[str, str]]:
    """List preset details without revealing any runtime credentials."""
    data = json.loads(Path(config_path).read_text(encoding="utf-8"))
    return [
        {"provider": key, "display_name": value["display_name"], "model": value["model"], "base_url": value["base_url"]}
        for key, value in data["providers"].items()
    ]
