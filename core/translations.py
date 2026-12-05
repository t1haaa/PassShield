"""
نصوص الأداة باللغة الإنجليزية فقط
Tool texts in English only
"""

TRANSLATIONS = {
    "en": {
        "name": "English",
        "code": "en",
        "welcome": "Welcome to Strong Password Generator",
        "enter_length": "Enter password length (default: 16, min: 8, max: 128): ",
        "use_upper": "Include uppercase letters (A-Z)? (y/n): ",
        "use_lower": "Include lowercase letters (a-z)? (y/n): ",
        "use_digits": "Include digits (0-9)? (y/n): ",
        "use_symbols": "Include special symbols? (y/n): ",
        "exclude_ambiguous": "Exclude ambiguous characters (O, 0, l, 1)? (y/n): ",
        "how_many": "How many passwords to generate? (default: 1): ",
        "save_file": "Save passwords to file? (y/n): ",
        "filename": "Enter filename (default: passwords.txt): ",
        "encrypt_file": "Encrypt the saved file with a master password? (y/n): ",
        "master_password": "Enter master password for encryption: ",
        "generate_qr": "Generate QR code for password? (y/n): ",
        "generating": "Generating secure password(s)...",
        "password_label": "PASSWORD",
        "strength_label": "STRENGTH",
        "score_label": "Score",
        "feedback_label": "Details",
        "saved_to": "Passwords saved to file:",
        "encrypted_saved": "File encrypted and saved successfully!",
        "qr_generated": "QR code generated and saved as:",
        "tip": "Tip: Store passwords in a trusted password manager and never share them.",
        "exit": "Exiting... Goodbye!",
        "invalid_choice": "Invalid choice, please try again.",
        "press_enter": "Press Enter to continue...",
        "generated_count": "Generated {count} password(s)",
        "menu_title": "MAIN MENU",
        "opt_generate": "1) Generate Password",
        "opt_settings": "2) Settings",
        "opt_view_config": "3) View Configuration",
        "opt_exit": "4) Exit",
        "choose_option": "Choose an option: ",
        "config_title": "CONFIGURATION",
        "config_length": "Default Length:",
        "config_language": "Language:",
        "config_save": "Save to file:",
        "config_encrypt": "Encrypt file:",
        "press_enter_back": "Press Enter to go back...",
    },
}


def get_text(key, language="en"):
    """إرجاع النص حسب المفتاح واللغة"""
    return TRANSLATIONS.get(language, TRANSLATIONS["en"]).get(key, key)


def get_language_name(language="en"):
    """إرجاع اسم اللغة"""
    return TRANSLATIONS.get(language, TRANSLATIONS["en"]).get("name", "English")
