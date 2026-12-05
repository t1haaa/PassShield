"""
Colors and console helpers using rich.
"""

import os
from rich.console import Console
from rich.theme import Theme

custom_theme = Theme({
    "success": "bold green",
    "error": "bold red",
    "warning": "bold yellow",
    "info": "bold cyan",
    "header": "bold magenta",
    "password": "bold green",
    "strong": "bold green",
    "medium": "bold yellow",
    "weak": "bold red",
})

# Respect NO_COLOR by default (https://no-color.org/)
_no_color = bool(os.environ.get("NO_COLOR"))
console = Console(theme=custom_theme, no_color=_no_color)
err_console = Console(theme=custom_theme, no_color=_no_color, stderr=True)


def configure_console(*, no_color: bool = False, force_color: bool = False) -> None:
    """Reconfigure global consoles for color/plain behavior."""
    disable = bool(no_color or os.environ.get("NO_COLOR")) and not force_color
    console.no_color = disable
    err_console.no_color = disable
    if disable:
        console._color_system = None
        err_console._color_system = None
    else:
        # restore auto-detected color system
        fresh = Console(theme=custom_theme)
        console._color_system = fresh._color_system
        err_console._color_system = fresh._color_system


def print_success(msg):
    console.print(f"[success][OK][/success] {msg}")


def print_error(msg):
    err_console.print(f"[error][ERROR][/error] {msg}")


def print_info(msg):
    console.print(f"[info][INFO][/info] {msg}")


def print_warning(msg):
    err_console.print(f"[warning][WARN][/warning] {msg}")


def print_header(msg):
    console.print(f"[header]{msg}[/header]")


def print_password(pwd):
    console.print(f"[password]{pwd}[/password]")
