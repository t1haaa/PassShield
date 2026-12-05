"""
ألوان وتنسيق الترمينال باستخدام مكتبة rich
Terminal colors and formatting using rich library
"""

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

console = Console(theme=custom_theme)


def print_success(msg):
    console.print(f"[success]✓[/success] {msg}")


def print_error(msg):
    console.print(f"[error]✗[/error] {msg}")


def print_info(msg):
    console.print(f"[info]ℹ[/info] {msg}")


def print_warning(msg):
    console.print(f"[warning]⚠[/warning] {msg}")


def print_header(msg):
    console.print(f"[header]{msg}[/header]")


def print_password(pwd):
    console.print(f"[password]{pwd}[/password]")
