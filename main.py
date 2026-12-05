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
from utils.banner import print_banner, print_menu_divider, VERSION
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


def _mask_secret(value: str, reveal: bool = False) -> str:
    if reveal:
        return value
    if len(value) <= 8:
        return "*" * len(value)
    return value[:2] + "*" * (len(value) - 6) + value[-4:]


def _ask_optional_int(prompt, default, min_val, max_val):
    """Ask for int; blank means default. Returns None on cancel."""
    raw = Prompt.ask(f"{prompt} (or 'c' to cancel)", default=str(default)).strip()
    if raw.lower() in {"c", "cancel", "back"}:
        return None
    try:
        val = int(raw)
    except ValueError:
        print_warning("Invalid number.")
        return _ask_optional_int(prompt, default, min_val, max_val)
    if val < min_val or val > max_val:
        print_warning(f"Please enter a value between {min_val} and {max_val}.")
        return _ask_optional_int(prompt, default, min_val, max_val)
    return val


def interactive_mode(config, plain: bool = False):
    """Interactive menu mode with rich interface."""
    t = lambda key: get_text(key, "en")
    display_plain = plain
    reveal_passwords = True
    clear_screen()
    print_banner("en")

    while True:
        mode_label = "plain" if display_plain else "rich"
        no_color_label = "on" if (console.no_color) else "off"
        console.print(Panel.fit(
            "[title]PassShield[/title] [muted]interactive menu[/muted]\n"
            "[muted]Mode:[/muted] [accent]" + mode_label + "[/accent]  [muted]|[/muted]  "
            "[muted]Passwords:[/muted] [success]visible[/success]  [muted]|[/muted]  "
            "[muted]No-color:[/muted] [warning]" + no_color_label + "[/warning]\n\n"
            "[bold green]Generate[/bold green]\n"
            "  [cyan]1)[/cyan] Custom password\n"
            "  [cyan]2)[/cyan] Preset [muted](api-key / wifi / grouped)[/muted]\n"
            "  [cyan]3)[/cyan] Passphrase [muted](Diceware)[/muted]\n\n"
            "[bold bright_blue]Tools[/bold bright_blue]\n"
            "  [bright_blue]4)[/bright_blue] Decrypt file\n"
            "  [bright_blue]5)[/bright_blue] View config\n\n"
            "[bold magenta]Settings[/bold magenta]\n"
            "  [magenta]6)[/magenta] Toggle display mode [muted](rich/plain)[/muted]\n"
            "  [magenta]7)[/magenta] Exit",
            border_style="bright_cyan",
            padding=(1, 2),
        ))
        choice = Prompt.ask("[cyan]>[/cyan] Choose an option", default="1").strip().lower()
        if choice in {"7", "8", "q", "exit"}:
            print_info("Goodbye!")
            return
        if choice in {"6"}:
            display_plain = not display_plain
            print_info(f"Display mode: {'plain' if display_plain else 'rich'}")
            continue
        if choice in {"5", "config"}:
            view_config(config, plain=display_plain, clear_first=not display_plain, show_banner=False)
            Prompt.ask("[muted]Press Enter to return to menu...[/muted]", default="")
            clear_screen()
            print_banner("en")
            continue
        if choice in {"4", "decrypt"}:
            file_path = ask_string("[cyan]>[/cyan] Encrypted file path (or 'c' to cancel)", default="")
            if not file_path or file_path.lower() in {"c", "cancel", "back"}:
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
                if display_plain:
                    print(plaintext)
                else:
                    console.print(Panel.fit(
                        f"[muted]File:[/muted] {file_path}\n[muted]Warning:[/muted] Sensitive content may remain in terminal scrollback.\n\n[secret]{plaintext}[/secret]",
                        title="[title]Decrypted content[/title]",
                        border_style="green",
                        padding=(0, 2),
                    ))
            except Exception as e:
                print_error(str(e))
            Prompt.ask("[bold yellow]Press Enter to continue...[/bold yellow]", default="")
            continue

        passwords = []
        if choice in {"2", "preset"}:
            preset = Prompt.ask("[cyan]>[/cyan] Preset (api-key/wifi/grouped, or 'c' to cancel)", default="wifi").strip().lower()
            if preset in {"c", "cancel", "back"}:
                continue
            if preset not in {"api-key", "wifi", "grouped"}:
                print_error("Unknown preset.")
                continue
            length_default = 64 if preset == "api-key" else 24
            length = _ask_optional_int("[cyan]>[/cyan] Length", default=length_default, min_val=MIN_LENGTH, max_val=MAX_LENGTH)
            if length is None:
                continue
            count = _ask_optional_int("[cyan]>[/cyan] How many passwords? (default 1)", default=1, min_val=1, max_val=1000)
            if count is None:
                continue
            try:
                passwords = [_generate_with_preset(preset, length=length) for _ in range(count)]
            except ValueError as e:
                print_error(str(e)); continue
        elif choice in {"3", "passphrase"}:
            words = _ask_optional_int("[cyan]>[/cyan] Word count (4-20)", default=5, min_val=4, max_val=20)
            if words is None: continue
            separator = ask_string("[cyan]>[/cyan] Separator (default '-', or 'c' to cancel)", default="-")
            if separator.lower() in {"c", "cancel", "back"}: continue
            separator = separator or "-"
            capitalize = ask_yes_no("[cyan]>[/cyan] Capitalize words?", default=False)
            include_number = ask_yes_no("[cyan]>[/cyan] Include number?", default=False)
            count = _ask_optional_int("[cyan]>[/cyan] How many passphrases? (default 1)", default=1, min_val=1, max_val=1000)
            if count is None: continue
            try:
                passwords = [generate_passphrase(word_count=words, separator=separator, capitalize=capitalize, include_number=include_number) for _ in range(count)]
            except ValueError as e:
                print_error(str(e)); continue
        else:
            length = _ask_optional_int(f"[cyan]>[/cyan] {t('enter_length')}", default=config.get("default_length", 16), min_val=config.get("min_length", MIN_LENGTH), max_val=config.get("max_length", MAX_LENGTH))
            if length is None: continue
            use_upper = ask_yes_no(f"[cyan]>[/cyan] {t('use_upper')}", default=config.get("use_uppercase", True))
            use_lower = ask_yes_no(f"[cyan]>[/cyan] {t('use_lower')}", default=config.get("use_lowercase", True))
            use_digits = ask_yes_no(f"[cyan]>[/cyan] {t('use_digits')}", default=config.get("use_digits", True))
            use_symbols = ask_yes_no(f"[cyan]>[/cyan] {t('use_symbols')}", default=config.get("use_symbols", True))
            exclude_amb = ask_yes_no(f"[cyan]>[/cyan] {t('exclude_ambiguous')}", default=config.get("exclude_ambiguous", False))
            count = _ask_optional_int(f"[cyan]>[/cyan] {t('how_many')}", default=config.get("default_count", 1), min_val=1, max_val=1000)
            if count is None: continue
            try:
                passwords = generate_multiple(count=count, length=length, use_upper=use_upper, use_lower=use_lower, use_digits=use_digits, use_symbols=use_symbols, exclude_ambiguous=exclude_amb, ensure_all_types=True)
            except ValueError as e:
                print_error(str(e)); continue

        show_strength = ask_yes_no("[cyan]>[/cyan] Show strength/entropy details?", default=config.get("show_strength", True))
        show_qr = ask_yes_no("[cyan]>[/cyan] Show QR in terminal?", default=config.get("show_qrcode", False))
        check_pwned_flag = ask_yes_no("[cyan]>[/cyan] Check breach database (k-Anonymity, network request)?", default=False)

        if check_pwned_flag:
            if not _prompt_sensitive_confirm("Network check: sends only first 5 chars of SHA-1 hash to HaveIBeenPwned (k-anonymity)."):
                check_pwned_flag = False

        print_menu_divider()
        for i, pwd in enumerate(passwords, 1):
            display_password_rich(
                pwd, i,
                show_strength=show_strength,
                show_qrcode=show_qr,
                check_pwned_flag=False,
                plain=display_plain,
                masked=False,
            )
            # check pwned on real password if requested (display already handled)
            if check_pwned_flag:
                from core.storage import check_pwned as _check_pwned
                res = _check_pwned(pwd)
                if res.get("checked"):
                    if res.get("found"):
                        print_warning(f"Password #{i}: found in breaches ({res.get('count', 0)} times)")
                    else:
                        print_success(f"Password #{i}: not found in known breaches")
                elif res.get("error"):
                    print_warning(f"Password #{i}: breach check failed ({res.get('error')})")
        if not reveal_passwords:
            print_info("Passwords are masked. Use menu option 7 to toggle reveal.")
        print_menu_divider()

        # Copy
        copy_it = ask_yes_no("[cyan]>[/cyan] Copy a password to clipboard?", default=False)
        if copy_it:
            if not _prompt_sensitive_confirm("Clipboard risk: other local apps may read clipboard contents."):
                copy_it = False
            else:
                idx = 1
                if len(passwords) > 1:
                    picked = _ask_optional_int("[cyan]>[/cyan] Which password number to copy?", default=1, min_val=1, max_val=len(passwords))
                    if picked is None:
                        copy_it = False
                    else:
                        idx = picked
                if copy_it:
                    tool = _find_clipboard_tool()
                    if tool:
                        selected = passwords[idx - 1]
                        ok, msg = copy_to_clipboard(selected, tool)
                        if ok:
                            print_success(f"Copied password #{idx} to clipboard ({tool})")
                            clear_after = _ask_optional_int("[cyan]>[/cyan] Auto-clear clipboard after seconds (0 to disable)", default=30, min_val=0, max_val=3600)
                            if clear_after is None:
                                clear_after = 0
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
            qr_path = ask_string("[cyan]>[/cyan] QR PNG path (or 'c' to cancel)", default="password_qr.png")
            if qr_path.lower() in {"c", "cancel", "back"}:
                qr_save = False
            elif not _prompt_sensitive_confirm(f"Save QR PNG to '{qr_path}' (unencrypted image of password)."):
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
                if not _prompt_sensitive_confirm(f"Save encrypted file to '{filename}' (permissions 0o600). You will be asked for master password next."):
                    save = False
                else:
                    master_password = ask_master_password()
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
    masked=False,
):
    """Display password with rich interface."""
    t = lambda key: get_text(key, "en")

    # Optional pwned check
    pwned_result = None
    if check_pwned_flag:
        print_info("Checking password against breach databases (k-Anonymity)...")
        pwned_result = check_pwned(password)

    masked_note = " (masked)" if masked else ""
    if plain:
        console.print(f"PASSWORD_{index}{masked_note}: {password}")
        if pwned_result and pwned_result.get("checked"):
            if pwned_result.get("found"):
                console.print(f"SECURITY: BREACH_FOUND count={pwned_result.get('count', 0)}")
            else:
                console.print("SECURITY: BREACH_NOT_FOUND")
        if show_strength:
            result = check_strength(password)
            console.print(f"STRENGTH: {result['level']} ({result['score']}/{result['max_score']})")
            console.print(f"ENTROPY: {result.get('entropy_bits', 0):.1f} bits")
            if result.get("crack_time"):
                console.print(f"CRACK_TIME: {result['crack_time']}")
            feedback = result.get("feedback") or []
            if feedback:
                for item in feedback[:4]:
                    console.print(f"NOTE: - {item}")
        if show_qrcode:
            console.print("QR:")
            console.print(generate_qr_ascii(password))
        console.print()
        return

    # Password panel
    panel_content = f"[secret]{password}[/secret]"
    if masked:
        panel_content += "\n[muted]Status: masked (hidden for safer display)[/muted]"
    if pwned_result and pwned_result.get("checked"):
        if pwned_result.get("found"):
            panel_content += f"\n[error]Breach alert:[/error] seen {pwned_result.get('count', 0)} times in data breaches"
        else:
            panel_content += "\n[success]Breach check:[/success] not found in known data breaches"

    title = f"[title]{t('password_label')} #{index}[/title]"
    if masked:
        title += " [muted](masked)[/muted]"
    console.print(Panel.fit(
        panel_content,
        title=title,
        border_style="bright_cyan",
        padding=(0, 2),
    ))

    if show_strength:
        result = check_strength(password)

        table = Table(title=f"[bold]{t('strength_label')}[/bold]", show_header=False, box=None, pad_edge=False)
        table.add_column("Metric", style="key", no_wrap=True)
        table.add_column("Value", style="value")

        level_color = result.get("color", "white")
        table.add_row("Level", f"[{level_color}]{result['level']}[/{level_color}]")
        table.add_row("Score", f"{result['score']}/{result['max_score']}")
        table.add_row("Entropy", f"{result.get('entropy_bits', 0):.1f} bits")
        if result.get("crack_time"):
            table.add_row("Crack Time", result["crack_time"])

        console.print(Panel.fit(table, title="[title]Analysis[/title]", border_style="bright_cyan", padding=(0, 1)))

        feedback = result.get("feedback") or []
        if feedback:
            lines = "\n".join(f"[muted]-[/muted] {item}" for item in feedback[:5])
            console.print(Panel.fit(lines, title="[title]Notes[/title]", border_style="yellow", padding=(0, 1)))

    if show_qrcode:
        qr_art = generate_qr_ascii(password)
        console.print(Panel.fit(qr_art, title=f"[title]{t('qr_label')}[/title]", border_style="cyan", padding=(0, 1)))

    console.print()

