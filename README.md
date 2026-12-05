# 🔐 PassShield v2.0

> Strong Password Generator for Kali Linux - Generate unbreakable passwords.
> Built with advanced Python libraries for a beautiful terminal interface and realistic strength evaluation.

---

## 📸 Interface

When running the tool, a colorful and attractive interface appears using the **Rich** library with:
- ASCII banner
- Strength evaluation tables
- Beautiful password panels
- QR code support
- Encrypted file saving

---

## ✨ Features

| Feature | Library Used |
|---------|-------------|
| Beautiful Terminal UI (Rich UI) | `rich` |
| Realistic Strength Evaluation (zxcvbn) | `zxcvbn` |
| Professional CLI Interface | `click` |
| File Encryption | `cryptography` |
| Secure System Storage | `keyring` |
| QR Code Generation | `qrcode[pil]` |
| YAML Configuration Files | `pyyaml` |
| Environment Variables | `python-dotenv` |
| Cryptographic Security (secrets) | `secrets` (standard library) |

---

## 📂 Project Structure

```
password-generator/
├── main.py                 # Main entry point (Click + Rich)
├── README.md               # Documentation
├── LICENSE                 # MIT License
├── requirements.txt        # All dependencies
├── .env.example            # Example environment variables
├── config/
│   └── config.yaml         # Tool configuration
├── core/                   # Core module
│   ├── __init__.py
│   ├── generator.py        # Password generator (secrets)
│   ├── strength.py         # Strength evaluation (zxcvbn)
│   ├── translations.py     # Texts (English only)
│   ├── storage.py          # Encryption & storage (cryptography, keyring)
│   └── qrcode_gen.py       # QR codes (qrcode)
├── utils/                  # Utilities
│   ├── __init__.py
│   ├── colors.py           # Rich colors
│   ├── banner.py           # Rich banner
│   └── file_handler.py     # File saving
└── assets/                 # Additional files (QR images, etc.)
```

---

## 🚀 Installation on Kali Linux

### 1. Navigate to the folder
```bash
cd ~/Desktop/PassShield
```

### 2. Grant execution permissions
```bash
chmod +x install.sh run.sh
```

### 3. Run installation (creates environment and installs libraries automatically)
```bash
./install.sh
```

### 4. Run the tool
```bash
./run.sh
```

Or directly via command line:
```bash
./run.sh generate --length 20 --count 3
```

---

## 📋 Usage Examples

```bash
# Run interactively
./run.sh

# Generate 20-character password
./run.sh generate --length 20

# Generate 5 passwords of 24 characters
./run.sh generate --length 24 --count 5

# Without special symbols
./run.sh generate --length 16 --no-symbols

# Exclude ambiguous characters
./run.sh generate --length 16 --ambiguous

# Save to file with encryption and QR codes
./run.sh generate --length 20 --count 3 --output passwords.txt --encrypt --qr

# Help
./run.sh --help
./run.sh generate --help
```

---

## 🔒 Why These Passwords Are Unbreakable

1. **`secrets` module**: Uses cryptographically secure random number generator, not the regular `random`.
2. **`zxcvbn` library**: Realistic password strength evaluation based on real attack patterns (dictionaries, repetition, keyboard patterns).
3. **Secure shuffling**: Characters are shuffled using `secrets.SystemRandom().shuffle()`.
4. **File encryption**: Saved files can be encrypted using `cryptography` (Fernet + PBKDF2).
5. **Secure storage**: Supports saving to system keyring via `keyring`.

---

## 📦 System Requirements

- Python 3.8 or higher
- Operating system supporting ANSI colors (Kali Linux, Ubuntu, Debian, macOS, Windows)
- Pillow library for QR image generation (included in `qrcode[pil]`)

---

## ⚙️ Configuration (config.yaml)

You can modify settings in `config/config.yaml`:

```yaml
default_length: 16
min_length: 8
max_length: 128
default_count: 1
use_uppercase: true
use_lowercase: true
use_digits: true
use_symbols: true
exclude_ambiguous: false
save_to_file: true
default_filename: passwords.txt
encrypt_saved_file: false
language: en
show_strength: true
show_qrcode: false
```

---

## 🔐 Environment Variables (.env)

Copy `.env.example` to `.env` and modify values:

```bash
cp .env.example .env
```

---

## ⚠️ Security Warning

- Never share generated passwords with anyone.
- Store passwords in a trusted password manager (Bitwarden, KeePass, 1Password).
- If you use encryption, don't forget the master password.
- The tool generates random passwords each run, so make sure to save the password before closing the program.

---

## 📄 License

This tool is available under the MIT License. See `LICENSE` file for details.

---

## 🤝 Contributing

The project is open source and contributions are welcome via Pull Requests.

---

**PassShield v2.0** - Generate passwords that are practically unbreakable.
