"""
Banner module using rich library.
Displays PassShield ASCII art with no external dependencies beyond rich.
"""

from rich.console import Console
from rich.panel import Panel
from rich.text import Text
from rich.align import Align
from utils.colors import console, print_header, print_success, print_error, print_info, print_warning


def get_banner(language="en"):
    """
    Return tool banner with rich formatting.

    Args:
        language: Language code (currently only "en" is supported).

    Returns:
        rich.panel.Panel: Rendered banner panel.
    """
    subtitle = "PassShield"
    desc = "Strong Password Generator - For Kali Linux"

    ascii_art = """
╔═══════════════════════════════════════════════════════════════════════════════╗
║  ███╗   ███╗ █████╗  ██████╗███████╗██████╗  █████╗ ███╗   ██╗██╗   ██╗      ║
║  ████╗ ████║██╔══██╗██╔════╝██╔════╝██╔══██╗██╔══██╗████╗  ██║╚██╗ ██╔╝      ║
║  ██╔████╔██║███████║██║     █████╗  ██████╔╝███████║██╔██╗ ██║ ╚████╔╝       ║
║  ██║╚██╔╝██║██╔══██║██║     ██╔══╝  ██╔══██╗██╔══██║██║╚██╗██║  ╚██╔╝        ║
║  ██║ ╚═╝ ██║██║  ██║╚██████╗███████╗██║  ██║██║  ██║██║ ╚████║   ██║         ║
║  ╚═╝     ╚═╝╚═╝  ╚═════╝╚═════╝╚═╝  ╚═╝╚═╝  ╚═╝╚═╝  ╚═══╝   ╚═╝         ║
║                                                                              ║
║  ╔═══════════════════════════════════════════════╗                            ║
║  ║         ██████╗ ██╗   ██╗███╗   ███╗██████╗  ║                            ║
║  ║        ██╔════╝ ██║   ██║████╗ ████║██╔══██╗ ║                            ║
║  ║        ██║  ███╗██║   ██║██╔████╔██║██████╔╝ ║                            ║
║  ║        ██║   ██║██║   ██║██║╚██╔╝██║██╔══██╗ ║                            ║
║  ║        ╚██████╔╝╚██████╔╝██║ ╚═╝ ██║██████╔╝ ║                            ║
║  ║         ╚═════╝  ╚═════╝ ╚═╝     ╚═╝╚═════╝  ║                            ║
║  ╚═════════════════════════════════════════════╝                            ║
║                                                                              ║
║                         ███╗   ███╗██╗███╗   ██╗███████╗████████╗            ║
║                         ████╗ ████║██║████╗  ██║██╔════╝╚══██╔══╝            ║
║                         ██╔████╔██║██║██╔██╗ ██║█████╗     ██║               ║
║                         ██║╚██╔╝██║██║██║╚██╗██║██╔══╝     ██║               ║
║                         ██║ ╚═╝ ██║██║██║ ╚████║███████╗   ██║               ║
║                         ╚═╝     ╚═╝╚═╝╚═╝  ╚═════╝╚══════╝   ╚═╝               ║
╚═══════════════════════════════════════════════════════════════════════════════╝
"""

    text = Text()
    text.append(ascii_art, style="cyan bold")
    text.append(f"\n{subtitle}\n", style="magenta bold")
    text.append(f"{desc}\n", style="green")

    panel = Panel(
        Align.center(text),
        border_style="cyan",
        padding=(1, 2),
    )
    return panel


def print_banner(language="en"):
    """Print banner to screen."""
    console.print(get_banner(language))


def print_menu_divider():
    """Print menu divider."""
    console.print("─" * 70, style="blue")
