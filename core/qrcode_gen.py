"""
إنشاء رموز QR لكلمات المرور
QR Code Generation for Passwords
"""

import qrcode
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.moduledrawers import SquareModuleDrawer


def generate_qr_code(password: str, filename: str = "password_qr.png"):
    """
    إنشاء رمز QR لكلمة المرور وحفظه كصورة
    """
    try:
        qr = qrcode.QRCode(
            version=1,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(password)
        qr.make(fit=True)

        img = qr.make_image(
            image_factory=StyledPilImage,
            module_drawer=SquareModuleDrawer(),
            fill_color="black",
            back_color="white",
        )
        img.save(filename)
        return True, filename
    except Exception as e:
        return False, str(e)
