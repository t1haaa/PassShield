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
- qrcode: QR code generation
- pyyaml: YAML configuration files
"""

import sys
import os
import yaml

# Add current directory to path for internal imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import click
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt

from utils.colors import console, print_success, print_error, print_info, print_warning, configure_console
from utils.banner import print_banner, print_menu_divider
from utils.clipboard import copy_to_clipboard, schedule_clear_clipboard_detached, _find_clipboard_tool
from core.qrcode_gen import generate_qr_ascii, generate_qr_code_png
from utils.file_handler import save_passwords
from core.generator import (
    generate_multiple,
    generate_api_key,
    generate_wifi_password,
    generate_grouped_password,
    generate_passphrase,
    MIN_LENGTH,
    MAX_LENGTH,
)
from core.strength import check_strength, format_feedback
from core.storage import check_pwned
from core.translations import get_text


# ---------------------------------------------------------------------------
# Configuration paths (tracked example vs. local user config)
# ---------------------------------------------------------------------------
APP_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_EXAMPLE_PATH = os.path.join(APP_DIR, "config", "config.example.yaml")

# User-local config: XDG-compliant location to avoid merge conflicts on updates
XDG_CONFIG_HOME = os.environ.get("XDG_CONFIG_HOME", os.path.join(os.path.expanduser("~"), ".config"))
USER_CONFIG_DIR = os.path.join(XDG_CONFIG_HOME, "passshield")
USER_CONFIG_PATH = os.path.join(USER_CONFIG_DIR, "config.yaml")


def _validated_config(config: dict) -> dict:
    """Validate config types/ranges; fall back to safe defaults on invalid values."""
    defaults = {
        "default_length": 16,
        "min_length": MIN_LENGTH,
        "max_length": MAX_LENGTH,
        "default_count": 1,
        "use_uppercase": True,
        "use_lowercase": True,
        "use_digits": True,
        "use_symbols": True,
        "exclude_ambiguous": False,
        "language": "en",
        "show_strength": True,
        "show_qrcode": False,
        "save_to_file": False,
        "encrypt_saved_file": True,
        "default_filename": "passwords.txt",
    }
    out = defaults.copy()
    if isinstance(config, dict):
        for k in defaults:
            if k in config:
                out[k] = config[k]

    for key in ("default_length", "min_length", "max_length", "default_count"):
        if not isinstance(out[key], int) or isinstance(out[key], bool):
            out[key] = defaults[key]
    if not (MIN_LENGTH <= out["min_length"] <= MAX_LENGTH):
        out["min_length"] = defaults["min_length"]
    if not (MIN_LENGTH <= out["max_length"] <= MAX_LENGTH):
        out["max_length"] = defaults["max_length"]
    if out["min_length"] > out["max_length"]:
        out["min_length"], out["max_length"] = defaults["min_length"], defaults["max_length"]
    if not (out["min_length"] <= out["default_length"] <= out["max_length"]):
        out["default_length"] = 16
    if not (1 <= out["default_count"] <= 1000):
        out["default_count"] = defaults["default_count"]

    for key in ("use_uppercase", "use_lowercase", "use_digits", "use_symbols", "exclude_ambiguous", "show_strength", "show_qrcode", "save_to_file", "encrypt_saved_file"):
        if not isinstance(out[key], bool):
            out[key] = defaults[key]

    if not isinstance(out["language"], str) or not out["language"]:
        out["language"] = "en"
    if not isinstance(out["default_filename"], str) or not out["default_filename"] or "\x00" in out["default_filename"]:
        out["default_filename"] = defaults["default_filename"]
    if len(out["default_filename"]) > 255:
        out["default_filename"] = defaults["default_filename"]

    return out


def load_config():
    """
    Load configuration. User-local config overrides tracked example defaults.
    If no user config exists, fall back to the tracked example.
    """
    config = {
        "default_length": 16,
        "min_length": MIN_LENGTH,
        "max_length": MAX_LENGTH,
        "default_count": 1,
        "use_uppercase": True,
        "use_lowercase": True,
        "use_digits": True,
        "use_symbols": True,
        "exclude_ambiguous": False,
        "language": "en",
        "show_strength": True,
        "show_qrcode": False,
        "save_to_file": False,
        "encrypt_saved_file": True,
        "default_filename": "passwords.txt",
    }

    # Load tracked example defaults first
    try:
        with open(CONFIG_EXAMPLE_PATH, "r", encoding="utf-8") as f:
            example = yaml.safe_load(f) or {}
            if isinstance(example, dict):
                config.update(example)
    except (FileNotFoundError, yaml.YAMLError, OSError):
        pass

    # Load user-local config (overrides example, never tracked in git)
    try:
        os.makedirs(USER_CONFIG_DIR, exist_ok=True)
        with open(USER_CONFIG_PATH, "r", encoding="utf-8") as f:
            user_cfg = yaml.safe_load(f) or {}
            if isinstance(user_cfg, dict):
                config.update(user_cfg)
    except (FileNotFoundError, yaml.YAMLError, OSError):
        pass

    return _validated_config(config)


def save_user_config(config):
    """Persist user-local configuration to XDG config directory."""
    try:
        os.makedirs(USER_CONFIG_DIR, exist_ok=True)
        with open(USER_CONFIG_PATH, "w", encoding="utf-8") as f:
            yaml.dump(config, f, default_flow_style=False, allow_unicode=True)
        try:
            os.chmod(USER_CONFIG_PATH, 0o600)
        except OSError:
            pass
        return True
    except Exception as e:
        print_error(f"Failed to save user config: {e}")
        return False


def clear_screen():
    """Clear terminal screen."""
    os.system("cls" if os.name == "nt" else "clear")


def ask_yes_no(prompt, default=True):
    """Ask a yes/no question using rich."""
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


def ask_int(prompt, default=16, min_val=MIN_LENGTH, max_val=MAX_LENGTH):
    """Ask for integer input with range validation."""
    while True:
        try:
            choice = Prompt.ask(prompt, default=str(default)).strip()
            val = int(choice)
            if val < min_val or val > max_val:
                print_warning(f"Please enter a value between {min_val} and {max_val}.")
                continue
            return val
        except ValueError:
            print_error("Invalid number, please try again.")


def ask_string(prompt, default=""):
    """Ask for string input."""
    return Prompt.ask(prompt, default=default).strip()


def ask_master_password(prompt="Enter master password for encryption: ", confirm=True):
    """
    Prompt for a master password interactively with hidden input.
    Never accepts it as a CLI argument to avoid shell history exposure.
    """
    password = Prompt.ask(prompt, default="", password=True)
    if not password:
        print_error("Master password cannot be empty.")
        return ask_master_password(prompt, confirm)

    if confirm:
        confirmation = Prompt.ask("Confirm master password: ", default="", password=True)
        if password != confirmation:
            print_error("Passwords do not match. Please try again.")
            return ask_master_password(prompt, confirm)

    return password


def _resolve_preset(preset_name: str) -> dict:
    """Resolve a preset name to generation parameters.

    Returns:
        dict: Parameters for generate_password or generate_passphrase.
    """
    presets = {
        "api-key": {
            "type": "api_key",
            "length": 64,
        },
        "wifi": {
            "type": "wifi",
            "length": 24,
        },
        "grouped": {
            "type": "grouped",
            "length": 24,
            "chunk_size": 4,
            "separator": "-",
        },
    }
    if preset_name not in presets:
        raise ValueError(f"Unknown preset '{preset_name}'. Available: {', '.join(presets)}")
    return presets[preset_name]


def _generate_with_preset(preset_name: str, **overrides) -> str:
    """Generate a single password using a preset.

    Args:
        preset_name: Name of the preset.
        overrides: Parameter overrides (length, etc.). None values are ignored
                   so preset defaults are preserved.

    Returns:
        str: The generated password.
    """
    params = _resolve_preset(preset_name)
    ptype = params.pop("type")
    # Only override with non-None values so preset defaults are preserved
    for k, v in overrides.items():
        if v is not None:
            params[k] = v

    if ptype == "api_key":
        return generate_api_key(length=params.get("length", 64))
    elif ptype == "wifi":
        return generate_wifi_password(length=params.get("length", 24))
    elif ptype == "grouped":
        return generate_grouped_password(
            length=params.get("length", 24),
            chunk_size=params.get("chunk_size", 4),
            separator=params.get("separator", "-"),
        )
    else:
        raise ValueError(f"Unknown preset type: {ptype}")


def _prompt_sensitive_confirm(action: str) -> bool:
    """Ask for explicit confirmation before sensitive actions."""
    console.print(f"[warning]Sensitive action:[/warning] {action}")
    return ask_yes_no("Proceed?", default=False)


def interactive_mode(config):
    """Interactive menu mode with rich interface."""
    t = lambda key: get_text(key, "en")
    clear_screen()
    print_banner("en")

    while True:
        console.print(Panel.fit("[bold]PassShield Menu[/bold]\n1) Generate password (custom)\n2) Preset (api-key/wifi/grouped)\n3) Passphrase (Diceware)\n4) Decrypt file\n5) View config\n6) Exit", border_style="magenta"))
        choice = Prompt.ask("[cyan]>[/cyan] Choose an option", default="1").strip().lower()
        if choice in {"6", "q", "exit"}:
            print_info("Goodbye!")
            return
        if choice in {"5", "config"}:
            view_config(config)
            clear_screen()
            print_banner("en")
            continue
        if choice in {"4", "decrypt"}:
            file_path = ask_string("[cyan]>[/cyan] Encrypted file path")
            if not file_path:
                print_warning("Cancelled.")
                continue
            if not os.path.exists(file_path):
                print_error("File not found.")
                continue
            master_password = ask_master_password("Enter master password for decryption: ", confirm=False)
            try:
                from core.storage import decrypt_data
                with open(file_path, "rb") as f:
                    data = f.read()
                plaintext = decrypt_data(data, master_password)
                console.print(Panel.fit(plaintext, title="[bold]Decrypted content[/bold]", border_style="green"))
            except Exception as e:
                print_error(str(e))
            Prompt.ask("[bold yellow]Press Enter to continue...[/bold yellow]", default="")
            continue

        passwords = []
        if choice in {"2", "preset"}:
            preset = Prompt.ask("[cyan]>[/cyan] Preset (api-key/wifi/grouped)", default="wifi").strip().lower()
            if preset not in {"api-key", "wifi", "grouped"}:
                print_error("Unknown preset.")
                continue
            count = ask_int("[cyan]>[/cyan] How many passwords? (default 1)", default=1, min_val=1, max_val=1000)
            try:
                passwords = [_generate_with_preset(preset, length=None) for _ in range(count)]
            except ValueError as e:
                print_error(str(e)); continue
        elif choice in {"3", "passphrase"}:
            words = ask_int("[cyan]>[/cyan] Word count (4-20)", default=5, min_val=4, max_val=20)
            separator = ask_string("[cyan]>[/cyan] Separator (default '-')", default="-") or "-"
            capitalize = ask_yes_no("[cyan]>[/cyan] Capitalize words?", default=False)
            include_number = ask_yes_no("[cyan]>[/cyan] Include number?", default=False)
            count = ask_int("[cyan]>[/cyan] How many passphrases? (default 1)", default=1, min_val=1, max_val=1000)
            try:
                passwords = [generate_passphrase(word_count=words, separator=separator, capitalize=capitalize, include_number=include_number) for _ in range(count)]
            except ValueError as e:
                print_error(str(e)); continue
        else:
            # default/custom generate
            length = ask_int(f"[cyan]>[/cyan] {t('enter_length')}", default=config.get("default_length", 16), min_val=config.get("min_length", MIN_LENGTH), max_val=config.get("max_length", MAX_LENGTH))
            use_upper = ask_yes_no(f"[cyan]>[/cyan] {t('use_upper')}", default=config.get("use_uppercase", True))
            use_lower = ask_yes_no(f"[cyan]>[/cyan] {t('use_lower')}", default=config.get("use_lowercase", True))
            use_digits = ask_yes_no(f"[cyan]>[/cyan] {t('use_digits')}", default=config.get("use_digits", True))
            use_symbols = ask_yes_no(f"[cyan]>[/cyan] {t('use_symbols')}", default=config.get("use_symbols", True))
            exclude_amb = ask_yes_no(f"[cyan]>[/cyan] {t('exclude_ambiguous')}", default=config.get("exclude_ambiguous", False))
            count = ask_int(f"[cyan]>[/cyan] {t('how_many')}", default=config.get("default_count", 1), min_val=1, max_val=1000)
            try:
                passwords = generate_multiple(count=count, length=length, use_upper=use_upper, use_lower=use_lower, use_digits=use_digits, use_symbols=use_symbols, exclude_ambiguous=exclude_amb, ensure_all_types=True)
            except ValueError as e:
                print_error(str(e)); continue

        show_strength = ask_yes_no("[cyan]>[/cyan] Show strength/entropy details?", default=config.get("show_strength", True))
        show_qr = ask_yes_no("[cyan]>[/cyan] Show QR in terminal?", default=config.get("show_qrcode", False))
        check_pwned_flag = ask_yes_no("[cyan]>[/cyan] Check breach database (k-Anonymity, network request)?", default=False)
        if check_pwned_flag and not _prompt_sensitive_confirm("This will send the first 5 chars of a SHA-1 hash to HaveIBeenPwned (k-anonymity)."):
            check_pwned_flag = False

        print_menu_divider()
        for i, pwd in enumerate(passwords, 1):
            display_password_rich(pwd, i, show_strength=show_strength, show_qrcode=show_qr, check_pwned_flag=check_pwned_flag, plain=False)
        print_menu_divider()

        # Copy
        copy_it = ask_yes_no("[cyan]>[/cyan] Copy a password to clipboard?", default=False)
        if copy_it:
            if not _prompt_sensitive_confirm("Copy password to system clipboard (other local apps may access clipboard)."):
                copy_it = False
            else:
                idx = 1
                if len(passwords) > 1:
                    idx = ask_int("[cyan]>[/cyan] Which password number to copy?", default=1, min_val=1, max_val=len(passwords))
                tool = _find_clipboard_tool()
                if tool:
                    selected = passwords[idx - 1]
                    ok, msg = copy_to_clipboard(selected, tool)
                    if ok:
                        print_success(f"Copied password #{idx} to clipboard ({tool})")
                        clear_after = ask_int("[cyan]>[/cyan] Auto-clear clipboard after seconds (0 to disable)", default=30, min_val=0, max_val=3600)
                        if clear_after > 0:
                            scheduled = schedule_clear_clipboard_detached(selected, clear_after, tool)
                            if scheduled:
                                print_info(f"Clipboard will auto-clear in {clear_after}s if unchanged")
                            else:
                                print_warning("Could not schedule clipboard auto-clear")
                    else:
                        print_error(f"Clipboard copy failed: {msg}")
                else:
                    print_error("No clipboard utility found (wl-copy/wl-paste, xclip, or xsel)")

        # QR save
        qr_save = ask_yes_no("[cyan]>[/cyan] Save QR code as PNG file? (sensitive)", default=False)
        if qr_save:
            qr_path = ask_string("[cyan]>[/cyan] QR PNG path", default="password_qr.png")
            if not _prompt_sensitive_confirm(f"Save QR PNG to '{qr_path}' (unencrypted image of password)."):
                qr_save = False
            else:
                save_path = qr_path
                for i, pwd in enumerate(passwords, 1):
                    out_path = save_path
                    if len(passwords) > 1:
                        root, ext = os.path.splitext(save_path)
                        ext = ext or ".png"
                        out_path = f"{root}_{i}{ext}"
                    success, msg = generate_qr_code_png(pwd, out_path)
                    if success:
                        print_success(f"QR code saved to: {msg} (permissions: 0o600)")
                    else:
                        print_error(f"QR code generation failed: {msg}")

        # Save
        save = ask_yes_no(f"[cyan]>[/cyan] {t('save_file')}", default=config.get("save_to_file", False))
        if save:
            filename = ask_string(f"[cyan]>[/cyan] {t('filename')}", default=config.get("default_filename", "passwords.txt"))
            encrypt = ask_yes_no(f"[cyan]>[/cyan] {t('encrypt_file')}", default=config.get("encrypt_saved_file", True))
            if encrypt:
                master_password = ask_master_password()
                if not _prompt_sensitive_confirm(f"Save encrypted file to '{filename}' (permissions 0o600)."):
                    save = False
                else:
                    save_passwords(passwords, filename, encrypt=True, master_password=master_password)
            else:
                print_warning("Plaintext save stores passwords unencrypted on disk.")
                confirm_plain = Prompt.ask("[warning]Type YES to confirm plaintext save[/warning]", default="").strip()
                if confirm_plain != "YES":
                    print_info("Plaintext save cancelled.")
                elif not _prompt_sensitive_confirm(f"Save PLAINTEXT file to '{filename}' (permissions 0o600)."):
                    print_info("Save cancelled.")
                else:
                    save_passwords(passwords, filename, encrypt=False, master_password=None)

        console.print()
        again = ask_yes_no("[cyan]>[/cyan] Back to menu?", default=True)
        if not again:
            print_info("Goodbye!")
            return
        clear_screen()
        print_banner("en")


def display_password_rich(
    password,
    index,
    show_strength=True,
    show_qrcode=False,
    check_pwned_flag=False,
    plain=False,
):
    """Display password with rich interface."""
    t = lambda key: get_text(key, "en")

    # Optional pwned check
    pwned_result = None
    if check_pwned_flag:
        print_info("Checking password against breach databases (k-Anonymity)...")
        pwned_result = check_pwned(password)

    if plain:
        console.print(f"Password #{index}: {password}")
        if pwned_result and pwned_result.get("checked"):
            if pwned_result.get("found"):
                console.print(f"Breach alert: seen {pwned_result.get('count', 0)} times in data breaches!")
            else:
                console.print("Breach check: not found in known data breaches")
        if show_strength:
            result = check_strength(password)
            console.print(f"Strength: {result['level']} ({result['score']}/{result['max_score']})")
            console.print(f"Entropy: {result.get('entropy_bits', 0):.1f} bits")
            if result.get("crack_time"):
                console.print(f"Crack time: {result['crack_time']}")
        if show_qrcode:
            console.print("QR:")
            console.print(generate_qr_ascii(password))
        console.print()
        return

    # Password panel
    panel_content = f"[password]{password}[/password]"
    if pwned_result and pwned_result.get("checked"):
        if pwned_result.get("found"):
            panel_content += f"\n[error]Breach alert: seen {pwned_result.get('count', 0)} times in data breaches![/error]"
        else:
            panel_content += "\n[success]Not found in known data breaches[/success]"

    console.print(Panel.fit(
        panel_content,
        title=f"[bold]{t('password_label')} #{index}[/bold]",
        border_style="cyan",
    ))

    if show_strength:
        result = check_strength(password)

        table = Table(title=f"[bold]{t('strength_label')}[/bold]", show_header=False)
        table.add_column("Metric", style="cyan")
        table.add_column("Value", style="magenta")

        level_color = result["color"]
        table.add_row("Level", f"[{level_color}]{result['level']}[/{level_color}]")
        table.add_row("Score", f"{result['score']}/{result['max_score']}")
        table.add_row("Entropy", f"{result.get('entropy_bits', 0):.1f} bits")
        if result.get("crack_time"):
            table.add_row("Crack Time", result["crack_time"])

        console.print(table)

        if result["feedback"]:
            console.print(f"[bold]{t('feedback_label')}:[/bold]")
            console.print(format_feedback(result["feedback"]))

    if show_qrcode:
        qr_art = generate_qr_ascii(password)
        console.print(f"\n[bold]{t('qr_label')}:[/bold]")
        console.print(qr_art)
        console.print()

    console.print()

def view_config(config):
    """Display current configuration."""
    t = lambda key: get_text(key, "en")

    clear_screen()
    print_banner("en")

    table = Table(title=f"[bold header]{t('config_title')}[/bold header]")
    table.add_column("Setting", style="cyan")
    table.add_column("Value", style="magenta")

    table.add_row("Default length", str(config.get("default_length", 16)))
    table.add_row("Default count", str(config.get("default_count", 1)))
    table.add_row("Uppercase", str(config.get("use_uppercase", True)))
    table.add_row("Lowercase", str(config.get("use_lowercase", True)))
    table.add_row("Digits", str(config.get("use_digits", True)))
    table.add_row("Symbols", str(config.get("use_symbols", True)))
    table.add_row("Exclude ambiguous", str(config.get("exclude_ambiguous", False)))
    table.add_row("Show strength", str(config.get("show_strength", True)))
    table.add_row("Show QR", str(config.get("show_qrcode", False)))
    table.add_row("Save to file", str(config.get("save_to_file", False)))
    table.add_row("Encrypt saved file", str(config.get("encrypt_saved_file", True)))
    table.add_row("Default filename", str(config.get("default_filename", "passwords.txt")))
    table.add_row("Language", str(config.get("language", "en")))

    console.print(table)
    console.print()
    print_info(f"User config: {USER_CONFIG_PATH}")
    print_info(f"Example config: {CONFIG_EXAMPLE_PATH}")
    console.print()
    Prompt.ask(f"[bold yellow]{t('press_enter_back')}[/bold yellow]")


# ---------------------------------------------------------------------------
# Click CLI group
# ---------------------------------------------------------------------------
@click.group(epilog="Examples:\n  passshield generate -l 20 -c 3\n  passshield generate --preset wifi --raw\n  passshield generate --passphrase --words 6\n  passshield generate --plain --no-color -l 16")
def cli():
    """PassShield - Generate secure passwords."""
    pass


@cli.command()
@click.option("--length", "-l", type=click.IntRange(min=MIN_LENGTH, max=MAX_LENGTH),
              default=None, help=f"Password length ({MIN_LENGTH}-{MAX_LENGTH})")
@click.option("--count", "-c", type=click.IntRange(min=1, max=1000),
              default=1, help="Number of passwords to generate")
@click.option("--no-upper", is_flag=True, help="Disable uppercase letters")
@click.option("--no-lower", is_flag=True, help="Disable lowercase letters")
@click.option("--no-digits", is_flag=True, help="Disable digits")
@click.option("--no-symbols", is_flag=True, help="Disable special symbols")
@click.option("--ambiguous", is_flag=True, help="Exclude ambiguous characters")
@click.option("-o", "--output", type=str, default=None, help="Output file path")
@click.option("--encrypt", is_flag=True, help="Encrypt the output file")
@click.option("--qr", is_flag=True, help="Render QR code in terminal (zero disk footprint)")
@click.option("--qr-save", type=str, default=None,
              help="Save QR code as PNG to PATH (security warning applies)")
@click.option("--no-strength", is_flag=True, help="Disable strength evaluation")
@click.option("--raw", "-q", is_flag=True, help="Raw output: print only passwords to stdout")
@click.option("--copy", is_flag=True, help="Copy password to clipboard")
@click.option("--clear-after", type=int, default=30,
              help="Seconds to wait before auto-clearing clipboard (0 to disable)")
@click.option("--preset", type=click.Choice(["api-key", "wifi", "grouped"]),
              default=None, help="Use a built-in preset (api-key, wifi, grouped)")
@click.option("--passphrase", is_flag=True, help="Generate a Diceware passphrase")
@click.option("--words", type=int, default=5,
              help="Number of words in passphrase (default: 5)")
@click.option("--separator", type=str, default="-",
              help="Separator between passphrase words (default: '-')")
@click.option("--capitalize", is_flag=True, help="Capitalize passphrase words")
@click.option("--include-number", is_flag=True, help="Append a random digit to passphrase")
@click.option("--check-pwned", is_flag=True, help="Check password against breach databases (k-Anonymity)")
@click.option("--plain", is_flag=True, help="Plain output (no panels/tables/colors)")
@click.option("--no-color", is_flag=True, help="Disable colored output")
def generate(length, count, no_upper, no_lower, no_digits, no_symbols,
             ambiguous, output, encrypt, qr, qr_save, no_strength,
             raw, copy, clear_after, preset, passphrase, words, separator,
             capitalize, include_number, check_pwned, plain, no_color):
    """Create secure passwords."""
    config = load_config()
    t = lambda key: get_text(key, "en")

    configure_console(no_color=no_color)

    if not raw and not plain:
        print_banner("en")

    if clear_after < 0:
        print_error("--clear-after must be 0 or greater")
        sys.exit(1)

    if preset and passphrase:
        print_error("Cannot use --preset and --passphrase together.")
        sys.exit(1)

    if not passphrase and (capitalize or include_number or words != 5 or separator != "-"):
        print_error("--words/--separator/--capitalize/--include-number require --passphrase.")
        sys.exit(1)

    if encrypt and not output:
        print_error("--encrypt requires --output.")
        sys.exit(1)

    if copy and count != 1:
        print_error("--copy supports a single password only. Use --count 1.")
        sys.exit(1)

    if raw:
        incompatible = []
        if output:
            incompatible.append("--output")
        if encrypt:
            incompatible.append("--encrypt")
        if qr_save:
            incompatible.append("--qr-save")
        if qr:
            incompatible.append("--qr")
        if check_pwned:
            incompatible.append("--check-pwned")
        if incompatible:
            print(f"Error: --raw cannot be combined with: {', '.join(incompatible)}", file=sys.stderr)
            sys.exit(1)

    use_upper = not no_upper
    use_lower = not no_lower
    use_digits = not no_digits
    use_symbols = not no_symbols

    # Handle presets first
    if preset:
        try:
            passwords = [_generate_with_preset(preset, length=length) for _ in range(count)]
        except ValueError as e:
            print_error(str(e))
            sys.exit(1)
    elif passphrase:
        try:
            passwords = [
                generate_passphrase(
                    word_count=words,
                    separator=separator,
                    capitalize=capitalize,
                    include_number=include_number,
                )
                for _ in range(count)
            ]
        except ValueError as e:
            print_error(str(e))
            sys.exit(1)
    else:
        pwd_length = length or config.get("default_length", 16)

        if not (use_upper or use_lower or use_digits or use_symbols):
            print_error("At least one character type must be selected.")
            sys.exit(1)

        try:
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
        except ValueError as e:
            print_error(str(e))
            sys.exit(1)

    # Raw mode: print only passwords to stdout
    if raw:
        for pwd in passwords:
            print(pwd)
        if copy:
            if len(passwords) == 1:
                tool = _find_clipboard_tool()
                if not tool:
                    print("Error: no clipboard utility found (wl-copy/wl-paste, xclip, or xsel).", file=sys.stderr)
                    sys.exit(1)
                ok, msg = copy_to_clipboard(passwords[0], tool)
                if not ok:
                    print(f"Error: {msg}", file=sys.stderr)
                    sys.exit(1)
                if clear_after > 0:
                    scheduled = schedule_clear_clipboard_detached(passwords[0], clear_after, tool)
                    if not scheduled:
                        print("Warning: could not schedule clipboard auto-clear.", file=sys.stderr)
            else:
                print("Error: --copy requires --count 1.", file=sys.stderr)
                sys.exit(1)
        sys.exit(0)

    # Normal mode: display each password
    for i, pwd in enumerate(passwords, 1):
        display_password_rich(
            pwd, i,
            show_strength=not no_strength and config.get("show_strength", True),
            show_qrcode=qr or bool(qr_save) or config.get("show_qrcode", False),
            check_pwned_flag=check_pwned,
            plain=plain,
        )
        if qr_save:
            save_path = qr_save
            if len(passwords) > 1:
                root, ext = os.path.splitext(qr_save)
                ext = ext or ".png"
                save_path = f"{root}_{i}{ext}"
            print_warning(
                f"Saving QR code to disk: {save_path}. "
                f"This writes an unencrypted visual copy of the password."
            )
            success, msg = generate_qr_code_png(pwd, save_path)
            if success:
                print_success(f"QR code saved to: {msg} (permissions: 0o600)")
            else:
                print_error(f"QR code generation failed: {msg}")

    if copy:
        if len(passwords) == 1:
            tool = _find_clipboard_tool()
            if tool:
                success, msg = copy_to_clipboard(passwords[0], tool)
                if success:
                    print_success(f"Copied to clipboard ({tool})")
                    if clear_after > 0:
                        scheduled = schedule_clear_clipboard_detached(passwords[0], clear_after, tool)
                        if scheduled:
                            print_info(f"Clipboard will auto-clear in {clear_after}s if unchanged")
                        else:
                            print_warning("Could not schedule clipboard auto-clear")
                else:
                    print_error(f"Clipboard copy failed: {msg}")
            else:
                print_error("No clipboard utility found (wl-copy, xclip, or xsel)")
        else:
            print_warning("--copy ignored when generating multiple passwords. Use --count 1.")

    if output:
        master_password = None
        if encrypt:
            master_password = ask_master_password()
        else:
            print_warning("Saving without encryption stores passwords in plaintext on disk.")
        save_passwords(passwords, output, encrypt=encrypt, master_password=master_password)


@cli.command()
@click.option("--no-color", is_flag=True, help="Disable colored output")
def interactive(no_color):
    """Start interactive menu mode."""
    configure_console(no_color=no_color)
    config = load_config()
    interactive_mode(config)


@cli.command(name="config")
@click.option("--no-color", is_flag=True, help="Disable colored output")
def config_cmd(no_color):
    """View current configuration."""
    configure_console(no_color=no_color)
    config = load_config()
    view_config(config)


@cli.command()
def version():
    """Show version information."""
    console.print("[bold]PassShield v2.1.0[/bold]")
    console.print("Built with rich, zxcvbn, click, cryptography, keyring, qrcode")


@cli.command()
@click.argument("file", type=click.Path(exists=True))
@click.option("--no-color", is_flag=True, help="Disable colored output")
def decrypt(file, no_color):
    """Decrypt a PassShield-encrypted password file."""
    configure_console(no_color=no_color)
    from core.storage import decrypt_data

    try:
        with open(file, "rb") as f:
            data = f.read()
    except Exception as e:
        print_error(f"Could not read file: {e}")
        sys.exit(1)

    master_password = ask_master_password("Enter master password for decryption: ", confirm=False)
    try:
        plaintext = decrypt_data(data, master_password)
    except ValueError as e:
        print_error(str(e))
        sys.exit(1)

    console.print(Panel.fit(plaintext, title="[bold]Decrypted content[/bold]", border_style="green"))


@cli.command(name="update")
def update_command():
    """Check for and apply updates from GitHub."""
    import subprocess

    print_info("Checking for updates from GitHub...")
    ref = os.environ.get("PASSHIELD_UPDATE_REF", "").strip()
    try:
        if ref:
            fetch = subprocess.run(["git", "fetch", "--depth", "1", "origin", ref], cwd=APP_DIR, capture_output=True, text=True, timeout=60)
            if fetch.returncode != 0:
                print_error(f"Update failed: {fetch.stderr.strip() or fetch.stdout.strip()}")
                return
            result = subprocess.run(["git", "checkout", "--detach", ref], cwd=APP_DIR, capture_output=True, text=True, timeout=60)
        else:
            result = subprocess.run(
                ["git", "pull", "--ff-only", "origin", "main"],
                cwd=APP_DIR,
                capture_output=True,
                text=True,
                timeout=60,
            )
        if result.returncode != 0:
            print_error(f"Update failed: {result.stderr.strip() or result.stdout.strip()}")
            return

        output = (result.stdout or "").strip()
        if "Already up to date" in output:
            print_success("You are already on the latest version.")
            return

        print_success("Code updated successfully.")
        print_info(output)

        # Reinstall dependencies automatically if a venv exists
        venv_python = os.path.join(APP_DIR, "venv", "bin", "python")
        if os.name == "nt":
            venv_python_win = os.path.join(APP_DIR, "venv", "Scripts", "python.exe")
            if os.path.exists(venv_python_win):
                venv_python = venv_python_win

        req_file = os.path.join(APP_DIR, "requirements.txt")
        if os.path.exists(venv_python) and os.path.exists(req_file):
            print_info("Installing/updating dependencies...")
            dep = subprocess.run(
                [venv_python, "-m", "pip", "install", "-r", req_file, "-q"],
                cwd=APP_DIR,
                capture_output=True,
                text=True,
                timeout=300,
            )
            if dep.returncode == 0:
                print_success("Dependencies are up to date.")
            else:
                print_warning(f"Dependency update failed: {dep.stderr.strip() or dep.stdout.strip()}")
                print_info(f"Run manually: {venv_python} -m pip install -r requirements.txt")
        else:
            print_info("No local venv detected; skipping dependency install.")

        print_success("Update complete. Please restart PassShield.")
    except FileNotFoundError:
        print_error("Git is not installed or not in PATH.")
    except subprocess.TimeoutExpired:
        print_error("Update timed out.")


def main():
    """Main function."""
    try:
        configure_console(no_color=bool(os.environ.get("NO_COLOR")))
        # If no arguments, start interactive menu mode
        if len(sys.argv) == 1:
            config = load_config()
            interactive_mode(config)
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
