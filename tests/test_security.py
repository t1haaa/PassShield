"""
Comprehensive unit tests for PassShield v2.1.0

Covers:
- --raw / silent output mode
- --preset (api-key, wifi, grouped)
- --passphrase (Diceware)
- Entropy calculation
- Clipboard utilities
- k-Anonymity password hashing
- Input validation
- File permissions
"""

import os
import sys
import math
import hashlib
import tempfile
import unittest
from unittest.mock import patch, MagicMock, mock_open

# Ensure the package root is on the path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from click.testing import CliRunner
from main import cli, _generate_with_preset, _resolve_preset
from core.generator import (
    generate_password,
    generate_passphrase,
    generate_api_key,
    generate_wifi_password,
    generate_grouped_password,
    generate_multiple,
    MIN_LENGTH,
    MAX_LENGTH,
)
from core.strength import calculate_entropy, check_strength
from core.storage import check_pwned
from utils.clipboard import _find_clipboard_tool, copy_to_clipboard, schedule_clear_clipboard


class TestRawMode(unittest.TestCase):
    """Test --raw / -q flag for script-friendly output."""

    def setUp(self):
        self.runner = CliRunner()

    def test_raw_output_prints_only_passwords(self):
        """--raw should print only passwords to stdout, no banner/colors."""
        result = self.runner.invoke(cli, ["generate", "--raw", "--length", "16", "--count", "2"])
        self.assertEqual(result.exit_code, 0)
        lines = [l for l in result.output.strip().split("\n") if l.strip()]
        self.assertEqual(len(lines), 2)
        # Each line should be exactly 16 chars (no ANSI, no panel)
        for line in lines:
            self.assertEqual(len(line), 16)

    def test_raw_short_flag(self):
        """-q should work the same as --raw."""
        result = self.runner.invoke(cli, ["generate", "-q", "--length", "12"])
        self.assertEqual(result.exit_code, 0)
        lines = [l for l in result.output.strip().split("\n") if l.strip()]
        self.assertEqual(len(lines), 1)
        self.assertEqual(len(lines[0]), 12)

    def test_raw_no_banner_or_progress(self):
        """Raw mode should not contain rich panel, banner, or progress characters."""
        result = self.runner.invoke(cli, ["generate", "--raw", "--length", "16"])
        self.assertEqual(result.exit_code, 0)
        self.assertNotIn("╔", result.output)
        self.assertNotIn("║", result.output)
        self.assertNotIn("PASSWORD", result.output)
        self.assertNotIn("Generating", result.output)

    def test_raw_no_banner(self):
        """Raw mode should not contain rich panel/banner characters."""
        result = self.runner.invoke(cli, ["generate", "--raw", "--length", "16"])
        self.assertEqual(result.exit_code, 0)
        self.assertNotIn("╔", result.output)
        self.assertNotIn("║", result.output)
        self.assertNotIn("PASSWORD", result.output)


