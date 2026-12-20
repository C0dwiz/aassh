#!/bin/bash

set -euo pipefail

INSTALL_DIR="${HOME}/.local/bin"
APP_DIR="${HOME}/.local/share/aassh"
VENV_DIR="${APP_DIR}/venv"
SCRIPT_NAME="aassh"
INSTALL_PATH="${INSTALL_DIR}/${SCRIPT_NAME}"
REPO_URL="${AASSH_REPO_URL:-https://github.com/C0dWiz/aassh.git}"
REPO_REF="${AASSH_REPO_REF:-dev}"
MIN_PYTHON_VERSION="3.8"

info() { echo -e "\033[1;34m[INFO]\033[0m $1"; }
warn() { echo -e "\033[1;33m[WARN]\033[0m $1"; }
error() { echo -e "\033[1;31m[ERROR]\033[0m $1" >&2; exit 1; }
success() { echo -e "\033[1;32m[SUCCESS]\033[0m $1"; }

check_python_version() {
    command -v python3 >/dev/null 2>&1 || error "Python 3 is required but not found. Please install Python 3.8 or higher."
    local version
    version=$(python3 -c "import sys; print('.'.join(map(str, sys.version_info[:2])))")
    if [[ "$(printf '%s\n' "$MIN_PYTHON_VERSION" "$version" | sort -V | head -n1)" != "$MIN_PYTHON_VERSION" ]]; then
        error "Python 3.8 or higher is required. Found version $version."
    fi
    info "Found Python $version"
}

check_dependencies() {
    info "Checking dependencies..."
    check_python_version
    python3 -m venv --help >/dev/null 2>&1 || error "python3-venv is required but not found. Please install python3-venv package."
    if ! command -v curl >/dev/null 2>&1 && ! command -v wget >/dev/null 2>&1 && ! command -v git >/dev/null 2>&1; then
        error "Need 'git' (preferred) or curl/wget for installation."
    fi
}

create_virtualenv() {
    info "Creating isolated Python environment in ${VENV_DIR}..."
    mkdir -p "$APP_DIR"
    python3 -m venv "$VENV_DIR"
    "$VENV_DIR/bin/python" -m pip install --upgrade pip >/dev/null
}

install_package() {
    info "Installing aassh package..."
    local src_dir
    src_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
    if [[ -f "$src_dir/pyproject.toml" && -d "$src_dir/aassh" ]]; then
        "$VENV_DIR/bin/python" -m pip install --upgrade "$src_dir"
    else
        command -v git >/dev/null 2>&1 || error "Git is required to install from repository."
        "$VENV_DIR/bin/python" -m pip install --upgrade "git+${REPO_URL}@${REPO_REF}"
    fi
    success "Package installed"
}

install_launcher() {
    info "Installing launcher to $INSTALL_PATH..."
    mkdir -p "$INSTALL_DIR"
    cat > "$INSTALL_PATH" <<EOF
#!/bin/bash
exec "${VENV_DIR}/bin/python" -m aassh "\$@"
EOF
    chmod +x "$INSTALL_PATH"
    success "Launcher installed to $INSTALL_PATH"
}

create_sample_config() {
    CONFIG_FILE="${HOME}/.aassh/config.yml"
    if [ ! -f "$CONFIG_FILE" ]; then
        info "Creating a sample configuration file..."
        if ! "$INSTALL_PATH" --create-sample-config; then
            warn "Failed to create sample configuration. You can create it manually later."
        fi
    else
        info "Configuration file already exists at $CONFIG_FILE"
    fi
}

detect_shell_rc() {
    case "${SHELL:-}" in
        */bash) echo "$HOME/.bashrc" ;;
        */zsh) echo "$HOME/.zshrc" ;;
        */fish) echo "$HOME/.config/fish/config.fish" ;;
        *) echo "" ;;
    esac
}

append_path_if_confirmed() {
    local shell_rc="$1"
    [[ -z "$shell_rc" ]] && return
    local export_line="export PATH=\"\$PATH:${INSTALL_DIR}\""
    if [[ -f "$shell_rc" ]] && grep -Fq "$INSTALL_DIR" "$shell_rc"; then
        info "PATH already configured in $shell_rc"
        return
    fi
    read -r -p "Add $INSTALL_DIR to PATH in $shell_rc? [y/N] " answer
    if [[ "$answer" =~ ^[Yy]$ ]]; then
        echo "$export_line" >> "$shell_rc"
        success "Added PATH export to $shell_rc"
        warn "Run: source $shell_rc"
    fi
}

check_path() {
    if [[ ":$PATH:" != *":$INSTALL_DIR:"* ]]; then
        warn "Your PATH does not seem to include $INSTALL_DIR."
        echo -e "\n  \033[1mexport PATH=\"\$PATH:$INSTALL_DIR\"\033[0m\n"
        local shell_rc
        shell_rc=$(detect_shell_rc)
        if [[ -n "$shell_rc" ]]; then
            warn "Then run: source $shell_rc"
            append_path_if_confirmed "$shell_rc"
        fi
    fi
}

uninstall() {
    info "Uninstalling AASSH..."
    if [[ -f "$INSTALL_PATH" ]]; then
        rm -f "$INSTALL_PATH"
        success "Removed launcher: $INSTALL_PATH"
    fi
    if [[ -d "$APP_DIR" ]]; then
        rm -rf "$APP_DIR"
        success "Removed application directory: $APP_DIR"
    fi
    read -r -p "Remove ~/.aassh/config.yml as well? [y/N] " answer
    if [[ "$answer" =~ ^[Yy]$ ]]; then
        rm -rf "$HOME/.aassh"
        success "Removed ~/.aassh configuration"
    fi
    success "Uninstall complete"
}

main() {
    if [[ "${1:-}" == "--uninstall" ]]; then
        uninstall
        return
    fi

    echo -e "\033[1;36m"
    echo "╔══════════════════════════════════════╗"
    echo "║          AASSH Installer             ║"
    echo "║    SSH Connection Manager v1.2.0     ║"
    echo "╚══════════════════════════════════════╝"
    echo -e "\033[0m"

    check_dependencies
    create_virtualenv
    install_package
    install_launcher
    create_sample_config
    check_path

    success "Installation complete!"
    echo -e "\nRun '\033[1maassh\033[0m' to get started."
    echo "Edit your profiles at: ~/.aassh/config.yml"
}

main "$@"
