#!/bin/bash
# ==============================================================================
# PassShield - Installer for Kali Linux
# يقوم بتثبيت أحدث إصدار تلقائياً من مستودع GitHub
# ==============================================================================

set -e

REPO_URL="https://github.com/taha/PassShield.git"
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

# دالة التحقق من بايثون
check_python() {
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 غير مثبت! يرجى تثبيته أولاً:"
        echo "  sudo apt update && sudo apt install python3 python3-venv python3-pip git"
        exit 1
    fi
    print_success "بايثون 3 موجود: $(python3 --version)"
}

# دالة تحميل أو تحديث الكود من GitHub
download_latest() {
    if [ -d "$INSTALL_DIR" ]; then
        print_info "تم العثور على تثبيت سابق لـ PassShield. جاري التحديث إلى أحدث إصدار..."
        cd "$INSTALL_DIR"
        git pull origin main || {
            print_warning "فشل في السحب التلقائي. جاري إعادة الاستنساخ..."
            cd ..
            rm -rf "$INSTALL_DIR"
            git clone "$REPO_URL" "$INSTALL_DIR"
        }
    else
        print_info "جاري تنزيل أحدث إصدار من GitHub..."
        git clone "$REPO_URL" "$INSTALL_DIR"
    fi
    print_success "تم تنزيل أحدث إصدار بنجاح"
}

# دالة إعداد البيئة الافتراضية
setup_venv() {
    cd "$INSTALL_DIR"
    
    if [ -d "venv" ]; then
        print_info "البيئة الافتراضية موجودة بالفعل"
    else
        print_info "إنشاء البيئة الافتراضية (venv)..."
        python3 -m venv venv
        print_success "تم إنشاء البيئة الافتراضية"
    fi
    
    source venv/bin/activate
    
    print_info "تثبيت المكتبات المطلوبة..."
    pip install --upgrade pip -q
    pip install -r requirements.txt -q
    print_success "تم تثبيت جميع المكتبات"
    
    deactivate
}

# دالة إنشاء ملف التشغيل السريع
create_run_script() {
    cat > "$INSTALL_DIR/run.sh" << 'EOF'
#!/bin/bash
# ==============================================================================
# PassShield - Launcher for Kali Linux
# يقوم بتحميل أحدث إصدار تلقائياً قبل التشغيل
# ==============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# تحديث الكود إلى أحدث إصدار من GitHub
echo "[INFO] جاري التحقق من وجود تحديثات..."
git pull origin main 2>/dev/null || echo "[INFO] يستخدم الإصدار المحلي"

# ألوان
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m'

print_info() { echo -e "${CYAN}[INFO]${NC} $1"; }
print_success() { echo -e "${GREEN}[✓]${NC} $1"; }

# دالة إعداد البيئة
setup_environment() {
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}[✗] Python 3 غير مثبت!${NC}"
        exit 1
    fi

    if [ ! -d "venv" ]; then
        print_info "إنشاء البيئة الافتراضية لأول مرة..."
        python3 -m venv venv
        print_success "تم إنشاء البيئة الافتراضية"
    fi

    source venv/bin/activate

    if ! python -c "import rich" 2>/dev/null; then
        print_info "تثبيت المكتبات المطلوبة..."
        pip install --upgrade pip -q
        pip install -r requirements.txt -q
        print_success "تم تثبيت جميع المكتبات"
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
    print_success "البيئة جاهزة! جاري تشغيل PassShield..."
    echo ""
    
    python main.py "$@"
    
    deactivate 2>/dev/null || true
}

main "$@"
EOF

    chmod +x "$INSTALL_DIR/run.sh"
    print_success "تم إنشاء ملف التشغيل السريع"
}

# دالة إنشاء أيقونة سطح المكتب
create_desktop_entry() {
    print_info "إنشاء أيقونة سطح المكتب..."
    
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
    print_success "تم إنشاء أيقونة سطح المكتب: $DESKTOP_FILE"
}

# التنفيذ الرئيسي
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
    print_success "تم التثبيت بنجاح! 🎉"
    echo "============================================================"
    echo ""
    print_info "للتشغيل في أي وقت:"
    echo "  1. cd $INSTALL_DIR && ./run.sh"
    echo "  2. أو اضغط على أيقونة PassShield من قائمة التطبيقات"
    echo ""
    print_info "يتم تحديث الأداة تلقائياً إلى أحدث إصدار عند كل تشغيل"
    echo ""
}

main "$@"