def view_config(config, plain: bool = False, *, clear_first: bool = False, show_banner: bool = False, pause: bool = False):
    """Display current configuration."""
    t = lambda key: get_text(key, "en")

    rows = [
        ("Default length", config.get("default_length", 16)),
        ("Default count", config.get("default_count", 1)),
        ("Uppercase", config.get("use_uppercase", True)),
        ("Lowercase", config.get("use_lowercase", True)),
        ("Digits", config.get("use_digits", True)),
        ("Symbols", config.get("use_symbols", True)),
        ("Exclude ambiguous", config.get("exclude_ambiguous", False)),
        ("Show strength", config.get("show_strength", True)),
        ("Show QR", config.get("show_qrcode", False)),
        ("Save to file", config.get("save_to_file", False)),
        ("Encrypt saved file", config.get("encrypt_saved_file", True)),
        ("Default filename", config.get("default_filename", "passwords.txt")),
        ("Language", config.get("language", "en")),
    ]

    if plain:
        for k, v in rows:
            print(f"{k}: {v}")
        print(f"User config: {USER_CONFIG_PATH}")
        print(f"Example config: {CONFIG_EXAMPLE_PATH}")
        return

    if clear_first:
        clear_screen()
    if show_banner:
        print_banner("en")

    table = Table(title="[title]Configuration[/title]", show_header=True, header_style="bold magenta", box=None, pad_edge=False)
    table.add_column("Setting", style="key")
    table.add_column("Value", style="value")
    for k, v in rows:
        table.add_row(k, str(v))

    console.print(Panel.fit(table, border_style="bright_blue", padding=(0, 1)))
    console.print(f"[muted]User config:[/muted] {USER_CONFIG_PATH}")
    console.print(f"[muted]Example config:[/muted] {CONFIG_EXAMPLE_PATH}")
    if pause:
        console.print()
        Prompt.ask(f"[bold yellow]{t('press_enter_back')}[/bold yellow]", default="")


