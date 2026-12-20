from __future__ import annotations

import os
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional

class AasshError(Exception):
    pass

class AasshExitError(AasshError):
    def __init__(self, message: str, code: int = 1):
        super().__init__(message)
        self.code = code

class ConfigError(AasshError):
    pass

class ConnectionErrorWithCode(AasshExitError):
    pass

@dataclass
class SSHProfile:
    name: str
    host: str
    user: Optional[str] = None
    port: Optional[int] = None
    key: Optional[str] = None
    description: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    use_mosh: bool = False
    mosh_args: List[str] = field(default_factory=list)
    mosh_port_range: Optional[str] = None

    def connection_string(self) -> str:
        return f"{self.user}@{self.host}" if self.user else self.host

    def ssh_args(self) -> List[str]:
        args: List[str] = []
        if self.port:
            args.extend(["-p", str(self.port)])
        if self.key:
            args.extend(["-i", os.path.expanduser(self.key)])
        return args

    def to_dict(self) -> Dict[str, Any]:
        data = asdict(self)
        del data["name"]
        return {k: v for k, v in data.items() if v not in [None, []]}

    def validate(self) -> bool:
        from .ui import console

        if not self.host:
            console.print(f"[red]Error: Host missing for profile '{self.name}'[/red]")
            return False

        if self.port and not (0 < self.port <= 65535):
            console.print(f"[red]Error: Invalid port number for profile '{self.name}'[/red]")
            return False

        if self.key:
            expanded_key = Path(os.path.expanduser(self.key))
            if not expanded_key.exists():
                console.print(
                    f"[red]Error: SSH key not found for profile '{self.name}': {expanded_key}[/red]"
                )
                return False

        if self.mosh_port_range and not self._validate_mosh_port_range():
            return False

        return True

    def _validate_mosh_port_range(self) -> bool:
        from .ui import console

        if not self.mosh_port_range:
            return True
        try:
            if ":" in self.mosh_port_range:
                start_s, end_s = self.mosh_port_range.split(":", 1)
                start, end = int(start_s), int(end_s)
                if not (0 < start <= 65535 and 0 < end <= 65535 and start < end):
                    raise ValueError("Invalid port range")
            else:
                port = int(self.mosh_port_range)
                if not (0 < port <= 65535):
                    raise ValueError("Invalid port")
        except (ValueError, AttributeError):
            console.print(
                f"[red]Error: Invalid Mosh port range for profile '{self.name}': {self.mosh_port_range}[/red]"
            )
            console.print("[yellow]Use format: 60000:61000 or single port[/yellow]")
            return False
        return True
