"""
التعامل مع الملفات وحفظ كلمات المرور
File handling for saving passwords
"""

from core.storage import save_passwords_secure
from utils.colors import console, print_success, print_error, print_info


def save_passwords(passwords, filename="passwords.txt", encrypt=False, master_password=None):
    """
    حفظ قائمة كلمات المرور في ملف نصي مع Option للتشفير
    """
    try:
        success, msg = save_passwords_secure(
            passwords=passwords,
            filename=filename,
            encrypt=encrypt,
            master_password=master_password,
        )
        if success:
            if encrypt:
                print_success(f"File encrypted and saved to: {msg}")
            else:
                print_success(f"Passwords saved to file: {msg}")
            return True
        else:
            print_error(f"Failed to save: {msg}")
            return False
    except Exception as e:
        print_error(f"Error saving file: {e}")
        return False
