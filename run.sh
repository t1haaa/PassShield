#!/bin/bash
# ==============================================================================
# PassShield - Launcher for Kali Linux
# يقوم بإنشاء البيئة الافتراضية وتثبيت المكتبات تلقائياً إذا لزم الأمر
# ==============================================================================

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# ألوان
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

print_info() { echo -e "${CYAN}[INFO]${NC} $1"; }
print_success() { echo -e "${GREEN}[✓]${NC} $1"; }
print_error() { echo -e "${RED}[✗]${NC} $1"; }
print_warning() { echo -e "${YELLOW}[!]${NC} $1"; }

# دالة التحقق من وجود البيئه وتثبيتها إذا لزم الأمر
setup_environment() {
    # التحقق من بايثون
    if ! command -v python3 &> /dev/null; then
        print_error "Python 3 غير مثبت!"
        exit 1
    fi

    # إنشاء البيئة الافتراضية إذا لم تكن موجودة
    if [ ! -d "venv" ]; then
        print_info "إنشاء البيئة الافتراضية لأول مرة..."
        python3 -m venv venv
        print_success "تم إنشاء البيئة الافتراضية"
    fi

    # تفعيل البيئة
    source venv/bin/activate

    # التحقق من تثبيت المكتبات الأساسية
    if ! python -c "import rich" 2>/dev/null; then
        print_info "تثبيت المكتبات المطلوبة (أول مرة)..."
        pip install --upgrade pip -q
        pip install -r requirements.txt -q
        print_success "تم تثبيت جميع المكتبات"
    fi
}

# دالة العرض الرئيسية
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
    
    # إعداد البيئة
    setup_environment
    
    echo ""
    print_success "البيئة جاهزة! جاري تشغيل PassShield..."
    echo ""
    
    # تشغيل الأداة
    python main.py "$@"
    
    # إلغاء تفعيل البيئة عند الانتهاء
    deactivate 2>/dev/null || true
}

main "$@"