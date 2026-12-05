"""
Banner module using rich library.
Displays PassShield ASCII banner (terminal security aesthetic).
"""

from utils.colors import console

VERSION = "2.1.0"
APP_NAME = "PassShield"
TAGLINE = "Secure Password Generator & Strength Analyzer"
SUBTAGLINE = "For authorized security audits & personal use ONLY."

PASSHIELD_ASCII = r"""
  ██████╗  █████╗ ███████╗███████╗██╗  ██╗██╗███████╗██╗     ██████╗
  ██╔══██╗██╔══██╗██╔════╝██╔════╝██║  ██║██║██╔════╝██║     ██╔══██╗
  ██████╔╝███████║███████╗███████╗███████║██║█████╗  ██║     ██║  ██║
  ██╔═══╝ ██╔══██║╚════██║╚════██║██╔══██║██║██╔══╝  ██║     ██║  ██║
  ██║     ██║  ██║███████║███████║██║  ██║██║███████╗███████╗██████╔╝
  ╚═╝     ╚═╝  ╚═╝╚══════╝╚══════╝╚═╝  ╚═╝╚═╝╚══════╝╚══════╝╚═════╝
""".strip("\n")


def get_banner(language="en"):
    """Return tool banner string."""
    return PASSHIELD_ASCII


def print_banner(language="en", *, compact: bool = False):
    """Print ASCII banner to screen in security CLI tool style."""
    # Cyan/teal gradient with a subtle emerald touch
    colors = ["cyan", "bright_cyan", "cyan", "bright_cyan", "cyan", "green"]
    for i, line in enumerate(PASSHIELD_ASCII.split("\n")):
        color = colors[i % len(colors)]
        console.print(line, style=f"bold {color}")

    console.print()
    console.print("  [bold bright_white]PassShield[/bold bright_white] [muted](Python CLI)[/muted]")
    console.print(f"  [muted]{TAGLINE}[/muted]")
    if not compact:
        console.print(f"  [warning]{SUBTAGLINE}[/warning]")
        console.print(f"  [cyan]v{VERSION}[/cyan] [muted]• Secrets Engine • Passphrases • Breach Detection[/muted]")
        console.print("  [muted]Developer:[/muted] https://github.com/t1haaa")
    console.print("  " + "─" * 66, style="dim")
    console.print()


def print_menu_divider():
    """Print menu divider."""
    console.print("  " + "─" * 66, style="dim cyan")
