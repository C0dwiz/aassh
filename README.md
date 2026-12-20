# aassh

A lightweight CLI for managing and launching SSH/Mosh connections by profile name.

`aassh` stores connection profiles in a local YAML file and provides a fast, interactive terminal workflow for selecting and connecting to hosts.

## Features

- **Profile-based connections** — connect with a short name instead of full SSH arguments
- **SSH and Mosh support** — use standard SSH or Mosh for unstable/mobile networks
- **Interactive selection** — browse profiles in a terminal table and filter by name, description, or tag
- **Profile management** — add, edit, and delete profiles from the CLI
- **Import/export** — back up profiles as YAML or import them into an existing config
- **OpenSSH import** — import host aliases from `~/.ssh/config`
- **Safe execution** — commands are executed without shell interpolation
- **Fast startup** — the rich terminal UI is loaded only when needed

## Requirements

- Python 3.8+
- OpenSSH client (`ssh`) for SSH connections
- [Mosh](https://mosh.org/) (optional, only for Mosh profiles)

## Installation

### Install from source (recommended)

```bash
git clone https://github.com/C0dWiz/aassh.git
cd aassh
bash install.sh
```

The installer creates:

- an isolated virtual environment at `~/.local/share/aassh/venv`
- a launcher at `~/.local/bin/aassh`

If `~/.local/bin` is not in your `PATH`, add it:

```bash
export PATH="$PATH:$HOME/.local/bin"
```

### Install with pip

```bash
python3 -m pip install .
```

### Run without installing

```bash
python3 -m aassh --help
```

## Usage

```bash
# Launch interactive profile selection
aassh

# List all profiles
aassh --list

# Filter profiles (works with --list or interactive mode)
aassh --list --filter production
aassh --interactive --filter mosh

# Connect to a profile directly
aassh my-server

# Manage profiles
aassh --add
aassh --edit my-server
aassh --delete my-server

# Import/export profiles
aassh --export ./backup.yml
aassh --import ./backup.yml

# Import hosts from OpenSSH config
aassh --import-ssh-config
aassh --import-ssh-config ~/.ssh/config

# Create a sample config
aassh --create-sample-config

# Check Mosh availability
aassh --check-mosh

# Show version
aassh --version
```

## Configuration

Profiles are stored in:

```text
~/.aassh/config.yml
```

Example configuration:

```yaml
profiles:
  home-server:
    host: 192.168.1.100
    user: pi
    port: 2222
    description: Raspberry Pi home server
    tags: [raspberry, home]

  aws-prod:
    host: ec2-12-34-56-78.us-west-2.compute.amazonaws.com
    user: ubuntu
    key: ~/.ssh/aws-prod.pem
    description: Production web server
    tags: [aws, production]

  mobile-server:
    host: mobile.example.com
    user: mobile_user
    use_mosh: true
    mosh_port_range: 60000:61000
    description: Mobile connection over Mosh
    tags: [mosh, mobile]
```

### Profile fields

| Field | Type | Description |
|---|---|---|
| `host` | string | Target host (required) |
| `user` | string | SSH username |
| `port` | integer | SSH port |
| `key` | string | Path to SSH private key |
| `description` | string | Human-readable description |
| `tags` | list[string] | Tags used for filtering |
| `use_mosh` | boolean | Connect with Mosh instead of SSH |
| `mosh_args` | list[string] | Extra arguments passed to Mosh |
| `mosh_port_range` | string | UDP port or range (e.g. `60001` or `60000:61000`) |

## Development

```bash
python3 -m pip install -e '.[dev]'
python3 -m pytest -q
```

## Project structure

```text
aassh/
  __init__.py      Public package exports / compatibility layer
  __main__.py      Entry point for `python -m aassh`
  cli.py           CLI parsing and command handlers
  config.py        YAML config loading and persistence
  connection.py    SSH/Mosh execution
  model.py         Profile model and application errors
  ssh_import.py    Import from OpenSSH config
  ui.py            Lazy Rich UI wrappers
```

## Uninstall

```bash
bash install.sh --uninstall
```

## License

Distributed under the MIT License. See [LICENSE](LICENSE) for details.
