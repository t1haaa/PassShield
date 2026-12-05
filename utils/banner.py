"""
Banner module using rich library.
Displays PassShield ASCII banner matching Kali / security audit CLI tools.
"""

from rich.align import Align
from utils.colors import console

PASSHIELD_ASCII = r"""
  ██████╗  █████╗ ███████╗███████╗██╗  ██╗██╗███████╗██╗     ██████╗ 
  ██╔══██╗██╔══██╗██╔════╝██╔════╝██║  ██║██║██╔════╝██║     ██╔══██╗
  ██████╔╝███████║███████╗███████╗███████║██║█████╗  ██║     ██║  ██║
  ██╔═══╝ ██╔══██║╚════██║╚════██║██╔══██║██║██╔══╝  ██║     ██║  ██║
  ██║     ██║  ██║███████║███████║██║  ██║██║███████╗███████╗██████╔╝
  ╚═╝     ╚═╝  ╚═╝╚══════╝╚══════╝╚═╝  ╚═╝╚═╝╚══════╝╚══════╝╚═════╝ 
""".strip("\n")


def get_banner(language="en"):
    """
    Return tool banner string.
    """
    return PASSHIELD_ASCII


def print_banner(language="en"):
    """Print ASCII banner to screen in security CLI tool style."""
    colors = ["cyan", "cyan", "bright_cyan", "bright_cyan", "cyan", "blue"]
    lines = PASSHIELD_ASCII.split("\n")
    for i, line in enumerate(lines):
        color = colors[i % len(colors)]
        console.print(Align.center(line), style=f"bold {color}")

    console.print()
    console.print(Align.center("Advanced Password Generator & Cryptographic Vault"), style="bold white")
    console.print(Align.center("For authorized security audits & personal use ONLY."), style="bold yellow")
    console.print(Align.center("v2.1.0 • Secrets Engine • Passphrases • Breach Detection"), style="cyan")
    console.print("---", style="dim white")
    console.print()


def print_menu_divider():
    """Print menu divider."""
    console.print("─" * 70, style="blue")
