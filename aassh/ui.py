from __future__ import annotations

from typing import Any

class _LazyConsole:
    _real: Any = None

    def _get(self) -> Any:
        if self._real is None:
            from rich.console import Console

            self._real = Console()
        return self._real

    def print(self, *args: Any, **kwargs: Any) -> Any:
        return self._get().print(*args, **kwargs)

    def __getattr__(self, name: str) -> Any:
        return getattr(self._get(), name)

class _LazyConfirm:
    def ask(self, *args: Any, **kwargs: Any) -> Any:
        from rich.prompt import Confirm

        return Confirm.ask(*args, **kwargs)

class _LazyPrompt:
    def ask(self, *args: Any, **kwargs: Any) -> Any:
        from rich.prompt import Prompt

        return Prompt.ask(*args, **kwargs)

console = _LazyConsole()
Confirm = _LazyConfirm()
Prompt = _LazyPrompt()

def panel(*args: Any, **kwargs: Any) -> Any:
    from rich.panel import Panel

    return Panel(*args, **kwargs)

def table(*args: Any, **kwargs: Any) -> Any:
    from rich.table import Table

    return Table(*args, **kwargs)

def text(*args: Any, **kwargs: Any) -> Any:
    from rich.text import Text

    return Text(*args, **kwargs)
