"""
Secure Password Generator using the `secrets` module (cryptographically safe).

Supports:
- Random character passwords with presets
- Diceware passphrases (offline wordlist)
- Mathematical entropy calculation
"""

import os
import secrets
import string
from core.strength import check_strength


LOWERCASE = string.ascii_lowercase   # a-z
UPPERCASE = string.ascii_uppercase   # A-Z
DIGITS = string.digits               # 0-9
SYMBOLS = "!@#$%^&*()-_=+[]{}|;:,.<>?/~`"
AMBIGUOUS_CHARS = "Il1O0S5Zs2zB8"

MIN_LENGTH = 8
MAX_LENGTH = 128
MAX_COUNT = 1000

# Preset character sets (router-safe symbols for WiFi)
WIFI_UNSAFE = set('"\\ ')
WIFI_SAFE_SYMBOLS = "!@#$%^&*()-_=+[]{}|;:,.<>?/~`"


def _wordlist_path() -> str:
    """Return the absolute path to the bundled EFF short wordlist."""
    return os.path.join(os.path.dirname(__file__), "data", "eff_short_wordlist.txt")


def _load_wordlist() -> list[str]:
    """Load the EFF short Diceware wordlist from disk.

    Returns:
        list[str]: List of words (one per line, roll prefix stripped).
    """
    path = _wordlist_path()
    words: list[str] = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split("\t", 1)
            if len(parts) == 2:
                words.append(parts[1])
    return words


def _validate_inputs(
    length: int,
    use_upper: bool,
    use_lower: bool,
    use_digits: bool,
    use_symbols: bool,
    exclude_ambiguous: bool,
) -> None:
    """Validate all inputs before password generation.

    Raises:
        ValueError: If length is out of bounds, no character set is enabled,
                    or length is smaller than the number of required character sets.
    """
    if not isinstance(length, int) or length < MIN_LENGTH or length > MAX_LENGTH:
        raise ValueError(
            f"Password length must be an integer between {MIN_LENGTH} and {MAX_LENGTH}"
        )

    enabled_count = sum([use_upper, use_lower, use_digits, use_symbols])
    if enabled_count == 0:
        raise ValueError("At least one character type must be selected")

    if length < enabled_count:
        raise ValueError(
            f"Password length ({length}) is smaller than the number of "
            f"required character sets ({enabled_count}). "
            f"Increase length or disable some character types."
        )


def generate_password(
    length: int = 16,
    use_upper: bool = True,
    use_lower: bool = True,
    use_digits: bool = True,
    use_symbols: bool = True,
    exclude_ambiguous: bool = False,
    ensure_all_types: bool = True,
    exclude_chars: str = "",
) -> str:
    """
    Generate a cryptographically secure random password using `secrets`.

    All randomness is sourced from `secrets.choice()` and
    `secrets.SystemRandom().shuffle()` — never from the non-cryptographic
    `random` module.

    Args:
        length: Password length (8–128).
        use_upper: Include uppercase letters (A-Z).
        use_lower: Include lowercase letters (a-z).
        use_digits: Include digits (0-9).
        use_symbols: Include special symbols.
        exclude_ambiguous: Exclude visually ambiguous characters (Il1O0S5Zs2zB8).
        ensure_all_types: Guarantee at least one char from each enabled set.
        exclude_chars: Specific characters to exclude from the generated password.

    Returns:
        str: The generated password.

    Raises:
        ValueError: If inputs are invalid.
    """
    _validate_inputs(
        length=length,
        use_upper=use_upper,
        use_lower=use_lower,
        use_digits=use_digits,
        use_symbols=use_symbols,
        exclude_ambiguous=exclude_ambiguous,
    )

    # Build filtered character pools for mandatory selections when ambiguous
    # characters are excluded, so mandatory chars are also non-ambiguous.
    lower_pool = LOWERCASE
    upper_pool = UPPERCASE
    digit_pool = DIGITS
    symbol_pool = SYMBOLS

    if exclude_ambiguous:
        lower_pool = "".join(c for c in lower_pool if c not in AMBIGUOUS_CHARS)
        upper_pool = "".join(c for c in upper_pool if c not in AMBIGUOUS_CHARS)
        digit_pool = "".join(c for c in digit_pool if c not in AMBIGUOUS_CHARS)
        symbol_pool = "".join(c for c in symbol_pool if c not in AMBIGUOUS_CHARS)

    if exclude_chars:
        exclude_set = set(exclude_chars)
        lower_pool = "".join(c for c in lower_pool if c not in exclude_set)
        upper_pool = "".join(c for c in upper_pool if c not in exclude_set)
        digit_pool = "".join(c for c in digit_pool if c not in exclude_set)
        symbol_pool = "".join(c for c in symbol_pool if c not in exclude_set)

    # Build the combined character pool for random selection
    chars = ""
    if use_lower:
        chars += lower_pool
    if use_upper:
        chars += upper_pool
    if use_digits:
        chars += digit_pool
    if use_symbols:
        chars += symbol_pool

    if not chars:
        raise ValueError("After applying exclusions, no valid characters remain")

    # Ensure each enabled set still has characters available when required
    if ensure_all_types:
        if use_lower and not lower_pool:
            raise ValueError("No lowercase characters remain after exclusions")
        if use_upper and not upper_pool:
            raise ValueError("No uppercase characters remain after exclusions")
        if use_digits and not digit_pool:
            raise ValueError("No digit characters remain after exclusions")
        if use_symbols and not symbol_pool:
            raise ValueError("No symbol characters remain after exclusions")

    # Collect one mandatory character from each enabled set (defense-in-depth)
    required = []
    if use_lower:
        required.append(secrets.choice(lower_pool))
    if use_upper:
        required.append(secrets.choice(upper_pool))
    if use_digits:
        required.append(secrets.choice(digit_pool))
    if use_symbols:
        required.append(secrets.choice(symbol_pool))

    if ensure_all_types:
        remaining = length - len(required)
        password_list = required + [secrets.choice(chars) for _ in range(remaining)]
        # Cryptographically secure shuffle
        secrets.SystemRandom().shuffle(password_list)
        password = "".join(password_list)
    else:
        # Still use secrets for every character selection
        password = "".join(secrets.choice(chars) for _ in range(length))

    return password


