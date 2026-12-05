"""
Password Strength Evaluation using zxcvbn library + mathematical entropy.
"""

import math
from zxcvbn import zxcvbn
from rich.text import Text


def calculate_entropy(
    password: str,
    charset_size: int | None = None,
    is_passphrase: bool = False,
    wordlist_size: int | None = None,
    word_count: int | None = None,
) -> float:
    """Calculate mathematical entropy in bits.

    For character passwords: E = L * log2(N)
    For passphrases:        E = W * log2(D)

    Args:
        password: The password string.
        charset_size: Size of the character pool (auto-detected if None).
        is_passphrase: If True, treat as Diceware passphrase.
        wordlist_size: Size of the wordlist (auto-detected if None).
        word_count: Number of words (auto-detected if None).

    Returns:
        float: Entropy in bits.
    """
    if is_passphrase:
        if wordlist_size is None:
            wordlist_size = _wordlist_size()
        if word_count is None:
            word_count = len(password.split("-")) or len(password.split()) or 1
        if word_count < 1:
            word_count = 1
        return word_count * math.log2(wordlist_size)

    # Character password entropy
    if charset_size is None:
        charset_size = _detect_charset_size(password)
    if charset_size < 1:
        charset_size = 1
    return len(password) * math.log2(charset_size)


def _wordlist_size() -> int:
    """Return the size of the bundled EFF short wordlist."""
    from core.generator import _load_wordlist
    return len(_load_wordlist())


def _detect_charset_size(password: str) -> int:
    """Detect the effective character set size from password contents."""
    size = 0
    if any(c.islower() for c in password):
        size += 26
    if any(c.isupper() for c in password):
        size += 26
    if any(c.isdigit() for c in password):
        size += 10
    if any(c in "!@#$%^&*()-_=+[]{}|;:,.<>?/~`" for c in password):
        size += 32
    return max(size, 1)


def check_strength(password: str) -> dict:
    """Evaluate password strength using zxcvbn library.

    Args:
        password: The password string to evaluate.

    Returns:
        dict: Contains score, level, color, crack_time, feedback, entropy_bits.
    """
    result = zxcvbn(password)

    score = result["score"]  # 0 to 4
    feedback = result.get("feedback", {})
    warning = feedback.get("warning", "")
    suggestions = feedback.get("suggestions", [])

    crack_time = result.get("crack_times_display", {}).get(
        "offline_fast_hashing_1e10_per_second", ""
    )

    entropy_bits = calculate_entropy(password)

    if score >= 4:
        level = "Very Strong (Practically Unbreakable)"
        color = "green"
    elif score >= 3:
        level = "Strong"
        color = "green"
    elif score >= 2:
        level = "Medium"
        color = "yellow"
    else:
        level = "Weak"
        color = "red"

    details = []
    if warning:
        details.append(("warning", warning))
    for suggestion in suggestions:
        details.append(("info", suggestion))
    if crack_time:
        details.append(("info", f"Estimated crack time: {crack_time}"))
    details.append(("info", f"Entropy: {entropy_bits:.1f} bits"))

    return {
        "score": score,
        "max_score": 4,
        "level": level,
        "color": color,
        "crack_time": crack_time,
        "entropy_bits": entropy_bits,
        "feedback": details,
    }


def format_feedback(feedback) -> str:
    """Format feedback for display."""
    lines = []
    for kind, text in feedback:
        if kind == "warning":
            icon = "⚠"
            color = "yellow"
        elif kind == "info":
            icon = "ℹ"
            color = "cyan"
        else:
            icon = "✓"
            color = "green"
        lines.append(f"  [{color}]{icon}[/{color}] {text}")
    return "\n".join(lines)