# ---------------------------------------------------------------------------
# Click CLI group
# ---------------------------------------------------------------------------
def _auto_update_on_startup():
    """Check for updates on startup and apply them automatically when available."""
    # Keep raw/script output clean
    if "--raw" in sys.argv:
        return
    # Avoid recursion/noise when explicitly running update command
    if len(sys.argv) > 1 and sys.argv[1] in {"update", "--help", "-h", "version"}:
        return
    # Allow CI/tests/advanced users to disable explicitly
    if os.environ.get("PASSHIELD_NO_AUTO_UPDATE", "").strip() == "1":
        return
    if os.environ.get("PYTEST_CURRENT_TEST"):
        return
    if not os.path.isdir(os.path.join(APP_DIR, ".git")):
        return

    import subprocess
    ref = os.environ.get("PASSHIELD_UPDATE_REF", "").strip() or "main"
    try:
        fetch = subprocess.run(
            ["git", "fetch", "--depth", "1", "origin", ref],
            cwd=APP_DIR,
            capture_output=True,
            text=True,
            timeout=20,
        )
        if fetch.returncode != 0:
            return

        # Determine if update is available
        local = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=APP_DIR, capture_output=True, text=True, timeout=10,
        )
        remote_ref = ref if os.environ.get("PASSHIELD_UPDATE_REF", "").strip() else "origin/main"
        remote = subprocess.run(
            ["git", "rev-parse", remote_ref],
            cwd=APP_DIR, capture_output=True, text=True, timeout=10,
        )
        if local.returncode != 0 or remote.returncode != 0:
            return
        if local.stdout.strip() == remote.stdout.strip():
            return

        print_info("Update available. Applying update automatically...")
        if os.environ.get("PASSHIELD_UPDATE_REF", "").strip():
            result = subprocess.run(
                ["git", "checkout", "--detach", ref],
                cwd=APP_DIR, capture_output=True, text=True, timeout=60,
            )
        else:
            result = subprocess.run(
                ["git", "pull", "--ff-only", "origin", "main"],
                cwd=APP_DIR, capture_output=True, text=True, timeout=60,
            )
        if result.returncode != 0:
            print_warning(f"Auto-update failed: {result.stderr.strip() or result.stdout.strip()}")
            return

        # Reinstall dependencies automatically if a venv exists
        venv_python = os.path.join(APP_DIR, "venv", "bin", "python")
        if os.name == "nt":
            venv_python_win = os.path.join(APP_DIR, "venv", "Scripts", "python.exe")
            if os.path.exists(venv_python_win):
                venv_python = venv_python_win
        req_file = os.path.join(APP_DIR, "requirements.txt")
        if os.path.exists(venv_python) and os.path.exists(req_file):
            subprocess.run(
                [venv_python, "-m", "pip", "install", "-r", req_file, "-q"],
                cwd=APP_DIR, capture_output=True, text=True, timeout=300,
            )

        print_success("Update applied. Please run the command again.")
        sys.exit(0)
    except Exception:
        # Never break tool startup because of update check
        return