def generate_api_key(length: int = 64) -> str:
    """Generate a URL-safe Base64 API key token using secrets.token_urlsafe."""
    if not isinstance(length, int) or length < MIN_LENGTH or length > MAX_LENGTH:
        raise ValueError(
            f"API key length must be an integer between {MIN_LENGTH} and {MAX_LENGTH}"
        )
    # token_urlsafe(n) returns enough chars; trim to requested length.
    n_bytes = max((length * 3) // 4, length)
    return secrets.token_urlsafe(n_bytes)[:length]


def generate_wifi_password(length: int = 24) -> str:
    """Generate a WPA2/WPA3-compatible WiFi password excluding router-unsafe symbols."""
    if not isinstance(length, int) or length < MIN_LENGTH or length > MAX_LENGTH:
        raise ValueError(
            f"WiFi password length must be an integer between {MIN_LENGTH} and {MAX_LENGTH}"
        )
    # Build safe symbol set excluding quotes, backslashes, spaces
    safe_symbols = "".join(c for c in SYMBOLS if c not in WIFI_UNSAFE)
    chars = LOWERCASE + UPPERCASE + DIGITS + safe_symbols

    # Ensure at least one from each category
    required = [
        secrets.choice(LOWERCASE),
        secrets.choice(UPPERCASE),
        secrets.choice(DIGITS),
        secrets.choice(safe_symbols),
    ]
    remaining = length - len(required)
    if remaining < 0:
        raise ValueError(
            f"WiFi password length ({length}) is smaller than required character sets (4)"
        )
    password_list = required + [secrets.choice(chars) for _ in range(remaining)]
    secrets.SystemRandom().shuffle(password_list)
    return "".join(password_list)


def generate_grouped_password(
    length: int = 24, chunk_size: int = 4, separator: str = "-"
) -> str:
    """Generate a high-entropy password formatted in readable chunks.

    Args:
        length: Total password length (excluding separators).
        chunk_size: Number of characters per chunk.
        separator: Separator string between chunks.

    Returns:
        str: Grouped password like `k9Xm-4pQr-8vLz-2wNt`.
    """
    if not separator:
        raise ValueError("Separator must not be empty")
    if not isinstance(chunk_size, int) or chunk_size < 1:
        raise ValueError("chunk_size must be a positive integer")
    if chunk_size > length:
        raise ValueError("chunk_size must not be greater than password length")
    pwd = generate_password(
        length=length,
        use_upper=True,
        use_lower=True,
        use_digits=True,
        use_symbols=True,
        exclude_ambiguous=True,
        ensure_all_types=True,
        exclude_chars=separator,
    )
    chunks = [pwd[i : i + chunk_size] for i in range(0, len(pwd), chunk_size)]
    return separator.join(chunks)


def generate_passphrase(
    word_count: int = 5,
    separator: str = "-",
    capitalize: bool = False,
    include_number: bool = False,
) -> str:
    """Generate a Diceware passphrase using the bundled EFF short wordlist.

    Words are selected strictly using `secrets.choice()` for cryptographic safety.

    Args:
        word_count: Number of words in the passphrase (default 5).
        separator: String placed between words (default "-").
        capitalize: Capitalize the first letter of each word.
        include_number: Append a random digit at the end.

    Returns:
        str: The generated passphrase.

    Raises:
        ValueError: If word_count < 1 or wordlist cannot be loaded.
    """
    if not isinstance(word_count, int) or word_count < 1 or word_count > 20:
        raise ValueError("word_count must be an integer between 1 and 20")
    if separator is None or separator == "":
        raise ValueError("separator must not be empty")

    words = _load_wordlist()
    if not words:
        raise ValueError("Diceware wordlist is empty or could not be loaded")

    selected = [secrets.choice(words) for _ in range(word_count)]

    if capitalize:
        selected = ["-".join(part[:1].upper() + part[1:] for part in w.split("-")) for w in selected]

    passphrase = separator.join(selected)

    if include_number:
        passphrase += str(secrets.choice(range(10)))

    return passphrase


def generate_multiple(count: int, **kwargs) -> list:
    """Generate multiple cryptographically secure passwords.

    Args:
        count: Number of passwords to generate (1–1000).
        kwargs: Forwarded to generate_password().

    Returns:
        list: List of password strings.

    Raises:
        ValueError: If count is out of bounds or generation fails.
    """
    if not isinstance(count, int) or count < 1 or count > MAX_COUNT:
        raise ValueError(f"Password count must be an integer between 1 and {MAX_COUNT}")

    return [generate_password(**kwargs) for _ in range(count)]
