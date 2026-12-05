"""
Banner module using rich library.
Displays PassShield ASCII banner matching Kali / security audit CLI tools.
"""

from rich.align import Align
from utils.colors import console

PASSHIELD_ASCII = r"""
  ██████╗  █████╗ ███████╗███████╗      ███████╗██╗  ██╗██╗███████╗██╗     ██████╗
  ██╔══██╗██╔══██╗██╔════╝██╔════╝      ██╔════╝██║  ██║██║██╔════╝██║     ██╔══██╗
  ██████╔╝███████║███████╗███████╗█████╗███████╗███████║██║█████╗  ██║     ██║  ██║
  ██╔═══╝ ██╔══██║╚════██║╚════██║╚════╝╚════██║██╔══██║██║██╔══╝  ██║     ██║  ██║
  ██║     ██║  ██║███████║███████║      ███████║██║  ██║██║███████╗███████╗██████╔╝
  ╚═╝     ╚═╝  ╚═╝╚══════╝╚══════╝      ╚══════╝╚═╝  ╚═╝╚═╝╚══════╝╚══════╝╚═════╝
""".strip("\n")

SHIELD_ASCII = r"""
                      ___________
                   .-'  .-----.  '-.
                 .'    | .---. |    '.
                /      | |   | |      \
               |       | '---' |       |
               |       |  ___  |       |
               |       |_/   \_|       |
                \        / \        /
                 '.     /   \     .'
                   '-. /_____\ .-'
                      '-------'
""".strip("\n")


def get_banner(language="en"):
    """
    Return tool banner string.
    """
    return PASSHIELD_ASCII


def print_banner(language="en"):
    """Print ASCII banner to screen in security CLI tool style."""
    colors = ["cyan", "bright_cyan", "cyan", "bright_cyan", "cyan", "bright_blue"]
    for i, line in enumerate(PASSHIELD_ASCII.split("\n")):
        color = colors[i % len(colors)]
        console.print(line, style=f"bold {color}")

    console.print()
    for line in SHIELD_ASCII.split("\n"):
        console.print(line, style="bold green")

    console.print()
    console.print("  PassShield (Python CLI)", style="bold white")
    console.print("  Security Auditing & Password Analysis Framework", style="bold white")
    console.print("  For authorized security audits & personal use ONLY.", style="bold yellow")
    console.print("  v2.1.0 • Secrets Engine • Passphrases • Breach Detection", style="cyan")
    console.print("  " + "─" * 66, style="dim white")
    console.print()


def print_menu_divider():
    """Print menu divider."""
    console.print("─" * 70, style="blue")
