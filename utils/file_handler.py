"""
File handling for saving passwords
"""

import os
from core.storage import save_passwords_secure
from utils.colors import console, print_success, print_error, print_info


def save_passwords(passwords, filename="passwords.txt", encrypt=False, master_password=None):
    """
    Save password list to text file with optional encryption and strict 0o600 permissions.

    Args:
        passwords: List of password strings.
        filename: Destination file path.
        encrypt: If True, encrypt the file with a master password.
        master_password: Required if encrypt=True.

    Returns:
        bool: True if saved successfully.
    """
    try:
        success, msg = save_passwords_secure(
            passwords=passwords,
            filename=filename,
            encrypt=encrypt,
            master_password=master_password,
        )
        if success:
            # Double-enforce 0o600 at the handler layer as a defense-in-depth measure
            try:
                os.chmod(filename, 0o600)
            except OSError:
                pass

            if encrypt:
                print_success(f"File encrypted and saved to: {msg}")
            else:
                print_success(f"Passwords saved to file: {msg} (permissions: 0o600)")
            return True
        else:
            print_error(f"Failed to save: {msg}")
            return False
    except Exception as e:
        print_error(f"Error saving file: {e}")
        return False
