"""
QR Code Generation for Passwords

By default, QR codes are rendered directly inside the terminal using ANSI block
characters (zero disk footprint). A PNG image is only written to disk when the
user explicitly requests it via --qr-save <path>, and a security warning is shown.
"""

import os
import qrcode


def generate_qr_ascii(password: str) -> str:
    """
    Render a QR code as ANSI block characters for direct terminal display.
    No file is written to disk.

    Args:
        password: The password string to encode.

    Returns:
        str: ANSI-rendered QR code block.
    """
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=1,
        border=1,
    )
    qr.add_data(password)
    qr.make(fit=True)

    matrix = qr.get_matrix()
    # Use full block (█) for dark modules and space for light modules
    lines = []
    for row in matrix:
        line = "".join("██" if cell else "  " for cell in row)
        lines.append(line)
    return "\n".join(lines)


def generate_qr_code_png(password: str, filename: str = "password_qr.png") -> tuple:
    """
    Generate a QR code PNG image and save it to disk with 0o600 permissions.

    WARNING: This writes an unencrypted visual copy of the password to disk.
    Only use this when you understand the risk and can protect the file.

    Args:
        password: The password string to encode.
        filename: Destination PNG path.

    Returns:
        (bool, str): (success, filename_or_error_message)
    """
    try:
        if os.path.lexists(filename) and os.path.islink(filename):
            return False, "Refusing to write to a symlink path"

        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(password)
        qr.make(fit=True)

        img = qr.make_image(fill_color="black", back_color="white")
        img.save(filename)

        # Strict permissions: owner read/write only
        try:
            os.chmod(filename, 0o600)
        except OSError:
            pass

        return True, filename
    except Exception as e:
        return False, str(e)
