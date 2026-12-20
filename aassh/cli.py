from __future__ import annotations

import argparse
import shlex
import sys
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

from .config import CONFIG_DIR, CONFIG_FILE, SAMPLE_CONFIG, VERSION
from .model import AasshError, AasshExitError, ConfigError, SSHProfile
from .ui import panel, table, text

def _pkg():
    return sys.modules[__package__]

def error_exit(message: str, code: int = 1) -> None:
    _pkg().console.print(f"[bold red]Error:[/bold red] {message}")
    sys.exit(code)

def display_profile_table(profiles: Dict[str, SSHProfile]) -> None:
    c = _pkg().console
    if not profiles:
        c.print("[yellow]No profiles found.[/yellow]")
        return

    t = table(
        title="\n📡 [bold green]Available SSH/Mosh Profiles[/bold green]",
        show_header=True,
        header_style="bold magenta",
        expand=True,
    )
    t.add_column("Name", style="cyan", width=20)
    t.add_column("Type", style="blue", width=8)
    t.add_column("Connection", style="yellow")
    t.add_column("Description", style="white")
    t.add_column("Tags", style="green")

    for name, profile in sorted(profiles.items()):
        conn_str = profile.connection_string()
        if profile.port:
            conn_str += f":{profile.port}"
        tags = ", ".join(profile.tags) if profile.tags else "-"
        desc = profile.description or "No description"
        ctype = text("🛜 Mosh", style="bold blue") if profile.use_mosh else text("🔗 SSH", style="bold green")
        t.add_row(f"[bold]{name}[/bold]", ctype, conn_str, desc, tags)

    c.print(t)
    c.print(f"[dim]Total profiles: {len(profiles)}[/dim]\n")

def filter_profiles(profiles: Dict[str, SSHProfile], filter_str: str) -> Dict[str, SSHProfile]:
    if not filter_str:
        return profiles
    needle = filter_str.lower()
    return {
        name: profile
        for name, profile in profiles.items()
        if needle in name.lower()
        or needle in (profile.description or "").lower()
        or any(needle in tag.lower() for tag in profile.tags)
    }

def interactive_select(profiles: Dict[str, SSHProfile], filter_str: Optional[str] = None) -> None:
    c = _pkg().console
    prompt = _pkg().Prompt

    if not profiles:
        error_exit("No profiles found. Use 'aassh --add' to create one.")

    if not filter_str:
        filter_str = prompt.ask("[dim]Filter by name, description or tag (optional)[/dim]", default="")

    profiles_to_display = filter_profiles(profiles, filter_str)
    if not profiles_to_display:
        if filter_str:
            c.print(f"\n[yellow]No profiles found matching '[bold]{filter_str}[/bold]'.[/yellow]")
        return

    display_profile_table(profiles_to_display)
    choices = sorted(profiles_to_display.keys())

    if len(choices) == 1:
        choice = choices[0]
        c.print(f"[green]Auto-selecting the only matching profile: {choice}[/green]")
        if confirm.ask("Connect to this profile?", default=True):
            _pkg().run_connection(profiles_to_display[choice])
        return

    try:
        choice = prompt.ask("🔍 Select profile", choices=choices, show_choices=False)
        if choice in profiles_to_display:
            _pkg().run_connection(profiles_to_display[choice])
        else:
            error_exit("Invalid selection!")
    except KeyboardInterrupt:
        c.print("\n[bold yellow]Selection cancelled by user[/bold yellow]")

def get_profile_input(existing_profile: Optional[SSHProfile] = None) -> Dict[str, Any]:
    prompt = _pkg().Prompt
    confirm = _pkg().Confirm
    defaults: Dict[str, Any] = asdict(existing_profile) if existing_profile else {}

    name: str = prompt.ask("Profile Name", default=defaults.get("name", ""))
    if not name:
        raise AasshError("Profile name cannot be empty.")

    host: str = prompt.ask("Host", default=defaults.get("host", ""))
    if not host:
        raise AasshError("Host cannot be empty.")

    user: Optional[str] = prompt.ask("User (optional)", default=defaults.get("user") or "") or None

    port_str: str = prompt.ask("Port (optional, default: 22)", default=str(defaults.get("port") or ""))
    port: Optional[int] = None
    if port_str:
        try:
            port = int(port_str)
        except ValueError as e:
            raise AasshError(f"Invalid port number: '{port_str}'. Port must be an integer.") from e

    key: Optional[str] = prompt.ask("SSH Key Path (optional, e.g., ~/.ssh/id_rsa)", default=defaults.get("key") or "") or None
    description: Optional[str] = prompt.ask("Description (optional)", default=defaults.get("description") or "") or None

    default_tags = ", ".join(defaults.get("tags", []))
    tags_str: str = prompt.ask("Tags (optional, comma-separated)", default=default_tags)
    tags: List[str] = [tag.strip() for tag in tags_str.split(",") if tag.strip()] if tags_str else []

    use_mosh: bool = confirm.ask("Use Mosh?", default=defaults.get("use_mosh", False))

    mosh_args: List[str] = []
    mosh_port_range: Optional[str] = None
    if use_mosh:
        default_mosh_args = " ".join(defaults.get("mosh_args", []))
        mosh_args_str = prompt.ask("Mosh args (optional, space-separated)", default=default_mosh_args)
        if mosh_args_str:
            try:
                mosh_args = shlex.split(mosh_args_str)
            except ValueError as e:
                raise AasshError(f"Invalid mosh args: {e}") from e
        mosh_port_range = prompt.ask(
            "Mosh UDP port range (optional, e.g., 60000:61000)",
            default=defaults.get("mosh_port_range") or "",
        ) or None

    return {
        "name": name,
        "host": host,
        "user": user,
        "port": port,
        "key": key,
        "description": description,
        "tags": tags,
        "use_mosh": use_mosh,
        "mosh_args": mosh_args,
        "mosh_port_range": mosh_port_range,
    }

