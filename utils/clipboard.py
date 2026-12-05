"""
Cross-platform clipboard utilities for Linux (Wayland / X11).

Detects and uses native clipboard utilities:
- wl-copy (Wayland)
- xclip (X11)
- xsel (X11 fallback)

Provides secure copy with optional auto-clear timer that only clears
if the clipboard still contains the copied password.
"""

import json
import os
import shutil
import subprocess
import sys
import threading
import time


def _find_clipboard_tool() -> str | None:
    """Detect the first available clipboard utility on the system.

    Returns:
        str | None: Command name (e.g., "wl-copy", "xclip", "xsel") or None.
    """
    for tool in ("wl-copy", "xclip", "xsel"):
        if not shutil.which(tool):
            continue
        # Wayland needs wl-paste as well for read/verify/auto-clear.
        if tool == "wl-copy" and not shutil.which("wl-paste"):
            continue
        return tool
    return None


def copy_to_clipboard(text: str, tool: str | None = None) -> tuple[bool, str]:
    """Copy text to the system clipboard using the best available tool.

    Args:
        text: The text to copy.
        tool: Explicit tool name ("wl-copy", "xclip", "xsel") or None to auto-detect.

    Returns:
        (bool, str): (success, message_or_tool_used)
    """
    if tool is None:
        tool = _find_clipboard_tool()

    if tool is None:
        return False, "No clipboard utility found (wl-copy, xclip, or xsel)"

    if tool == "wl-copy" and not shutil.which("wl-paste"):
        return False, "wl-paste is required for Wayland clipboard verification/auto-clear"

    try:
        if tool == "wl-copy":
            subprocess.run(
                [tool],
                input=text.encode("utf-8"),
                check=True,
                timeout=5,
                capture_output=True,
            )
        elif tool == "xclip":
            subprocess.run(
                [tool, "-selection", "clipboard"],
                input=text.encode("utf-8"),
                check=True,
                timeout=5,
                capture_output=True,
            )
        elif tool == "xsel":
            subprocess.run(
                [tool, "-i", "-b"],
                input=text.encode("utf-8"),
                check=True,
                timeout=5,
                capture_output=True,
            )
        else:
            return False, f"Unsupported clipboard tool: {tool}"

        return True, tool
    except (subprocess.SubprocessError, FileNotFoundError, OSError) as e:
        return False, f"Clipboard copy failed: {e}"


def get_clipboard(tool: str | None = None) -> tuple[bool, str]:
    """Read current clipboard contents.

    Args:
        tool: Explicit tool name or None to auto-detect.

    Returns:
        (bool, str): (success, clipboard_contents_or_error)
    """
    if tool is None:
        tool = _find_clipboard_tool()

    if tool is None:
        return False, "No clipboard utility found"

    try:
        if tool == "wl-copy":
            read_cmd = ["wl-paste", "--no-newline"]
            if not shutil.which("wl-paste"):
                return False, "wl-paste not found"
            result = subprocess.run(
                read_cmd,
                capture_output=True,
                timeout=5,
            )
        elif tool == "xclip":
            result = subprocess.run(
                [tool, "-selection", "clipboard", "-o"],
                capture_output=True,
                timeout=5,
            )
        elif tool == "xsel":
            result = subprocess.run(
                [tool, "-o", "-b"],
                capture_output=True,
                timeout=5,
            )
        else:
            return False, f"Unsupported clipboard tool: {tool}"

        if result.returncode == 0:
            return True, result.stdout.decode("utf-8", errors="replace")
        return False, f"Clipboard read failed (exit {result.returncode})"
    except (subprocess.SubprocessError, FileNotFoundError, OSError) as e:
        return False, f"Clipboard read failed: {e}"


