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
    # Designed gradient: cyan -> teal -> green -> blue
    colors = ["bright_cyan", "cyan", "bright_green", "green", "bright_blue", "cyan"]
    for i, line in enumerate(PASSHIELD_ASCII.split("\n")):
        color = colors[i % len(colors)]
        console.print(line, style=f"bold {color}")

    console.print()
    console.print("  [bold bright_white]PassShield[/bold bright_white] [muted](Python CLI)[/muted]  [tip]● secure[/tip] [muted]•[/muted] [info]● fast[/info] [muted]•[/muted] [warning]● local-first[/warning]")
    console.print(f"  [bright_cyan]{TAGLINE}[/bright_cyan]")
    if not compact:
        console.print(f"  [warning]{SUBTAGLINE}[/warning]")
        console.print(f"  [accent]v{VERSION}[/accent] [muted]•[/muted] [green]Secrets Engine[/green] [muted]•[/muted] [cyan]Passphrases[/cyan] [muted]•[/muted] [magenta]Breach Detection[/magenta]")
        console.print("  [muted]Developer:[/muted] [bright_blue]https://github.com/t1haaa[/bright_blue]")
    console.print("  " + "─" * 66, style="dim blue")
    console.print()


def print_menu_divider():
    """Print menu divider."""
    console.print("  " + "─" * 66, style="dim cyan")
