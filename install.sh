#!/bin/bash
# ==============================================================================
# PassShield - Installer for Kali Linux
# Installs PassShield into XDG-compliant directories.
# Does NOT auto-update or auto-pull from GitHub (security by design).
# ==============================================================================

set -euo pipefail

REPO_URL="https://github.com/t1haaa/PassShield.git"
INSTALL_DIR="$HOME/.local/share/PassShield"
BIN_DIR="$HOME/.local/bin"
BIN_LINK="$BIN_DIR/passshield"
# Optional supply-chain hardening: set PASSHIELD_REF to a trusted tag/commit.
PASSHIELD_REF="${PASSHIELD_REF:-}"

echo "============================================================"
echo "  PassShield - Kali Linux Installer"
echo "============================================================"
echo ""

print_info()  { echo -e "\033[1;36m[INFO]\033[0m $1"; }
print_success() { echo -e "\033[1;32m[âœ“]\033[0m $1"; }
print_error()   { echo -e "\033[1;31m[âœ—]\033[0m $1"; }
print_warning() { echo -e "\033[1;33m[!]\033[0m $1"; }

# ------------------------------------------------------------------
# Check Python 3
# ------------------------------------------------------------------
check_python() {
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed! Please install it first:"
        echo "  sudo apt update && sudo apt install python3 python3-venv python3-pip git"
        exit 1
    fi
    print_success "Python 3 found: $(python3 --version)"
}

# ------------------------------------------------------------------
# Clone repository (no auto-pull here; updates are opt-in via passshield update)
# ------------------------------------------------------------------
download_latest() {
    if [ -d "$INSTALL_DIR" ]; then
        print_info "Existing installation found at $INSTALL_DIR"
        return 0
    fi

    print_info "Downloading PassShield from GitHub..."
    mkdir -p "$(dirname "$INSTALL_DIR")"
    git clone --depth 1 "$REPO_URL" "$INSTALL_DIR"
    if [ -n "$PASSHIELD_REF" ]; then
        print_info "Checking out pinned ref: $PASSHIELD_REF"
        git -C "$INSTALL_DIR" fetch --depth 1 origin "$PASSHIELD_REF"
        git -C "$INSTALL_DIR" checkout --detach "$PASSHIELD_REF"
    else
        print_warning "No PASSHIELD_REF provided; installing latest default branch (trust required)."
    fi
    print_success "Repository cloned to $INSTALL_DIR"
}

# ------------------------------------------------------------------
# Create isolated virtual environment and install dependencies
# ------------------------------------------------------------------
setup_venv() {
    print_info "Creating virtual environment at $INSTALL_DIR/venv"
    python3 -m venv "$INSTALL_DIR/venv"

    # Use the venv's pip explicitly to avoid PEP 668 externally-managed errors
    "$INSTALL_DIR/venv/bin/pip" install --upgrade pip -q
    "$INSTALL_DIR/venv/bin/pip" install -r "$INSTALL_DIR/requirements.txt" -q
    print_success "Dependencies installed in virtual environment"
}

# ------------------------------------------------------------------
# Create global executable symlink at ~/.local/bin/passshield
# ------------------------------------------------------------------
create_bin_link() {
    print_info "Creating executable link at $BIN_LINK"
    mkdir -p "$BIN_DIR"

    cat > "$BIN_LINK" << WRAPPER_EOF
#!/bin/bash
# PassShield executable wrapper
PASSSHIELD_DIR="$INSTALL_DIR"
exec "\$PASSSHIELD_DIR/venv/bin/python" "\$PASSSHIELD_DIR/main.py" "\$@"
WRAPPER_EOF

    chmod +x "$BIN_LINK"
    print_success "Executable created: $BIN_LINK"

    # Check if ~/.local/bin is in PATH
    if [[ ":$PATH:" != *":$BIN_DIR:"* ]]; then
        print_warning "$BIN_DIR is not in your PATH."
        print_warning "Add this to your ~/.bashrc or ~/.zshrc:"
        echo "  export PATH=\"$BIN_DIR:\$PATH\""
        print_warning "Then run: source ~/.bashrc (or restart your terminal)"
    fi
}

# ------------------------------------------------------------------
# Create desktop entry (dynamic path)
# ------------------------------------------------------------------
create_desktop_entry() {
    print_info "Creating desktop shortcut..."
    mkdir -p "$HOME/.local/share/applications"

    cat > "$HOME/.local/share/applications/passshield.desktop" << DESKTOP_EOF
[Desktop Entry]
Name=PassShield
GenericName=Password Generator
Comment=Create secure passwords for Kali Linux
Exec=$BIN_LINK
Icon=utilities-terminal
Terminal=true
Type=Application
Categories=System;Security;
Keywords=password;security;kali;generator;
StartupNotify=true
DESKTOP_EOF

    chmod +x "$HOME/.local/share/applications/passshield.desktop"
    print_success "Desktop shortcut created"
}

# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------
main() {
    echo ""
    check_python
    echo ""
    download_latest
    echo ""
    setup_venv
    echo ""
    create_bin_link
    echo ""
    create_desktop_entry
    echo ""
    echo "============================================================"
    print_success "Installation complete! ðŸŽ‰"
    echo "============================================================"
    echo ""
    print_info "Usage:"
    echo "  passshield                       # Interactive mode"
    echo "  passshield generate -l 20 -c 3   # Generate 3 passwords of 24 chars"
    echo "  passshield update                # Manually check for GitHub updates"
    echo ""
    print_info "Security notes:"
    echo "  - Passwords are NOT saved to disk by default."
    echo "  - When saved, files use 0o600 permissions and are encrypted."
    echo "  - No automatic updates or network calls during normal execution."
    echo ""
}

main "$@"
