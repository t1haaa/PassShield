"""
Secure Password Generator using secrets module
"""

import secrets
import string
from core.strength import check_strength


LOWERCASE = string.ascii_lowercase
UPPERCASE = string.ascii_uppercase
DIGITS = string.digits
SYMBOLS = "!@#$%^&*()-_=+[]{}|;:,.<>?/~`"
AMBIGUOUS_CHARS = "Il1O0S5Zs2zB8"


def generate_password(
    length=16,
    use_upper=True,
    use_lower=True,
    use_digits=True,
    use_symbols=True,
    exclude_ambiguous=False,
    ensure_all_types=True,
):
    """
    Generate cryptographically secure random password.
    """
    chars = ""
    if use_lower:
        chars += LOWERCASE
    if use_upper:
        chars += UPPERCASE
    if use_digits:
        chars += DIGITS
    if use_symbols:
        chars += SYMBOLS

    if not chars:
        raise ValueError("At least one character type must be selected")

    if exclude_ambiguous:
        chars = "".join(c for c in chars if c not in AMBIGUOUS_CHARS)

    if not chars:
        raise ValueError("After excluding ambiguous characters, no valid characters remain")

    required = []
    if use_lower:
        required.append(secrets.choice(LOWERCASE))
    if use_upper:
        required.append(secrets.choice(UPPERCASE))
    if use_digits:
        required.append(secrets.choice(DIGITS))
    if use_symbols:
        required.append(secrets.choice(SYMBOLS))

    if ensure_all_types and length < len(required):
        raise ValueError(
            f"Password length ({length}) is smaller than required types ({len(required)})"
        )

    if ensure_all_types:
        remaining = length - len(required)
        password_list = required + [secrets.choice(chars) for _ in range(remaining)]
        secrets.SystemRandom().shuffle(password_list)
        password = "".join(password_list)
    else:
        password = "".join(secrets.choice(chars) for _ in range(length))

    return password


def generate_multiple(count, **kwargs):
    """Generate multiple passwords"""
    return [generate_password(**kwargs) for _ in range(count)]
