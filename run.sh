#!/bin/bash
# ==============================================================================
# PassShield - Launcher for Kali Linux
# Automatically downloads latest version before running
# ==============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

print_info() { echo -e "${CYAN}[INFO]${NC} $1"; }
print_success() { echo -e "${GREEN}[✓]${NC} $1"; }
print_error() { echo -e "${RED}[✗]${NC} $1"; }

# Setup environment
setup_environment() {
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}[✗] Python 3 is not installed!${NC}"
        exit 1
    fi

    if [ ! -d "venv" ]; then
        print_info "Creating virtual environment for first time..."
        python3 -m venv venv
        print_success "Virtual environment created"
    fi

    source venv/bin/activate

    if ! python -c "import rich" 2>/dev/null; then
        print_info "Installing required libraries..."
        pip install --upgrade pip -q
        pip install -r requirements.txt -q
        print_success "All libraries installed"
    fi
}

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
    
    python main.py "$@"
    
    deactivate 2>/dev/null || true
}

main "$@"