@click.group(epilog="""Examples:
  passshield generate -l 20 -c 3
  passshield generate --preset wifi --raw
  passshield generate --passphrase --words 6 --separator -
  passshield generate --mask --plain --no-color -l 16
  passshield config show --plain
  passshield decrypt passwords.txt.enc --plain""")
def cli():
    """PassShield - Secure password generator & strength analyzer."""
    _auto_update_on_startup()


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
@click.option("--mask", is_flag=True, help="Mask passwords in displayed output")
def generate(length, count, no_upper, no_lower, no_digits, no_symbols,
             ambiguous, output, encrypt, qr, qr_save, no_strength,
             raw, copy, clear_after, preset, passphrase, words, separator,
             capitalize, include_number, check_pwned, plain, no_color, mask):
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
            print_error(f"--raw cannot be combined with: {', '.join(incompatible)}")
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
            tool = _find_clipboard_tool()
            if not tool:
                print_error("No clipboard utility found (wl-copy/wl-paste, xclip, or xsel).")
                sys.exit(1)
            ok, msg = copy_to_clipboard(passwords[0], tool)
            if not ok:
                print_error(msg)
                sys.exit(1)
            if clear_after > 0:
                scheduled = schedule_clear_clipboard_detached(passwords[0], clear_after, tool)
                if not scheduled:
                    print_warning("Could not schedule clipboard auto-clear.")
        sys.exit(0)

    # Normal mode: display each password
    for i, pwd in enumerate(passwords, 1):
        shown_pwd = _mask_secret(pwd, reveal=not mask)
        qr_show = (qr or bool(qr_save) or config.get("show_qrcode", False)) and (not mask)
        display_password_rich(
            shown_pwd, i,
            show_strength=not no_strength and config.get("show_strength", True),
            show_qrcode=qr_show,
            check_pwned_flag=check_pwned,
            plain=plain,
            masked=bool(mask),
        )
        if mask and (qr or config.get("show_qrcode", False)):
            print_info("QR hidden while --mask is enabled.")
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
        # count==1 is enforced earlier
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

    if output:
        master_password = None
        if encrypt:
            master_password = ask_master_password()
        else:
            print_warning("Saving without encryption stores passwords in plaintext on disk.")
        save_passwords(passwords, output, encrypt=encrypt, master_password=master_password)