class TestPresets(unittest.TestCase):
    """Test --preset functionality."""

    def setUp(self):
        self.runner = CliRunner()

    def test_resolve_preset(self):
        """_resolve_preset should return correct params for each preset."""
        for name in ["api-key", "wifi", "grouped"]:
            params = _resolve_preset(name)
            self.assertIn("type", params)
            self.assertIn("length", params)

    def test_unknown_preset_raises(self):
        """Unknown preset name should raise ValueError."""
        with self.assertRaises(ValueError):
            _resolve_preset("nonexistent")

    def test_generate_with_preset_api_key(self):
        """api-key preset should generate a URL-safe token."""
        pwd = _generate_with_preset("api-key", length=32)
        self.assertEqual(len(pwd), 32)
        # URL-safe base64 uses A-Z, a-z, 0-9, -, _
        import string
        safe_chars = set(string.ascii_letters + string.digits + "-_")
        self.assertTrue(all(c in safe_chars for c in pwd),
                        f"API key contains unsafe chars: {set(pwd) - safe_chars}")

    def test_generate_with_preset_wifi(self):
        """wifi preset should exclude unsafe router symbols."""
        pwd = _generate_with_preset("wifi", length=24)
        self.assertEqual(len(pwd), 24)
        unsafe = set('"\\ ')
        found = set(pwd) & unsafe
        self.assertEqual(found, set(),
                         f"WiFi password contains unsafe chars: {found}")

    def test_generate_with_preset_grouped(self):
        """grouped preset should contain separators."""
        pwd = _generate_with_preset("grouped", length=24, chunk_size=4, separator="-")
        self.assertIn("-", pwd)
        parts = pwd.split("-")
        # Each chunk (except maybe last) should be 4 chars
        for part in parts[:-1]:
            self.assertEqual(len(part), 4)

    def test_cli_preset_api_key(self):
        """CLI --preset api-key should work."""
        result = self.runner.invoke(cli, ["generate", "--preset", "api-key", "--raw"])
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(len(result.output.strip()), 64)

    def test_cli_preset_wifi(self):
        """CLI --preset wifi should work."""
        result = self.runner.invoke(cli, ["generate", "--preset", "wifi", "--raw"])
        self.assertEqual(result.exit_code, 0)
        self.assertEqual(len(result.output.strip()), 24)

    def test_cli_preset_grouped(self):
        """CLI --preset grouped should work."""
        result = self.runner.invoke(cli, ["generate", "--preset", "grouped", "--raw"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("-", result.output.strip())


class TestDicewarePassphrase(unittest.TestCase):
    """Test --passphrase (Diceware) functionality."""

    def test_generate_passphrase_default(self):
        """Default passphrase should have 5 words separated by '-'."""
        pwd = generate_passphrase()
        words = pwd.split("-")
        self.assertEqual(len(words), 5)
        for w in words:
            self.assertTrue(w.islower(), f"Word '{w}' should be lowercase")

    def test_generate_passphrase_custom_count(self):
        """Custom word count should work."""
        pwd = generate_passphrase(word_count=3)
        self.assertEqual(len(pwd.split("-")), 3)

    def test_generate_passphrase_custom_separator(self):
        """Custom separator should work."""
        pwd = generate_passphrase(word_count=3, separator=" ")
        self.assertIn(" ", pwd)
        self.assertEqual(len(pwd.split(" ")), 3)

    def test_generate_passphrase_capitalize(self):
        """Capitalize flag should capitalize each word."""
        pwd = generate_passphrase(word_count=3, capitalize=True, separator="|")
        for w in pwd.split("|"):
            self.assertTrue(w[0].isupper(), f"Word '{w}' should be capitalized")

    def test_generate_passphrase_include_number(self):
        """Include number flag should append a digit."""
        pwd = generate_passphrase(word_count=3, include_number=True)
        self.assertTrue(pwd[-1].isdigit(), f"Last char '{pwd[-1]}' should be a digit")

    def test_generate_passphrase_secrets_only(self):
        """Verify secrets module is used (not random)."""
        import core.generator as gen_module
        source = open(gen_module.__file__, "r").read()
        self.assertNotIn("import random", source,
                         "Non-cryptographic 'random' module must not be used")
        self.assertIn("import secrets", source)

    def test_passphrase_word_count_validation(self):
        """word_count < 1 should raise ValueError."""
        with self.assertRaises(ValueError):
            generate_passphrase(word_count=0)

    def test_cli_passphrase(self):
        """CLI --passphrase should work."""
        runner = CliRunner()
        result = runner.invoke(cli, ["generate", "--passphrase", "--raw"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("-", result.output.strip())


class TestEntropyCalculation(unittest.TestCase):
    """Test mathematical entropy calculation."""

    def test_entropy_lowercase_only(self):
        """8 lowercase chars: 8 * log2(26) ≈ 37.6 bits."""
        entropy = calculate_entropy("abcdefgh", charset_size=26)
        expected = 8 * math.log2(26)
        self.assertAlmostEqual(entropy, expected, places=1)

    def test_entropy_alphanumeric(self):
        """16 alphanumeric chars: 16 * log2(62) ≈ 95.4 bits."""
        entropy = calculate_entropy("aB3xY9zL2mN4pQ7R", charset_size=62)
        expected = 16 * math.log2(62)
        self.assertAlmostEqual(entropy, expected, places=1)

    def test_entropy_passphrase(self):
        """5-word Diceware passphrase: 5 * log2(1300) ≈ 55.2 bits."""
        entropy = calculate_entropy(
            "apple-banana-cherry-date-elderberry",
            is_passphrase=True,
            wordlist_size=1300,
            word_count=5,
        )
        expected = 5 * math.log2(1300)
        self.assertAlmostEqual(entropy, expected, places=1)

    def test_entropy_in_check_strength(self):
        """check_strength should include entropy_bits in result."""
        result = check_strength("Str0ng!Pass#Word123")
        self.assertIn("entropy_bits", result)
        self.assertGreater(result["entropy_bits"], 0)
        self.assertIsInstance(result["entropy_bits"], float)

    def test_entropy_charset_detection(self):
        """_detect_charset_size should count enabled character sets."""
        from core.strength import _detect_charset_size
        # Lowercase + uppercase + digits + symbols = 94
        size = _detect_charset_size("Abc123!@#")
        self.assertGreaterEqual(size, 62)  # at least lower+upper+digit
        self.assertLessEqual(size, 94)     # at most all four


class TestKAnonymityHashing(unittest.TestCase):
    """Test k-Anonymity password hashing for breach checking."""

    def test_sha1_prefix(self):
        """SHA-1 prefix should be first 5 hex chars (uppercase)."""
        password = "password"
        sha1 = hashlib.sha1(password.encode("utf-8")).hexdigest().upper()
        prefix = sha1[:5]
        self.assertEqual(len(prefix), 5)
        self.assertTrue(all(c in "0123456789ABCDEF" for c in prefix))

    @patch("urllib.request.urlopen")
    def test_check_pwned_structure(self, mock_urlopen):
        """check_pwned should return dict with expected keys."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.read.return_value = b"ABCDEF0123456789ABCDEF0123456789ABC:1\n"
        mock_urlopen.return_value.__enter__.return_value = mock_response

        result = check_pwned("nonexistentpassword12345")
        self.assertIn("found", result)
        self.assertIn("count", result)
        self.assertIn("error", result)
        self.assertIn("checked", result)
        self.assertIsInstance(result["found"], bool)
        self.assertIsInstance(result["count"], int)

    @patch("urllib.request.urlopen")
    def test_check_pwned_found(self, mock_urlopen):
        """Mocked API returning a matching suffix should report found=True."""
        # SHA-1 of "password" = 5BAA61E4C9B93F3F0682250B6CF8331B7EE68FD8
        # Prefix: 5BAA6, Suffix: 1E4C9B93F3F0682250B6CF8331B7EE68FD8
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.read.return_value = b"1E4C9B93F3F0682250B6CF8331B7EE68FD8:3\n"
        mock_urlopen.return_value.__enter__.return_value = mock_response

        result = check_pwned("password")
        self.assertTrue(result["checked"])
        self.assertTrue(result["found"])
        self.assertEqual(result["count"], 3)

    @patch("urllib.request.urlopen")
    def test_check_pwned_not_found(self, mock_urlopen):
        """Mocked API without matching suffix should report found=False."""
        mock_response = MagicMock()
        mock_response.status = 200
        mock_response.read.return_value = b"00000:1\n11111:2\n"
        mock_urlopen.return_value.__enter__.return_value = mock_response

        result = check_pwned("securepasswordxyz")
        self.assertTrue(result["checked"])
        self.assertFalse(result["found"])
        self.assertEqual(result["count"], 0)

    @patch("urllib.request.urlopen")
    def test_check_pwned_network_error(self, mock_urlopen):
        """Network error should be handled gracefully."""
        mock_urlopen.side_effect = Exception("Network unreachable")
        result = check_pwned("anypassword")
        self.assertFalse(result["checked"])
        self.assertIsNotNone(result["error"])


class TestClipboardUtilities(unittest.TestCase):
    """Test clipboard detection and copy functions."""

    def test_find_clipboard_tool(self):
        """_find_clipboard_tool should return a string or None."""
        tool = _find_clipboard_tool()
        self.assertTrue(tool is None or isinstance(tool, str))

    @patch("utils.clipboard.shutil.which")
    @patch("utils.clipboard._find_clipboard_tool")
    @patch("utils.clipboard.subprocess.run")
    def test_copy_to_clipboard_wl_copy(self, mock_run, mock_find, mock_which):
        """wl-copy should be called correctly when wl-paste is available."""
        mock_find.return_value = "wl-copy"
        mock_which.side_effect = lambda name: "/usr/bin/" + name if name in ("wl-copy", "wl-paste") else None
        mock_run.return_value = MagicMock(returncode=0)
        success, msg = copy_to_clipboard("testpass123", "wl-copy")
        self.assertTrue(success)
        mock_run.assert_called_once()
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], "wl-copy")

    @patch("utils.clipboard._find_clipboard_tool")
    @patch("utils.clipboard.subprocess.run")
    def test_copy_to_clipboard_xclip(self, mock_run, mock_find):
        """xclip should be called with -selection clipboard."""
        mock_find.return_value = "xclip"
        mock_run.return_value = MagicMock(returncode=0)
        success, msg = copy_to_clipboard("testpass123", "xclip")
        self.assertTrue(success)
        args = mock_run.call_args[0][0]
        self.assertIn("-selection", args)
        self.assertIn("clipboard", args)

    def test_copy_no_tool(self):
        """copy_to_clipboard with no tool should return False."""
        success, msg = copy_to_clipboard("test", None)
        self.assertFalse(success)
        self.assertIn("No clipboard utility", msg)


class TestInputValidation(unittest.TestCase):
    """Verify that invalid inputs raise clear ValueError exceptions."""

    def test_length_too_short(self):
        with self.assertRaises(ValueError):
            generate_password(length=MIN_LENGTH - 1)

    def test_length_too_long(self):
        with self.assertRaises(ValueError):
            generate_password(length=MAX_LENGTH + 1)

    def test_no_character_sets_enabled(self):
        with self.assertRaises(ValueError):
            generate_password(length=16, use_upper=False, use_lower=False,
                              use_digits=False, use_symbols=False)

    def test_length_smaller_than_required_sets(self):
        with self.assertRaises(ValueError):
            generate_password(length=2, use_upper=True, use_lower=True,
                              use_digits=True, use_symbols=True)

    def test_non_integer_length(self):
        with self.assertRaises(ValueError):
            generate_password(length="abc")  # type: ignore[arg-type]


class TestPasswordCharacterConstraints(unittest.TestCase):
    """Verify generated passwords satisfy all selected character constraints."""

    def test_contains_uppercase(self):
        pwd = generate_password(length=50, use_upper=True, use_lower=False,
                                use_digits=False, use_symbols=False)
        self.assertTrue(any(c.isupper() for c in pwd))

    def test_contains_lowercase(self):
        pwd = generate_password(length=50, use_upper=False, use_lower=True,
                                use_digits=False, use_symbols=False)
        self.assertTrue(any(c.islower() for c in pwd))

    def test_contains_digits(self):
        pwd = generate_password(length=50, use_upper=False, use_lower=False,
                                use_digits=True, use_symbols=False)
        self.assertTrue(any(c.isdigit() for c in pwd))

    def test_contains_symbols(self):
        pwd = generate_password(length=50, use_upper=False, use_lower=False,
                                use_digits=False, use_symbols=True)
        import string
        symbols = set("!@#$%^&*()-_=+[]{}|;:,.<>?/~`")
        self.assertTrue(any(c in symbols for c in pwd))

    def test_excludes_ambiguous_characters(self):
        pwd = generate_password(length=100, use_upper=True, use_lower=True,
                                use_digits=True, use_symbols=True,
                                exclude_ambiguous=True)
        ambiguous = set("Il1O0S5Zs2zB8")
        found = set(pwd) & ambiguous
        self.assertEqual(found, set())

    def test_length_matches_requested(self):
        for length in [8, 16, 32, 64, 128]:
            pwd = generate_password(length=length)
            self.assertEqual(len(pwd), length)

    def test_generate_multiple_count(self):
        passwords = generate_multiple(count=5, length=16)
        self.assertEqual(len(passwords), 5)
        self.assertEqual(len(set(passwords)), 5)

    def test_cryptographically_secure_module(self):
        import core.generator as gen_module
        source = open(gen_module.__file__, "r").read()
        self.assertNotIn("import random", source)
        self.assertIn("import secrets", source)

    def test_wifi_excludes_unsafe_symbols(self):
        pwd = generate_wifi_password(length=50)
        unsafe = set('"\\ ')
        found = set(pwd) & unsafe
        self.assertEqual(found, set())

    def test_api_key_url_safe(self):
        pwd = generate_api_key(length=32)
        import string
        safe_chars = set(string.ascii_letters + string.digits + "-_")
        self.assertTrue(all(c in safe_chars for c in pwd))

    def test_grouped_has_separators(self):
        pwd = generate_grouped_password(length=24, chunk_size=4, separator="-")
        self.assertIn("-", pwd)
        parts = pwd.split("-")
        for part in parts[:-1]:
            self.assertEqual(len(part), 4)


class TestFilePermissions(unittest.TestCase):
    """Verify that saved password files use strict 0o600 permissions (POSIX only)."""

    @unittest.skipIf(sys.platform.startswith("win"),
                     "POSIX file permissions (0o600) are not enforced on Windows")
    def test_save_creates_0o600_permissions(self):
        import os
        import stat
        from core.storage import save_passwords_secure

        with tempfile.TemporaryDirectory() as tmpdir:
            filepath = os.path.join(tmpdir, "passwords.txt")
            success, msg = save_passwords_secure(
                passwords=["TestPass123!"],
                filename=filepath,
                encrypt=False,
            )
            self.assertTrue(success, f"Save failed: {msg}")
            file_stat = os.stat(filepath)
            mode = stat.S_IMODE(file_stat.st_mode)
            self.assertEqual(mode, 0o600,
                             f"Expected 0o600, got {oct(mode)}")


if __name__ == "__main__":
    import math
    unittest.main()

class TestUIUXImprovements(unittest.TestCase):
    """Tests for UI/UX improvements (plain/no-color, validation, commands)."""

    def setUp(self):
        self.runner = CliRunner()

    def test_plain_no_color_output(self):
        result = self.runner.invoke(cli, ["generate", "--plain", "--no-color", "-l", "16"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("Password #1:", result.output)
        self.assertIn("Strength:", result.output)
        self.assertIn("Entropy:", result.output)

    def test_copy_multiple_rejected_early(self):
        result = self.runner.invoke(cli, ["generate", "-l", "16", "-c", "2", "--copy"])
        self.assertNotEqual(result.exit_code, 0)

    def test_encrypt_without_output_rejected(self):
        result = self.runner.invoke(cli, ["generate", "-l", "16", "--encrypt"])
        self.assertNotEqual(result.exit_code, 0)

    def test_decrypt_command_help(self):
        result = self.runner.invoke(cli, ["decrypt", "--help"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("Decrypt", result.output)

    def test_version_command(self):
        result = self.runner.invoke(cli, ["version"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("PassShield", result.output)

    def test_config_command_shows_settings(self):
        result = self.runner.invoke(cli, ["config", "--no-color"], input="\n")
        self.assertEqual(result.exit_code, 0)
        self.assertIn("Default length", result.output)

    def test_config_show_plain(self):
        result = self.runner.invoke(cli, ["config", "--plain"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("Default length:", result.output)
        self.assertIn("User config:", result.output)

    def test_version_no_color(self):
        result = self.runner.invoke(cli, ["version", "--no-color"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("PassShield", result.output)

    def test_generate_mask(self):
        result = self.runner.invoke(cli, ["generate", "--plain", "--no-color", "--mask", "-l", "16"])
        self.assertEqual(result.exit_code, 0)
        self.assertIn("Password #1:", result.output)
        self.assertIn("*", result.output)

    def test_decrypt_plain(self):
        # create encrypted file then decrypt with --plain
        from core.storage import save_passwords_secure
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "pw.txt.enc")
            ok, _ = save_passwords_secure(["secret123"], path, encrypt=True, master_password="masterpass")
            self.assertTrue(ok)
            result = self.runner.invoke(cli, ["decrypt", path, "--plain"], input="masterpass\n")
            self.assertEqual(result.exit_code, 0)
            self.assertIn("secret123", result.output)

    def test_config_set_reset(self):
        import main as main_mod
        with tempfile.TemporaryDirectory() as td:
            orig_dir = main_mod.USER_CONFIG_DIR
            orig_path = main_mod.USER_CONFIG_PATH
            try:
                main_mod.USER_CONFIG_DIR = td
                main_mod.USER_CONFIG_PATH = os.path.join(td, "config.yaml")
                r = self.runner.invoke(cli, ["config", "set", "default_length", "20"])
                self.assertEqual(r.exit_code, 0)
                self.assertIn("Set default_length = 20", r.output)
                r2 = self.runner.invoke(cli, ["config", "--plain", "show"])
                self.assertEqual(r2.exit_code, 0)
                self.assertIn("Default length: 20", r2.output)
                r3 = self.runner.invoke(cli, ["config", "reset"])
                self.assertEqual(r3.exit_code, 0)
                self.assertFalse(os.path.exists(main_mod.USER_CONFIG_PATH))
            finally:
                main_mod.USER_CONFIG_DIR = orig_dir
                main_mod.USER_CONFIG_PATH = orig_path

