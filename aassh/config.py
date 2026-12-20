from __future__ import annotations

import sys
from pathlib import Path
from typing import Any, Dict

from .model import ConfigError, SSHProfile

CONFIG_DIR = Path.home() / ".aassh"
CONFIG_FILE = CONFIG_DIR / "config.yml"
VERSION = "1.2.0"
MAX_CONFIG_SIZE_BYTES = 1024 * 1024

SAMPLE_CONFIG = """# AASSH Configuration
profiles:
  example:
    host: server.example.com
    user: username
    description: Example server
    tags:
      - dev
      - web

  prod-server:
    host: prod.example.com
    user: admin
    port: 2222
    key: ~/.ssh/prod_key
    description: Production server
    tags:
      - prod
      - critical

  mosh-server:
    host: mobile.example.com
    user: mobile_user
    use_mosh: true
    mosh_port_range: 60000:61000
    description: Server with Mosh for unstable connections
    tags:
      - mosh
      - mobile
"""


def _pkg():
    return sys.modules[__package__]


def _config_file() -> Path:
    return getattr(_pkg(), "CONFIG_FILE", CONFIG_FILE)


def _config_dir() -> Path:
    return getattr(_pkg(), "CONFIG_DIR", CONFIG_DIR)


def _yaml():
    import yaml  # type: ignore[import-untyped]

    return yaml


def _load_yaml_file(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    if path.stat().st_size > MAX_CONFIG_SIZE_BYTES:
        raise ConfigError(
            f"Config file is too large ({path.stat().st_size} bytes). "
            f"Max supported size: {MAX_CONFIG_SIZE_BYTES} bytes"
        )
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = _yaml().safe_load(f) or {}
    except Exception as e:
        if e.__class__.__name__ == "YAMLError" or "yaml" in e.__class__.__module__.lower():
            raise ConfigError(f"Error parsing YAML config: {e}") from e
        raise ConfigError(f"Error reading config file: {e}") from e
    return data if isinstance(data, dict) else {}


def load_config() -> Dict[str, SSHProfile]:
    config_data = _load_yaml_file(_config_file())
    raw_profiles = config_data.get("profiles", {})
    if not isinstance(raw_profiles, dict):
        return {}

    profiles: Dict[str, SSHProfile] = {}
    for name, settings in raw_profiles.items():
        try:
            if settings is None:
                settings = {}
            if not isinstance(settings, dict):
                raise ConfigError(f"Error in profile '{name}': settings must be a mapping")
            profile = SSHProfile(name=name, **settings)
            if profile.validate():
                profiles[name] = profile
        except TypeError as e:
            raise ConfigError(f"Error in profile '{name}': Unknown setting. {e}") from e
        except ConfigError:
            raise
        except Exception as e:
            raise ConfigError(f"Error creating profile '{name}': {e}") from e
    return profiles


def save_config(profiles: Dict[str, SSHProfile]) -> None:
    sorted_profiles = {name: profile.to_dict() for name, profile in sorted(profiles.items())}
    try:
        config_dir = _config_dir()
        config_file = _config_file()
        config_dir.mkdir(exist_ok=True, parents=True)
        existing_data = _load_yaml_file(config_file) if config_file.exists() else {}
        if not isinstance(existing_data, dict):
            existing_data = {}
        existing_data["profiles"] = sorted_profiles
        with open(config_file, "w", encoding="utf-8") as f:
            _yaml().safe_dump(
                existing_data,
                f,
                sort_keys=False,
                default_flow_style=False,
                allow_unicode=True,
            )
    except ConfigError:
        raise
    except Exception as e:
        raise ConfigError(f"Error saving config file: {e}") from e