@cli.command()
@click.option("--no-color", is_flag=True, help="Disable colored output")
@click.option("--plain", is_flag=True, help="Plain output (no panels/tables)")
def interactive(no_color, plain):
    """Start interactive menu mode."""
    configure_console(no_color=no_color)
    config = load_config()
    interactive_mode(config, plain=plain)


@cli.group(name="config", invoke_without_command=True)
@click.option("--no-color", is_flag=True, help="Disable colored output")
@click.option("--plain", is_flag=True, help="Plain output (no panels/tables)")
@click.pass_context
def config_cmd(ctx, no_color, plain):
    """View or manage user configuration."""
    configure_console(no_color=no_color)
    ctx.ensure_object(dict)
    ctx.obj["plain"] = plain
    ctx.obj["no_color"] = no_color
    if ctx.invoked_subcommand is None:
        config = load_config()
        view_config(config, plain=plain)


@config_cmd.command(name="show")
@click.pass_context
def config_show(ctx):
    """Show effective configuration."""
    config = load_config()
    view_config(config, plain=ctx.obj.get("plain", False))


@config_cmd.command(name="set")
@click.argument("key")
@click.argument("value")
@click.pass_context
def config_set(ctx, key, value):
    """Set a user config value (stored in ~/.config/passshield/config.yaml)."""
    config = load_config()
    allowed = {
        "default_length": int,
        "default_count": int,
        "use_uppercase": bool,
        "use_lowercase": bool,
        "use_digits": bool,
        "use_symbols": bool,
        "exclude_ambiguous": bool,
        "show_strength": bool,
        "show_qrcode": bool,
        "save_to_file": bool,
        "encrypt_saved_file": bool,
        "default_filename": str,
        "language": str,
    }
    if key not in allowed:
        print_error(f"Unknown config key: {key}")
        print_info("Allowed keys: " + ", ".join(allowed.keys()))
        sys.exit(1)

    typ = allowed[key]
    try:
        if typ is bool:
            v = value.strip().lower()
            if v in {"1", "true", "yes", "y", "on"}:
                parsed = True
            elif v in {"0", "false", "no", "n", "off"}:
                parsed = False
            else:
                raise ValueError("expected boolean (true/false)")
        elif typ is int:
            parsed = int(value)
        else:
            parsed = value
    except ValueError as e:
        print_error(f"Invalid value for {key}: {e}")
        sys.exit(1)

    config[key] = parsed
    config = _validated_config(config)
    to_save = {k: config[k] for k in allowed.keys()}
    if save_user_config(to_save):
        print_success(f"Set {key} = {config.get(key)}")


