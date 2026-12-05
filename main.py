#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PassShield - CLI Tool for Kali Linux
Strong Password Generator

Main entry point using libraries:
- rich: Beautiful terminal interface
- zxcvbn: Password strength evaluation
- click: Professional CLI interface
- cryptography: File encryption
- keyring: Secure system storage
- qrcode: QR code generation
- pyyaml: YAML configuration files
"""

import sys
import os
import yaml
from dotenv import load_dotenv

# Add current directory to path for internal imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import click
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt, Confirm
from rich.progress import Progress
from rich.text import Text
from rich.align import Align

from utils.colors import console, print_success, print_error, print_info, print_warning, print_password
from utils.banner import print_banner, print_menu_divider
from utils.file_handler import save_passwords
from core.generator import generate_multiple
from core.strength import check_strength, format_feedback
from core.storage import save_to_keyring, get_from_keyring
from core.qrcode_gen import generate_qr_code
from core.translations import get_text, get_language_name, TRANSLATIONS


# Load environment variables
load_dotenv(os.path.join(os.path.dirname(__file__), ".env.example"))

# Load configuration from YAML
CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config", "config.yaml")


def load_config():
    """Load configuration from YAML file"""
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)
    except Exception:
        return {
            "default_length": 16,
            "min_length": 8,
            "max_length": 128,
            "default_count": 1,
            "use_uppercase": True,
            "use_lowercase": True,
            "use_digits": True,
            "use_symbols": True,
            "exclude_ambiguous": False,
            "language": "en",
            "show_strength": True,
            "show_qrcode": False,
        }


def save_config(config):
    """Save configuration to YAML file"""
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True)
        return True
    except Exception as e:
        print_error(f"Failed to save config: {e}")
        return False


def clear_screen():
    """Clear terminal screen"""
    os.system("cls" if os.name == "nt" else "clear")


def ask_yes_no(prompt, default=True):
    """Ask yes/no question using rich"""
    default_text = "Y/n" if default else "y/N"
    full_prompt = f"{prompt} [{default_text}] "
    choice = Prompt.ask(full_prompt, default="y" if default else "n").strip().lower()
    yes_options = {"y", "yes"}
    no_options = {"n", "no"}
    if choice in yes_options:
        return True
    if choice in no_options:
        return False
    return default


def ask_int(prompt, default=16, min_val=4, max_val=128):
    """Ask for integer input"""
    while True:
        try:
            choice = Prompt.ask(prompt, default=str(default)).strip()
            val = int(choice)
            if val < min_val:
                print_warning(f"Minimum value is {min_val}. Using {min_val}.")
                return min_val
            if val > max_val:
                print_warning(f"Maximum value is {max_val}. Using {max_val}.")
                return max_val
            return val
        except ValueError:
            print_error("Invalid number, please try again.")


def ask_string(prompt, default=""):
    """Ask for string input"""
    return Prompt.ask(prompt, default=default).strip()


def interactive_mode(config):
    """Interactive mode with rich interface"""
    t = lambda key: get_text(key, "en")
    
    clear_screen()
    print_banner("en")
    
    console.print(Panel(
        f"[bold header]{t('welcome')}[/bold header]",
        border_style="magenta",
    ))
    print_menu_divider()
    console.print()
    
    console.print(f"[info]{t('generating')}[/info]\n")
    
    length = ask_int(
        f"[cyan]»[/cyan] {t('enter_length')}",
        default=config.get("default_length", 16),
        min_val=config.get("min_length", 8),
        max_val=config.get("max_length", 128),
    )
    console.print()
    
    use_upper = ask_yes_no(
        f"[cyan]»[/cyan] {t('use_upper')}",
        default=config.get("use_uppercase", True),
    )
    use_lower = ask_yes_no(
        f"[cyan]»[/cyan] {t('use_lower')}",
        default=config.get("use_lowercase", True),
    )
    use_digits = ask_yes_no(
        f"[cyan]»[/cyan] {t('use_digits')}",
        default=config.get("use_digits", True),
    )
    use_symbols = ask_yes_no(
        f"[cyan]»[/cyan] {t('use_symbols')}",
        default=config.get("use_symbols", True),
    )
    exclude_amb = ask_yes_no(
        f"[cyan]»[/cyan] {t('exclude_ambiguous')}",
        default=config.get("exclude_ambiguous", False),
    )
    
    if not (use_upper or use_lower or use_digits or use_symbols):
        print_error("At least one character type must be selected.")
        Prompt.ask(t("press_enter"))
        return
    
    count = ask_int(
        f"[cyan]»[/cyan] {t('how_many')}",
        default=config.get("default_count", 1),
        min_val=1,
    )
    console.print()
    
    console.print("[bold green]Generating...[/bold green]\n")
    
    try:
        passwords = generate_multiple(
            count=count,
            length=length,
            use_upper=use_upper,
            use_lower=use_lower,
            use_digits=use_digits,
            use_symbols=use_symbols,
            exclude_ambiguous=exclude_amb,
            ensure_all_types=True,
        )
    except ValueError as e:
        print_error(str(e))
        Prompt.ask(t("press_enter"))
        return
    
    print_menu_divider()
    for i, pwd in enumerate(passwords, 1):
        display_password_rich(
            pwd, i,
            show_strength=config.get("show_strength", True),
            show_qrcode=config.get("show_qrcode", False),
        )
    
    print_menu_divider()
    
    save = ask_yes_no(
        f"[cyan]»[/cyan] {t('save_file')}",
        default=config.get("save_to_file", True),
    )
    
    if save:
        filename = ask_string(
            f"[cyan]»[/cyan] {t('filename')}",
            default=config.get("default_filename", "passwords.txt"),
        )
        
        encrypt = ask_yes_no(
            f"[cyan]»[/cyan] {t('encrypt_file')}",
            default=config.get("encrypt_saved_file", False),
        )
        
        master_password = None
        if encrypt:
            master_password = ask_string(
                f"[cyan]»[/cyan] {t('master_password')}",
                default="",
                password=True,
            )
        
        save_passwords(passwords, filename, encrypt=encrypt, master_password=master_password)
        
        # Save to keyring as well
        for i, pwd in enumerate(passwords, 1):
            save_to_keyring("PassShield", f"password_{i}", pwd)
    
    console.print()
    print_info(t("tip"))
    console.print()
    print_menu_divider()
    Prompt.ask(f"[bold yellow]{t('press_enter')}[/bold yellow]")


def display_password_rich(password, index, show_strength=True, show_qrcode=False):
    """Display password with rich interface"""
    t = lambda key: get_text(key, "en")
    
    # Password panel
    console.print(Panel.fit(
        f"[password]{password}[/password]",
        title=f"[bold]{t('password_label')} #{index}[/bold]",
        border_style="cyan",
    ))
    
    if show_strength:
        result = check_strength(password)
        
        # Strength table
        table = Table(title=f"[bold]{t('strength_label')}[/bold]", show_header=False)
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="magenta")
        
        level_color = result["color"]
        table.add_row("Level", f"[{level_color}]{result['level']}[/{level_color}]")
        table.add_row("Score", f"{result['score']}/{result['max_score']}")
        if result.get("crack_time"):
            table.add_row("Crack Time", result["crack_time"])
        
        console.print(table)
        
        if result["feedback"]:
            console.print(f"[bold]{t('feedback_label')}:[/bold]")
            console.print(format_feedback(result["feedback"]))
    
    if show_qrcode:
        console.print("[info]Generating QR code...[/info]")
        success, msg = generate_qr_code(password, f"password_{index}_qr.png")
        if success:
            print_success(f"{t('qr_generated')} {msg}")
        else:
            print_error(f"QR code generation failed: {msg}")
    
    console.print()


def view_config(config):
    """Display current configuration"""
    t = lambda key: get_text(key, "en")
    
    clear_screen()
    print_banner("en")
    
    table = Table(title=f"[bold header]{t('config_title')}[/bold header]")
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="magenta")
    
    table.add_row(t("config_length"), str(config.get("default_length", 16)))
    table.add_row(t("config_language"), config.get("language", "en"))
    table.add_row(t("config_save"), str(config.get("save_to_file", True)))
    table.add_row(t("config_encrypt"), str(config.get("encrypt_saved_file", False)))
    
    console.print(table)
    console.print()
    Prompt.ask(f"[bold yellow]{t('press_enter_back')}[/bold yellow]")


@click.group()
def cli():
    """PassShield - Generate secure, unbreakable passwords"""
    pass


@cli.command()
@click.option("--length", "-l", type=int, default=None, help="Password length")
@click.option("--count", "-c", type=int, default=1, help="Number of passwords")
@click.option("--no-upper", is_flag=True, help="Disable uppercase")
@click.option("--no-lower", is_flag=True, help="Disable lowercase")
@click.option("--no-digits", is_flag=True, help="Disable digits")
@click.option("--no-symbols", is_flag=True, help="Disable symbols")
@click.option("--ambiguous", is_flag=True, help="Exclude ambiguous characters")
@click.option("--output", "-o", type=str, default=None, help="Output file")
@click.option("--encrypt", is_flag=True, help="Encrypt output file")
@click.option("--qr", is_flag=True, help="Generate QR codes")
@click.option("--no-strength", is_flag=True, help="Disable strength evaluation")
def generate(length, count, no_upper, no_lower, no_digits, no_symbols,
             ambiguous, output, encrypt, qr, no_strength):
    """Create secure passwords"""
    config = load_config()
    t = lambda key: get_text(key, "en")
    
    print_banner("en")
    
    use_upper = not no_upper
    use_lower = not no_lower
    use_digits = not no_digits
    use_symbols = not no_symbols
    
    pwd_length = length or config.get("default_length", 16)
    
    if not (use_upper or use_lower or use_digits or use_symbols):
        print_error("At least one character type must be selected.")
        sys.exit(1)
    
    try:
        with Progress() as progress:
            task = progress.add_task("[cyan]Generating passwords...", total=count)
            passwords = generate_multiple(
                count=count,
                length=pwd_length,
                use_upper=use_upper,
                use_lower=use_lower,
                use_digits=use_digits,
                use_symbols=use_symbols,
                exclude_ambiguous=ambiguous,
                ensure_all_types=True,
            )
            for _ in passwords:
                progress.advance(task)
    except ValueError as e:
        print_error(str(e))
        sys.exit(1)
    
    for i, pwd in enumerate(passwords, 1):
        display_password_rich(
            pwd, i,
            show_strength=not no_strength and config.get("show_strength", True),
            show_qrcode=qr or config.get("show_qrcode", False),
        )
    
    if output:
        master_password = None
        if encrypt:
            master_password = Prompt.ask(
                f"[cyan]»[/cyan] {t('master_password')}",
                default="",
                password=True,
            )
        save_passwords(passwords, output, encrypt=encrypt, master_password=master_password)
        
        for i, pwd in enumerate(passwords, 1):
            save_to_keyring("PassShield", f"password_{i}", pwd)


@cli.command()
def interactive():
    """Start interactive mode"""
    config = load_config()
    
    while True:
        interactive_mode(config)
        
        t = lambda key: get_text(key, "en")
        again = ask_yes_no(
            f"[cyan]»[/cyan] Generate more passwords?",
            default=True,
        )
        if not again:
            print_info(t("exit"))
            break


@cli.command()
def config_cmd():
    """View and edit configuration"""
    config = load_config()
    view_config(config)


@cli.command()
def version():
    """Show version information"""
    console.print("[bold]PassShield v2.0.0[/bold]")
    console.print("Built with rich, zxcvbn, click, cryptography, keyring, qrcode")


def main():
    """Main function"""
    try:
        # If no arguments, start interactive mode
        if len(sys.argv) == 1:
            config = load_config()
            
            while True:
                interactive_mode(config)
                
                t = lambda key: get_text(key, "en")
                again = ask_yes_no(
                    f"[cyan]»[/cyan] Generate more passwords?",
                    default=True,
                )
                if not again:
                    print_info(t("exit"))
                    break
        else:
            cli(obj={})
    except KeyboardInterrupt:
        console.print("\n[error]Interrupted by user[/error]")
        sys.exit(0)
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
