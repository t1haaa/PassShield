#!/bin/bash
# ==============================================================================
# PassShield - Launcher for Kali Linux
# 100% offline during normal execution (no git pull, no pip install).
# Uses the isolated virtual environment explicitly.
# ==============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

print_info()  { echo -e "${CYAN}[INFO]${NC} $1"; }
print_success() { echo -e "${GREEN}[✓]${NC} $1"; }
print_error()   { echo -e "${RED}[✗]${NC} $1"; }

# ------------------------------------------------------------------
# Setup environment (offline, no network)
# ------------------------------------------------------------------
setup_environment() {
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}[✗] Python 3 is not installed!${NC}"
        exit 1
    fi

    VENV_PYTHON="$SCRIPT_DIR/venv/bin/python"

    # Create virtual environment if missing
    if [ ! -d "$SCRIPT_DIR/venv" ]; then
        print_info "Creating virtual environment..."
        python3 -m venv "$SCRIPT_DIR/venv"
        print_success "Virtual environment created"
    fi

    # Verify required libraries are available; if not, instruct user to run install.sh
    if ! "$VENV_PYTHON" -c "import rich, click, cryptography, yaml, zxcvbn, qrcode" 2>/dev/null; then
        print_error "Required libraries are not installed in the virtual environment."
        print_error "Run: ./install.sh   (or: $VENV_PYTHON -m pip install -r requirements.txt)"
        exit 1
    fi

    print_success "Virtual environment ready"
}

# ------------------------------------------------------------------
# Main
# ------------------------------------------------------------------
main() {
    clear

    echo -e "${CYAN}"
    echo "╔═══════════════════════════════════════════════════════════════╗"
    echo "║                                                              ║"
    echo "║              PassShield for Kali Linux                       ║"
    echo "║                                                              ║"
    echo "║      Strong Password Generator - Unbreakable Passwords       ║"
    echo "║                                                              ║"
    echo "╚═══════════════════════════════════════════════════════════════╝"
    echo -e "${NC}"

    setup_environment

    echo ""
    print_success "Environment ready! Starting PassShield..."
    echo ""

    # Execute using the venv python explicitly
    "$SCRIPT_DIR/venv/bin/python" "$SCRIPT_DIR/main.py" "$@"
}

main "$@"