def schedule_clear_clipboard(
    password: str,
    delay_seconds: int,
    tool: str | None = None,
) -> threading.Thread | None:
    """Spawn a timer thread that clears the clipboard after a delay,
    but only if the clipboard still contains the given password.

    Args:
        password: The password that was copied.
        delay_seconds: Seconds to wait before clearing (0 to disable).
        tool: Explicit clipboard tool or None to auto-detect.

    Returns:
        threading.Thread | None: The timer thread, or None if disabled/failed.
    """
    if delay_seconds <= 0:
        return None

    if tool is None:
        tool = _find_clipboard_tool()
    if tool is None:
        return None

    def _clear_if_still_password() -> None:
        time.sleep(delay_seconds)
        success, current = get_clipboard(tool)
        if success and current.strip() == password:
            try:
                if tool == "wl-copy":
                    subprocess.run(
                        [tool],
                        input=b"",
                        check=True,
                        timeout=5,
                        capture_output=True,
                    )
                elif tool == "xclip":
                    subprocess.run(
                        [tool, "-selection", "clipboard"],
                        input=b"",
                        check=True,
                        timeout=5,
                        capture_output=True,
                    )
                elif tool == "xsel":
                    subprocess.run(
                        [tool, "-c", "-b"],
                        check=True,
                        timeout=5,
                        capture_output=True,
                    )
            except (subprocess.SubprocessError, FileNotFoundError, OSError):
                pass  # Best-effort clear; don't crash

    thread = threading.Thread(target=_clear_if_still_password, daemon=True)
    thread.start()
    return thread


def schedule_clear_clipboard_detached(
    password: str,
    delay_seconds: int,
    tool: str | None = None,
) -> bool:
    """Schedule clipboard clear in a detached background process.

    Use this when the main process may exit immediately (e.g. --raw mode).

    The password is passed via stdin (not argv) to avoid exposing it in
    process listings.

    Args:
        password: The password that was copied.
        delay_seconds: Seconds to wait before clearing (0 to disable).
        tool: Explicit clipboard tool or None to auto-detect.

    Returns:
        bool: True if a detached clearer was started.
    """
    if delay_seconds <= 0:
        return False

    if tool is None:
        tool = _find_clipboard_tool()
    if tool is None:
        return False
    if tool == "wl-copy" and not shutil.which("wl-paste"):
        return False

    code = r"""
import json, subprocess, sys, time
data = json.load(sys.stdin)
password, delay, tool = data['password'], int(data['delay']), data['tool']
time.sleep(delay)
try:
    if tool == 'wl-copy':
        r = subprocess.run(['wl-paste', '--no-newline'], capture_output=True, timeout=5)
        if r.returncode == 0 and r.stdout.decode('utf-8', errors='replace').strip() == password:
            subprocess.run(['wl-copy'], input=b'', check=True, timeout=5, capture_output=True)
    elif tool == 'xclip':
        r = subprocess.run([tool, '-selection', 'clipboard', '-o'], capture_output=True, timeout=5)
        if r.returncode == 0 and r.stdout.decode('utf-8', errors='replace').strip() == password:
            subprocess.run([tool, '-selection', 'clipboard'], input=b'', check=True, timeout=5, capture_output=True)
    elif tool == 'xsel':
        r = subprocess.run([tool, '-o', '-b'], capture_output=True, timeout=5)
        if r.returncode == 0 and r.stdout.decode('utf-8', errors='replace').strip() == password:
            subprocess.run([tool, '-c', '-b'], check=True, timeout=5, capture_output=True)
except Exception:
    pass
"""
    try:
        payload = json.dumps({"password": password, "delay": delay_seconds, "tool": tool})
        kwargs = {
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
            "stdin": subprocess.PIPE,
            "close_fds": True,
        }
        if os.name == "nt":
            kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS
        else:
            kwargs["start_new_session"] = True
        proc = subprocess.Popen([sys.executable, "-c", code], **kwargs)
        try:
            if proc.stdin:
                proc.stdin.write(payload.encode("utf-8"))
                proc.stdin.close()
        except Exception:
            pass
        return True
    except Exception:
        return False
