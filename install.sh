#!/bin/bash
# ==============================================================================
# PassShield - Installer for Kali Linux
# Installs latest version automatically from GitHub repository
# ==============================================================================

set -e

REPO_URL="https://github.com/t1haaa/PassShield.git"
INSTALL_DIR="$HOME/Desktop/PassShield"

echo "============================================================"
echo "  PassShield - Kali Linux Installer"
echo "============================================================"
echo ""

print_info() {
    echo -e "\033[1;36m[INFO]\033[0m $1"
}
print_success() {
    echo -e "\033[1;32m[✓]\033[0m $1"
}
print_error() {
    echo -e "\033[1;31m[✗]\033[0m $1"
}
print_warning() {
    echo -e "\033[1;33m[!]\033[0m $1"
}

# Check Python 3
check_python() {
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 is not installed! Please install it first:"
        echo "  sudo apt update && sudo apt install python3 python3-venv python3-pip git"
        exit 1
    fi
    print_success "Python 3 found: $(python3 --version)"
}

# Download or update code from GitHub
download_latest() {
    if [ -d "$INSTALL_DIR" ]; then
        print_info "Existing PassShield installation found. Updating to latest version..."
        cd "$INSTALL_DIR"
        git pull origin main || {
            print_warning "Auto-pull failed. Re-cloning repository..."
            cd ..
            rm -rf "$INSTALL_DIR"
            git clone "$REPO_URL" "$INSTALL_DIR"
        }
    else
        print_info "Downloading latest version from GitHub..."
        git clone "$REPO_URL" "$INSTALL_DIR"
    fi
    print_success "Latest version downloaded successfully"
}

# Setup virtual environment
setup_venv() {
    cd "$INSTALL_DIR"
    
    if [ -d "venv" ]; then
        print_info "Virtual environment already exists"
    else
        print_info "Creating virtual environment (venv)..."
        python3 -m venv venv
        print_success "Virtual environment created"
    fi
    
    source venv/bin/activate
    
    print_info "Installing required libraries..."
    pip install --upgrade pip -q
    pip install -r requirements.txt -q
    print_success "All libraries installed"
    
    deactivate
}

# Create run script
create_run_script() {
    print_info "Creating run script (run.sh)..."
    
    cat > "$INSTALL_DIR/run.sh" << 'EOF'
#!/bin/bash
# ==============================================================================
# PassShield - Launcher for Kali Linux
# Automatically downloads latest version before running
# ==============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# Update code to latest version from GitHub
echo "[INFO] Checking for updates..."
git pull origin main 2>/dev/null || echo "[INFO] Using local version"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

print_info() { echo -e "${CYAN}[INFO]${NC} $1"; }
print_success() { echo -e "${GREEN}[✓]${NC} $1"; }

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
EOF

    chmod +x "$INSTALL_DIR/run.sh"
    print_success "Run script created"
}

# Create desktop entry
create_desktop_entry() {
    print_info "Creating desktop shortcut..."
    
    DESKTOP_FILE="$HOME/.local/share/applications/passshield.desktop"
    mkdir -p "$HOME/.local/share/applications"
    
    cat > "$DESKTOP_FILE" << EOF
[Desktop Entry]
Name=PassShield
GenericName=Password Generator
Comment=Create secure, unbreakable passwords for Kali Linux
Exec=$INSTALL_DIR/run.sh
Icon=utilities-terminal
Terminal=true
Type=Application
Categories=System;Security;
Keywords=password;security;kali;generator;
StartupNotify=true
EOF

    chmod +x "$DESKTOP_FILE"
    print_success "Desktop shortcut created: $DESKTOP_FILE"
}

# Main execution
main() {
    echo ""
    check_python
    echo ""
    download_latest
    echo ""
    setup_venv
    echo ""
    create_run_script
    echo ""
    create_desktop_entry
    echo ""
    echo "============================================================"
    print_success "Installation complete! 🎉"
    echo "============================================================"
    echo ""
    print_info "To run anytime:"
    echo "  1. cd $INSTALL_DIR && ./run.sh"
    echo "  2. Or click the PassShield icon from the applications menu"
    echo ""
    print_info "Tool updates automatically to latest version on each run"
    echo ""
}

main "$@"