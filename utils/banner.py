"""
Banner module using rich library.
Displays PassShield banner.
"""

from rich.panel import Panel
from rich.text import Text
from rich.align import Align
from utils.colors import console


def get_banner(language="en"):
    """
    Return tool banner with rich formatting.

    Args:
        language: Language code (currently only "en" is supported).

    Returns:
        rich.panel.Panel: Rendered banner panel.
    """
    text = Text()
    text.append("PassShield\n", style="cyan bold")
    text.append("Strong Password Generator for Kali Linux\n", style="green")
    text.append("Secure passwords • passphrases • presets", style="magenta")

    return Panel(
        Align.center(text),
        border_style="cyan",
        padding=(1, 2),
    )


def print_banner(language="en"):
    """Print banner to screen."""
    console.print(get_banner(language))


def print_menu_divider():
    """Print menu divider."""
    console.print("─" * 70, style="blue")
