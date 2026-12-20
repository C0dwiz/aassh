from __future__ import annotations

import re
from pathlib import Path
from typing import Any, Dict, List, Optional

import sys

from .model import ConfigError, SSHProfile


def _pkg():
    return sys.modules[__package__]


def _is_plain_ssh_host(alias: str) -> bool:
    return "*" not in alias and "?" not in alias and "!" not in alias

def import_from_ssh_config(profiles: Dict[str, SSHProfile], ssh_config_path: str) -> None:
    path = Path(ssh_config_path).expanduser()
    if not path.exists():
        raise ConfigError(f"SSH config not found: {path}")

    try:
        text = path.read_text(encoding="utf-8")
    except Exception as e:
        raise ConfigError(f"Could not read SSH config: {e}") from e

    host_blocks: List[Dict[str, Any]] = []
    current: Optional[Dict[str, Any]] = None

    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        parts = re.split(r"\s+", line, maxsplit=1)
        if len(parts) != 2:
            continue

        key, value = parts[0].lower(), parts[1].strip()
        if key == "host":
            aliases = value.split()
            if len(aliases) != 1 or not _is_plain_ssh_host(aliases[0]):
                current = None
                continue
            current = {
                "name": aliases[0],
                "host": aliases[0],
                "user": None,
                "port": None,
                "key": None,
                "description": "Imported from ~/.ssh/config",
                "tags": ["imported"],
            }
            host_blocks.append(current)
            continue

        if not current:
            continue

        if key == "hostname":
            current["host"] = value
        elif key == "user":
            current["user"] = value
        elif key == "port":
            try:
                current["port"] = int(value)
            except ValueError:
                current["port"] = None
        elif key == "identityfile":
            current["key"] = value

    imported_count = 0
    for block in host_blocks:
        profile = SSHProfile(**block)
        if profile.validate():
            profiles[profile.name] = profile
            imported_count += 1

    _pkg().save_config(profiles)
    _pkg().console.print(f"[bold green]✓ Imported {imported_count} profile(s) from {path}[/bold green]")
