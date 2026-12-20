from __future__ import annotations

import shlex
import subprocess as _subprocess
import sys
from contextlib import contextmanager
from typing import Iterator

from .model import AasshError, ConnectionErrorWithCode, SSHProfile

def _pkg():
    return sys.modules[__package__]

def _sp():
    return getattr(_pkg(), "subprocess", _subprocess)

def _console():
    return _pkg().console

@contextmanager
def connection_runner(client_name: str, not_found_msg: str) -> Iterator[None]:
    try:
        yield
    except _subprocess.CalledProcessError as e:
        raise ConnectionErrorWithCode(
            f"{client_name} connection failed (code {e.returncode})", e.returncode
        ) from e
    except KeyboardInterrupt as e:
        raise ConnectionErrorWithCode("Connection terminated by user", 130) from e
    except FileNotFoundError as e:
        raise AasshError(not_found_msg) from e

def check_mosh_installed(show_ok: bool = True, show_instructions: bool = True) -> bool:
    try:
        result = _sp().run(["mosh", "--version"], capture_output=True, text=True, check=False)
        if result.returncode != 0:
            if show_instructions:
                c = _console()
                c.print("[bold red]✗ Mosh check failed (non-zero exit code)[/bold red]")
                c.print("\n[yellow]Installation instructions:[/yellow]")
                c.print("  Ubuntu/Debian: [cyan]sudo apt install mosh[/cyan]")
                c.print("  macOS: [cyan]brew install mosh[/cyan]")
                c.print("  CentOS/RHEL: [cyan]sudo yum install mosh[/cyan]")
            return False
        version_line = result.stdout.split("\n")[0] if result.stdout else "Unknown version"
        if show_ok:
            _console().print(f"[bold green]✓ Mosh is installed: {version_line}[/bold green]")
        return True
    except FileNotFoundError:
        if show_instructions:
            c = _console()
            c.print("[bold red]✗ Mosh is not installed or not in PATH[/bold red]")
            c.print("\n[yellow]Installation instructions:[/yellow]")
            c.print("  Ubuntu/Debian: [cyan]sudo apt install mosh[/cyan]")
            c.print("  macOS: [cyan]brew install mosh[/cyan]")
            c.print("  CentOS/RHEL: [cyan]sudo yum install mosh[/cyan]")
        return False

def ensure_mosh_available() -> None:
    if not check_mosh_installed(show_ok=False, show_instructions=False):
        raise AasshError(
            "Mosh profile selected but mosh is not installed. "
            "Run 'aassh --check-mosh' for installation guidance."
        )

def run_ssh(profile: SSHProfile) -> None:
    cmd = ["ssh", "-o", "StrictHostKeyChecking=yes", *profile.ssh_args(), profile.connection_string()]
    c = _console()
    c.print(f"\n🚀 [bold green]Connecting via SSH to [cyan]{profile.name}[/cyan]...[/bold green]")
    c.print(f"🔗 [yellow]{' '.join(shlex.quote(str(arg)) for arg in cmd)}[/yellow]\n")
    with connection_runner("SSH", "SSH client not found! Please ensure OpenSSH is installed."):
        _sp().run(cmd, check=True)

def run_mosh(profile: SSHProfile) -> None:
    cmd = ["mosh"]
    ssh_cmd_list = ["ssh", *profile.ssh_args()]
    cmd.extend(["--ssh", " ".join(shlex.quote(arg) for arg in ssh_cmd_list)])
    if profile.mosh_args:
        cmd.extend(profile.mosh_args)
    if profile.mosh_port_range:
        cmd.extend(["--port", profile.mosh_port_range])
    cmd.append(profile.connection_string())

    c = _console()
    c.print(f"\n🛜 [bold green]Connecting via Mosh to [cyan]{profile.name}[/cyan]...[/bold green]")
    c.print(f"📡 [yellow]{' '.join(shlex.quote(str(arg)) for arg in cmd)}[/yellow]")
    c.print("[dim]Mosh provides better connectivity for unstable networks[/dim]\n")
    with connection_runner(
        "Mosh",
        "Mosh client not found! Please ensure Mosh is installed:\n"
        "  Ubuntu/Debian: [cyan]sudo apt install mosh[/cyan]\n"
        "  macOS: [cyan]brew install mosh[/cyan]",
    ):
        _sp().run(cmd, check=True)

def run_connection(profile: SSHProfile) -> None:
    if profile.use_mosh:
        ensure_mosh_available()
        run_mosh(profile)
    else:
        run_ssh(profile)
