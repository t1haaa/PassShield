"""
Secure Storage and File Encryption
"""

import os
import base64
import hashlib
import urllib.request
import urllib.error
from cryptography.fernet import Fernet, InvalidToken
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

# keyring is optional at runtime (not required for password generation).
# Import lazily so the tool works even when keyring is not installed.
try:
    import keyring as _keyring
except Exception:  # ImportError or backend misconfiguration
    _keyring = None


# Minimum iterations for PBKDF2 (OWASP recommendation: 310,000+ for SHA-256 as of 2024)
PBKDF2_ITERATIONS = 480000
SALT_LENGTH = 16  # bytes


def generate_encryption_key(master_password: str, salt: bytes) -> bytes:
    """
    Derive an encryption key from a master password and a random salt using PBKDF2-HMAC-SHA256.

    Args:
        master_password: The user-supplied master password.
        salt: A 16-byte cryptographically random salt.

    Returns:
        A URL-safe base64-encoded 32-byte key suitable for Fernet.
    """
    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=32,
        salt=salt,
        iterations=PBKDF2_ITERATIONS,
    )
    return base64.urlsafe_b64encode(kdf.derive(master_password.encode("utf-8")))


def encrypt_data(data: str, master_password: str) -> bytes:
    """
    Encrypt data using a master password with a fresh random salt per operation.

    Args:
        data: The plaintext string to encrypt.
        master_password: The user-supplied master password.

    Returns:
        Bytes: salt (16 bytes) || Fernet ciphertext.
    """
    if not master_password:
        raise ValueError("Master password is required for encryption")

    salt = os.urandom(SALT_LENGTH)
    key = generate_encryption_key(master_password, salt)
    fernet = Fernet(key)
    ciphertext = fernet.encrypt(data.encode("utf-8"))
    return salt + ciphertext


def decrypt_data(encrypted_data: bytes, master_password: str) -> str:
    """
    Decrypt data that was prepended with a 16-byte random salt.

    Args:
        encrypted_data: Bytes containing salt (16 bytes) || Fernet ciphertext.
        master_password: The user-supplied master password.

    Returns:
        str: The decrypted plaintext.

    Raises:
        ValueError: If the master password is incorrect or the file is corrupted.
    """
    if not master_password:
        raise ValueError("Master password is required for decryption")

    if len(encrypted_data) <= SALT_LENGTH:
        raise ValueError("Incorrect master password or corrupted file")

    salt = encrypted_data[:SALT_LENGTH]
    ciphertext = encrypted_data[SALT_LENGTH:]

    key = generate_encryption_key(master_password, salt)
    fernet = Fernet(key)

    try:
        decrypted = fernet.decrypt(ciphertext)
        return decrypted.decode("utf-8")
    except InvalidToken:
        raise ValueError("Incorrect master password or corrupted file")


def _set_strict_permissions(filepath: str) -> None:
    """
    Apply strict POSIX permissions (0o600 — owner read/write only) to a file.

    Args:
        filepath: Path to the file to restrict.
    """
    try:
        os.chmod(filepath, 0o600)
    except OSError:
        # On filesystems that don't support chmod (e.g., some FAT/exFAT), this is non-fatal
        pass


def save_passwords_secure(passwords, filename, encrypt=False, master_password=None):
    """
    Save passwords to disk with strict file permissions (0o600) and optional encryption.

    Args:
        passwords: List of password strings.
        filename: Destination file path.
        encrypt: If True, encrypt the file with a master password.
        master_password: Required if encrypt=True.

    Returns:
        (bool, str): (success, message_or_filename)
    """
    from datetime import datetime

    # Refuse symlink targets to avoid overwriting unintended files.
    if os.path.lexists(filename) and os.path.islink(filename):
        return False, "Refusing to write to a symlink path"

    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines = []
    lines.append("=" * 60)
    lines.append("  PassShield - Export")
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
        # Create/write with restrictive permissions from the start to avoid a race.
        flags = os.O_WRONLY | os.O_CREAT | os.O_TRUNC
        fd = os.open(filename, flags, 0o600)
        if encrypt:
            with os.fdopen(fd, "wb") as f:
                f.write(content)
        else:
            with os.fdopen(fd, "w", encoding="utf-8") as f:
                f.write(content)

        # Enforce strict POSIX permissions (defense-in-depth)
        _set_strict_permissions(filename)

        return True, filename
    except Exception as e:
        return False, str(e)


def save_to_keyring(service_name: str, username: str, password: str):
    """
    Save password to the system keyring (Linux Secret Service, macOS Keychain, Windows Credential Manager).

    Args:
        service_name: Service identifier (e.g., "PassShield").
        username: User/account identifier.
        password: The password string to store.

    Returns:
        (bool, str | None): (success, error_message_or_None)
    """
    if _keyring is None:
        return False, "keyring package is not installed or not available"
    try:
        _keyring.set_password(service_name, username, password)
        return True, None
    except Exception as e:
        return False, str(e)


def get_from_keyring(service_name: str, username: str):
    """
    Retrieve a password from the system keyring.

    Args:
        service_name: Service identifier.
        username: User/account identifier.

    Returns:
        str | None: The stored password, or None if not found / error.
    """
    if _keyring is None:
        return None
    try:
        return _keyring.get_password(service_name, username)
    except Exception:
        return None


def check_pwned(password: str, timeout: int = 5) -> dict:
    """Check a password against HaveIBeenPwned using k-Anonymity.

    Only the first 5 hex characters of the SHA-1 hash are sent to the API.
    The remaining suffix is matched locally. No network request is made
    unless this function is explicitly called.

    Args:
        password: The password to check.
        timeout: Request timeout in seconds (default 5).

    Returns:
        dict: {
            "found": bool,           # True if password was found in breaches
            "count": int,            # Number of times seen (0 if not found)
            "error": str | None,     # Error message if the check could not run
            "checked": bool,         # Whether the check was actually performed
        }
    """
    result = {
        "found": False,
        "count": 0,
        "error": None,
        "checked": False,
    }

    try:
        # SHA-1 is required by the HaveIBeenPwned range API (k-Anonymity protocol).
        # This is not used for password storage or security decisions.
        try:
            sha1 = hashlib.sha1(password.encode("utf-8"), usedforsecurity=False).hexdigest().upper()
        except TypeError:
            sha1 = hashlib.sha1(password.encode("utf-8")).hexdigest().upper()  # noqa: S324
        prefix = sha1[:5]
        suffix = sha1[5:]

        url = f"https://api.pwnedpasswords.com/range/{prefix}"
        req = urllib.request.Request(url, headers={"User-Agent": "PassShield/2.1"})

        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                result["error"] = f"API returned status {resp.status}"
                return result
            body = resp.read().decode("utf-8", errors="replace")

        # Parse the range response: each line is "SUFFIX:COUNT"
        for line in body.splitlines():
            parts = line.strip().split(":")
            if len(parts) == 2 and parts[0].upper() == suffix:
                result["checked"] = True
                result["count"] = int(parts[1])
                result["found"] = result["count"] > 0
                return result

        # Suffix not found in the range
        result["checked"] = True
        result["found"] = False
        result["count"] = 0
        return result

    except urllib.error.URLError as e:
        result["error"] = f"Network error: {e}"
        return result
    except Exception as e:
        result["error"] = f"Unexpected error: {e}"
        return result