@config_cmd.command(name="reset")
def config_reset():
    """Reset user config (deletes ~/.config/passshield/config.yaml)."""
    try:
        if os.path.exists(USER_CONFIG_PATH):
            os.remove(USER_CONFIG_PATH)
            print_success(f"Reset user config: {USER_CONFIG_PATH}")
        else:
            print_info("No user config file to reset.")
    except OSError as e:
        print_error(f"Could not reset config: {e}")
        sys.exit(1)


@cli.command()
@click.option("--no-color", is_flag=True, help="Disable colored output")
def version(no_color):
    """Show version information."""
    configure_console(no_color=no_color)
    console.print(f"[title]PassShield[/title] [muted]v{VERSION}[/muted]")
    console.print("[muted]Secure Password Generator & Strength Analyzer[/muted]")
    console.print("[muted]Developer:[/muted] https://github.com/t1haaa")
    console.print("[muted]Built with:[/muted] rich, zxcvbn, click, cryptography, keyring, qrcode")


@cli.command()
@click.argument("file", type=click.Path(exists=True))
@click.option("--no-color", is_flag=True, help="Disable colored output")
@click.option("--plain", is_flag=True, help="Plain output (no panels/colors)")
def decrypt(file, no_color, plain):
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

    if plain:
        print(plaintext)
    else:
        console.print(Panel.fit(
            f"[muted]File:[/muted] {file}\n[muted]Warning:[/muted] Sensitive content may remain in terminal scrollback.\n\n[secret]{plaintext}[/secret]",
            title="[title]Decrypted content[/title]",
            border_style="green",
            padding=(0, 2),
        ))


@cli.command(name="update")
@click.option("--no-color", is_flag=True, help="Disable colored output")
def update_command(no_color):
    """Check for and apply updates from GitHub."""
    configure_console(no_color=no_color)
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
            _auto_update_on_startup()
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