def add_profile(profiles: Dict[str, SSHProfile]) -> None:
    c = _pkg().console
    c.print(panel("[bold green]Add New SSH Profile[/bold green]", expand=False))

    input_data = get_profile_input()
    name = input_data["name"]
    if name in profiles:
        raise AasshError(f"Profile '{name}' already exists.")

    new_profile = SSHProfile(**input_data)
    if not new_profile.validate():
        raise AasshError("Profile validation failed. Aborting.")

    profiles[name] = new_profile
    _pkg().save_config(profiles)
    c.print(f"[bold green]✓ Profile '{name}' added successfully.[/bold green]")

def edit_profile(profiles: Dict[str, SSHProfile], name: str) -> None:
    c = _pkg().console
    confirm = _pkg().Confirm
    if name not in profiles:
        raise AasshError(f"Profile '{name}' not found.")

    c.print(panel(f"[bold green]Edit Profile: {name}[/bold green]", expand=False))
    input_data = get_profile_input(profiles[name])
    input_data["name"] = name

    updated_profile = SSHProfile(**input_data)
    if not updated_profile.validate():
        raise AasshError("Profile validation failed. Aborting.")

    profiles[name] = updated_profile
    _pkg().save_config(profiles)
    c.print(f"[bold green]✓ Profile '{name}' updated successfully.[/bold green]")
    _ = confirm  # keep patch point stable

def delete_profile(profiles: Dict[str, SSHProfile], name: str) -> None:
    c = _pkg().console
    confirm = _pkg().Confirm
    if name not in profiles:
        raise AasshError(f"Profile '{name}' not found.")

    if confirm.ask(f"Are you sure you want to delete profile '{name}'?", default=False):
        del profiles[name]
        _pkg().save_config(profiles)
        c.print(f"[bold green]✓ Profile '{name}' deleted.[/bold green]")
    else:
        c.print("[yellow]Deletion cancelled.[/yellow]")

def show_version() -> None:
    _pkg().console.print(
        panel(
            f"[bold green]AASSH v{VERSION}[/bold green]\n\n"
            "📖 GitHub: [underline blue]https://github.com/C0dWiz/aassh[/underline blue]\n"
            "🐛 Report Issues: [underline blue]https://github.com/C0dWiz/aassh/issues[/underline blue]",
            title="Version Information",
            border_style="green",
        )
    )

def create_sample_config() -> None:
    c = _pkg().console
    confirm = _pkg().Confirm
    config_file = _pkg().CONFIG_FILE
    config_dir = _pkg().CONFIG_DIR

    if config_file.exists():
        if not confirm.ask(
            f"[yellow]Config file {config_file} already exists. Overwrite?[/yellow]",
            default=False,
        ):
            c.print("[yellow]Operation cancelled.[/yellow]")
            return

    try:
        config_dir.mkdir(exist_ok=True, parents=True)
        with open(config_file, "w", encoding="utf-8") as f:
            f.write(SAMPLE_CONFIG)
        c.print(
            panel(
                f"[bold green]Sample configuration created:[/bold green] {config_file}\n"
                "[yellow]Please edit this file with your actual profiles.[/yellow]",
                title="Configuration Created",
                border_style="green",
            )
        )
    except Exception as e:
        raise ConfigError(f"Error creating sample config: {e}") from e

def export_profiles(profiles: Dict[str, SSHProfile], path_str: str) -> None:
    output_path = Path(path_str).expanduser()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    content = {"profiles": {name: profile.to_dict() for name, profile in sorted(profiles.items())}}
    import yaml  # type: ignore

    with open(output_path, "w", encoding="utf-8") as f:
        yaml.safe_dump(content, f, sort_keys=False, default_flow_style=False, allow_unicode=True)
    _pkg().console.print(f"[bold green]✓ Profiles exported to {output_path}[/bold green]")

