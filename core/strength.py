"""
تقييم قوة كلمة المرور باستخدام zxcvbn
Password Strength Evaluation using zxcvbn library
"""

from zxcvbn import zxcvbn
from rich.text import Text


def check_strength(password):
    """
    تقييم قوة كلمة المرور باستخدام مكتبة zxcvbn
    """
    result = zxcvbn(password)

    score = result["score"]  # 0 to 4
    feedback = result.get("feedback", {})
    warning = feedback.get("warning", "")
    suggestions = feedback.get("suggestions", [])

    crack_time = result.get("crack_times_display", {}).get(
        "offline_fast_hashing_1e10_per_second", ""
    )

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

    return {
        "score": score,
        "max_score": 4,
        "level": level,
        "color": color,
        "crack_time": crack_time,
        "feedback": details,
    }


def format_feedback(feedback):
    """تنسيق ملاحظات التقييم للعرض"""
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
