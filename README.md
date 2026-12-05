# PassShield v2.1.0

> Strong Password Generator for Kali Linux and modern Linux distributions.
> Generate cryptographically secure passwords, passphrases, API keys, and more from the terminal.

**Developer:** [t1haaa](https://github.com/t1haaa)

---

## Features at a Glance

| Feature | Description |
|---------|-------------|
| **Cryptographically Secure** | Uses Python's `secrets` module (not `random`) |
| **Diceware Passphrases** | Memorable, high-entropy word-based passwords |
| **CLI Presets** | `api-key`, `wifi`, `grouped` one-shot generation |
| **Raw Mode** | `--raw` / `-q` for script integration (stdout only) |
| **Clipboard Support** | `--copy` with auto-clear timer (`--clear-after`) |
| **Terminal QR Codes** | `--qr` renders QR in terminal (zero disk footprint) |
| **Entropy Metrics** | Mathematical bits of entropy alongside zxcvbn score |
| **Breach Check** | `--check-pwned` via k-Anonymity (HaveIBeenPwned) |
| **File Encryption** | Fernet (AES-128-CBC + HMAC-SHA256) with per-file random salt + PBKDF2 |
| **Zero Network by Default** | No network calls unless `--check-pwned` or `--update` is used |
| **Strict Permissions** | All saved files use `0o600` (owner read/write only) |

---

## Installation

### Option 1: pipx (Recommended â€” isolated, no PEP 668 conflicts)

```bash
# Install from local source
pipx install .

# Or install directly from GitHub
pipx install git+https://github.com/t1haaa/PassShield.git

# Usage
passshield generate -l 20 -c 3
passshield --help
```

### Option 2: Installer Script (Kali Linux)

```bash
curl -L https://raw.githubusercontent.com/t1haaa/PassShield/main/install.sh -o install.sh
chmod +x install.sh
./install.sh

# Usage (passshield is available globally via ~/.local/bin/passshield)
passshield generate -l 20 -c 3
```

### Option 3: Direct from Source

```bash
git clone https://github.com/t1haaa/PassShield.git
cd PassShield
chmod +x install.sh run.sh
./install.sh
# or directly:
./run.sh generate -l 20 -c 3
```

---

## Usage Examples

### Basic Password Generation

```bash
# Interactive mode (rich interface)
passshield

# Generate one 16-character password
passshield generate -l 16

# Generate 3 passwords of 24 characters
passshield generate -l 24 -c 3

# Without special symbols
passshield generate -l 16 --no-symbols

# Exclude ambiguous characters (Il1O0S5Zs2zB8)
passshield generate -l 16 --ambiguous
```

### Raw / Silent Mode (for scripts & automation)

```bash
# Print only passwords to stdout (one per line)
passshield generate --raw --length 20 --count 5

# Short flag equivalent
passshield generate -q -l 16

# Use in a Bash script
PASS=$(passshield generate --raw --length 32)
echo -Generated: $PASS-
```

### CLI Presets (fast single-flag generation)

```bash
# API key (64-char URL-safe Base64 token)
passshield generate --preset api-key --raw

# WiFi password (24-char, router-safe symbols only)
passshield generate --preset wifi --raw

# Grouped password (readable chunks with separators)
passshield generate --preset grouped --raw

# Custom grouped length and chunk size
passshield generate --preset grouped --length 32 --raw
```

### Diceware Passphrases (memorable, high-entropy)

```bash
# Default: 5 words separated by hyphens
passshield generate --passphrase --raw

# Custom word count and separator
passshield generate --passphrase --words 6 --separator - - --raw

# Capitalize each word and append a random digit
passshield generate --passphrase --capitalize --include-number --raw
```

### Clipboard Support (secure copy with auto-clear)

```bash
# Copy to clipboard, auto-clear after 30 seconds
passshield generate --length 20 --copy

# Custom auto-clear delay (0 to disable)
passshield generate --length 20 --copy --clear-after 60
passshield generate --length 20 --copy --clear-after 0
```

> Requires `wl-copy` (Wayland), `xclip`, or `xsel` (X11) installed on your system.

### Terminal QR Codes (zero disk footprint)

```bash
# Render QR code directly in terminal
passshield generate --length 20 --qr

# Save QR as PNG (explicit opt-in, with security warning)
passshield generate --length 20 --qr-save mypass_qr.png
```

> âš ï¸ `--qr-save` writes an unencrypted visual copy to disk. Use with caution.

### Breach Database Check (k-Anonymity)

```bash
# Check if password appears in known data breaches
passshield generate --length 20 --check-pwned --raw

# Opt-in only â€” no network request unless this flag is used
```

> Uses the HaveIBeenPwned k-Anonymity API. Only the first 5 hex characters of the SHA-1 hash are sent. Never sends your actual password.

### File Output (encrypted by default)

```bash
# Save to file (encrypted, 0o600 permissions)
passshield generate -l 20 -c 3 -o passwords.txt --encrypt

# Plaintext (not recommended)
passshield generate -l 20 -o passwords.txt --no-encrypt
```

### Configuration

User config is stored at `~/.config/passshield/config.yaml` (XDG-compliant, never tracked in git):

```yaml
default_length: 16
save_to_file: false
encrypt_saved_file: true
show_strength: true
show_qrcode: false
```

View current config:
```bash
passshield config
```

---

## Security Model

### Cryptographic Randomness

All randomness is sourced exclusively from Python's `secrets` module:
- `secrets.choice()` for character selection
- `secrets.SystemRandom().shuffle()` for shuffling
- `secrets.token_urlsafe()` for API keys
- `os.urandom()` for encryption salts

The non-cryptographic `random` module is **never** used.

### File Encryption

Saved files use:
- **Fernet** (AES-128-CBC + HMAC-SHA256) symmetric encryption
- **PBKDF2-HMAC-SHA256** with 480,000 iterations for key derivation
- **Fresh 16-byte random salt** per encryption operation (prepended to ciphertext)
- **0o600 file permissions** (owner read/write only)

### k-Anonymity Breach Check

When `--check-pwned` is used:
1. SHA-1 hash of password is computed locally
2. Only the first 5 hex characters are sent to `api.pwnedpasswords.com`
3. Remaining suffix is matched locally against the API response
4. Your password is never transmitted in full

### Clipboard Security

- `--copy` copies to clipboard via `wl-copy`, `xclip`, or `xsel`
- `--clear-after` spawns a detached timer that clears the clipboard **only if** it still contains the copied password
- Default auto-clear: 30 seconds (use `--clear-after 0` to disable)

---

## Mathematical Entropy

Each password includes an entropy measurement in bits:

| Password Type | Entropy Formula |
|--------------|----------------|
| Character password | `E = L Ã— log2(N)` where L=length, N=charset size |
| Diceware passphrase | `E = W Ã— log2(D)` where W=word count, D=wordlist size |

Example output:
`
STRENGTH
- Level:      Very Strong
- Score:      4/4
- Entropy:    104.8 bits
- Crack Time: centuries
``
STRENGTH
â”Œâ”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”¬â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”
â”‚ Level      â”‚ Very Strong â”‚
â”‚ Score      â”‚ 4/4                                   â”‚
â”‚ Entropy    â”‚ 104.8 bits                            â”‚
â”‚ Crack Time â”‚ centuries                             â”‚
â””â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”´â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”˜
```

---

## Development & Testing

### Run Tests

```bash
# Install dev dependencies
pip install -e -.[dev]-

# Run all tests
python -m pytest tests/ -v

# Run with coverage
python -m pytest tests/ --cov=core --cov=utils --cov=main
```

### Security Scanning

```bash
# Bandit security linter
bandit -r core/ utils/ main.py
```

### CI/CD

GitHub Actions workflow (`.github/workflows/ci.yml`) runs on every push and PR:
- Tests on Python 3.10, 3.11, 3.12
- Bandit security scan
- Release checksums (SHA256SUMS) for tagged versions

---

## Release Checksums

For each tagged release (`v*.*.*`), SHA256 checksums are generated:

```bash
# Verify a release
sha256sum -c SHA256SUMS
```

---

## License

MIT License. See `LICENSE` file for details.

---

**PassShield v2.1.0** â€” Generate strong passwords with clear security feedback.  
Built for Kali Linux and modern Linux distributions.