def import_profiles(profiles: Dict[str, SSHProfile], path_str: str) -> None:
    input_path = Path(path_str).expanduser()
    if not input_path.exists():
        raise ConfigError(f"Import file not found: {input_path}")

    import yaml  # type: ignore

    try:
        with open(input_path, "r", encoding="utf-8") as f:
            config_data: Dict[str, Any] = yaml.safe_load(f) or {}
    except Exception as e:
        if e.__class__.__name__ == "YAMLError" or "yaml" in e.__class__.__module__.lower():
            raise ConfigError(f"Error parsing import YAML: {e}") from e
        raise

    incoming_profiles = config_data.get("profiles", {})
    if not isinstance(incoming_profiles, dict):
        raise ConfigError("Invalid import format: expected top-level 'profiles' map")

    imported_count = 0
    for name, settings in incoming_profiles.items():
        if settings is None:
            settings = {}
        profile = SSHProfile(name=name, **settings)
        if profile.validate():
            profiles[name] = profile
            imported_count += 1

    _pkg().save_config(profiles)
    _pkg().console.print(f"[bold green]✓ Imported {imported_count} profile(s) from {input_path}[/bold green]")

def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="AASSH - Another Awesome SSH Client with Mosh support",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("profile", nargs="?", help="Name of the profile to connect to.")
    group = parser.add_mutually_exclusive_group()
    group.add_argument("-l", "--list", action="store_true", help="List all available profiles.")
    group.add_argument("-i", "--interactive", action="store_true", help="Select profile interactively.")
    group.add_argument("--add", action="store_true", help="Add a new profile.")
    group.add_argument("--edit", metavar="P", help="Edit an existing profile.")
    group.add_argument("--delete", metavar="P", help="Delete a profile.")
    parser.add_argument("-f", "--filter", help="Filter profiles by name, description, or tag (used with -l or -i).")
    parser.add_argument("-v", "--version", action="store_true", help="Show version information.")
    parser.add_argument("--create-sample-config", action="store_true", help="Create a sample configuration file.")
    parser.add_argument("--check-mosh", action="store_true", help="Check if Mosh is installed and available.")
    parser.add_argument("--export", dest="export_path", metavar="FILE", help="Export all profiles to a YAML file.")
    parser.add_argument("--import", dest="import_path", metavar="FILE", help="Import profiles from a YAML file (upsert by name).")
    parser.add_argument(
        "--import-ssh-config",
        dest="import_ssh_config",
        metavar="FILE",
        nargs="?",
        const=str(Path.home() / ".ssh" / "config"),
        help="Import host aliases from OpenSSH config (default: ~/.ssh/config).",
    )
    try:
        import argcomplete  # type: ignore

        argcomplete.autocomplete(parser)
    except ImportError:
        pass
    return parser

def handle_args(args: argparse.Namespace) -> int:
    if args.version:
        _pkg().show_version()
        return 0
    if args.check_mosh:
        return 0 if _pkg().check_mosh_installed() else 1
    if args.create_sample_config:
        _pkg().create_sample_config()
        return 0

    profiles = _pkg().load_config()

    if args.import_path:
        _pkg().import_profiles(profiles, args.import_path)
        return 0
    if args.import_ssh_config:
        _pkg().import_from_ssh_config(profiles, args.import_ssh_config)
        return 0
    if args.export_path:
        _pkg().export_profiles(profiles, args.export_path)
        return 0
    if args.add:
        _pkg().add_profile(profiles)
        return 0
    if args.edit:
        _pkg().edit_profile(profiles, args.edit)
        return 0
    if args.delete:
        _pkg().delete_profile(profiles, args.delete)
        return 0

    if not profiles:
        _pkg().console.print(
            panel(
                "[bold yellow]No configuration found.[/bold yellow]\n\n"
                "Create a sample config with:\n"
                "  [cyan]aassh --create-sample-config[/cyan]\n\n"
                "Or add a new profile with:\n"
                "  [cyan]aassh --add[/cyan]",
                title="Welcome to AASSH!",
                border_style="yellow",
            )
        )
        return 0

    if args.list:
        _pkg().display_profile_table(_pkg().filter_profiles(profiles, args.filter or ""))
        return 0
    if args.interactive:
        _pkg().interactive_select(profiles, filter_str=args.filter)
        return 0
    if args.profile:
        if args.profile in profiles:
            _pkg().run_connection(profiles[args.profile])
        else:
            raise AasshExitError(f"Profile '{args.profile}' not found!", code=1)
        return 0

    _pkg().interactive_select(profiles, filter_str=args.filter)
    return 0

def main() -> int:
    parser = create_parser()
    args = parser.parse_args()
    return handle_args(args)
