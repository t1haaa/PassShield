"""
Colors and console helpers using rich.
Unified PassShield UI theme (cyber/terminal aesthetic).
"""

import os
from rich.console import Console
from rich.theme import Theme

# Palette (roles):
# - primary/accent: cyan/teal
# - success: emerald green
# - warning: amber/yellow
# - error: red
# - muted: dim slate/gray
# - secret/password: bright white (high contrast, not "success")
custom_theme = Theme({
    "primary": "bold cyan",
    "accent": "bold bright_cyan",
    "accent2": "bold magenta",
    "success": "bold green",
    "error": "bold red",
    "warning": "bold yellow",
    "info": "bold bright_blue",
    "muted": "dim",
    "heading": "bold bright_white",
    "title": "bold cyan",
    "password": "bold bright_white",
    "secret": "bold bright_white",
    "strong": "bold green",
    "medium": "bold yellow",
    "weak": "bold red",
    "key": "bright_cyan",
    "value": "bright_white",
    "label": "bold magenta",
    "tip": "bright_green",
})

# Respect NO_COLOR by default (https://no-color.org/)
_no_color = bool(os.environ.get("NO_COLOR"))
console = Console(theme=custom_theme, no_color=_no_color, highlight=False)
err_console = Console(theme=custom_theme, no_color=_no_color, stderr=True, highlight=False)


def configure_console(*, no_color: bool = False, force_color: bool = False) -> None:
    """Reconfigure global consoles for color/plain behavior."""
    disable = bool(no_color or os.environ.get("NO_COLOR")) and not force_color
    console.no_color = disable
    err_console.no_color = disable
    if disable:
        console._color_system = None
        err_console._color_system = None
    else:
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
    console.print(f"[title]{msg}[/title]")


def print_password(pwd):
    console.print(f"[secret]{pwd}[/secret]")
