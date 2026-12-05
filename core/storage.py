"""
التخزين الآمن وتشفير الملفات
Secure Storage and File Encryption
"""

import os
from cryptography.fernet import Fernet
import keyring


def generate_encryption_key(password: str) -> bytes:
    """
    إنشاء مفتاح تشفير من كلمة مرور رئيسية باستخدام مشتق المفتاح
    """
    from cryptography.hazmat.primitives import hashes
    from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
    import base64

    salt = b"strong_password_generator_salt"
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=480000,
    )
    key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
    return key


def encrypt_data(data: str, master_password: str) -> str:
    """
    تشفير البيانات باستخدام كلمة مرور رئيسية
    """
    key = generate_encryption_key(master_password)
    f = Fernet(key)
    encrypted = f.encrypt(data.encode())
    return encrypted.decode()


def decrypt_data(encrypted_data: str, master_password: str) -> str:
    """
    فك تشفير البيانات باستخدام كلمة مرور رئيسية
    """
    key = generate_encryption_key(master_password)
    f = Fernet(key)
    decrypted = f.decrypt(encrypted_data.encode())
    return decrypted.decode()


def save_passwords_secure(passwords, filename, encrypt=False, master_password=None):
    """
    حفظ كلمات المرور مع Option للتشفير
    """
    from datetime import datetime

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = []
    lines.append("=" * 60)
    lines.append(f"  Strong Password Generator - Export")
    lines.append(f"  Date: {timestamp}")
    lines.append("=" * 60)
    lines.append("")

    for i, pwd in enumerate(passwords, 1):
        lines.append(f"#{i}: {pwd}")

    lines.append("")
    lines.append("=" * 60)

    content = "\n".join(lines) + "\n"

    if encrypt:
        if not master_password:
            raise ValueError("Master password is required for encryption")
        content = encrypt_data(content, master_password)

    try:
        with open(filename, "w", encoding="utf-8") as f:
            f.write(content)
        return True, filename
    except Exception as e:
        return False, str(e)


def save_to_keyring(service_name: str, username: str, password: str):
    """
    حفظ كلمة المرور في سلسلة مفاتيح النظام (Keyring)
    """
    try:
        keyring.set_password(service_name, username, password)
        return True, None
    except Exception as e:
        return False, str(e)


def get_from_keyring(service_name: str, username: str):
    """
    استرجاع كلمة المرور من سلسلة مفاتيح النظام
    """
    try:
        return keyring.get_password(service_name, username)
    except Exception:
        return None
