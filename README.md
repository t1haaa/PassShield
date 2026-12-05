# 🔐 PassShield v2.0

> PassShield - Strong Password Generator for Kali Linux
> Built with advanced Python libraries for a beautiful terminal interface and realistic strength evaluation.

---

## 📸 واجهة الأداة

عند تشغيل الأداة تظهر واجهة ملونة وجذابة باستخدام مكتبة **Rich** مع:
- شعار ASCII ملون
- جداول تقييم القوة
- لوحات جميلة لكلمات المرور
- دعم رمز QR
- تشفير الملفات المحفوظة

---

## ✨ المميزات

| الميزة | المكتبة المستخدمة |
|--------|------------------|
| واجهة ترمينية جميلة (Rich UI) | `rich` |
| تقييم قوة واقعي (zxcvbn) | `zxcvbn` |
| واجهة سطر أوامر احترافية (CLI) | `click` |
| تشفير الملفات المحفوظة | `cryptography` |
| حفظ آمن في نظام التشغيل | `keyring` |
| إنشاء رموز QR | `qrcode[pil]` |
| ملفات إعدادات YAML | `pyyaml` |
| متغيرات بيئة | `python-dotenv` |
| أمان تشفيري (secrets) | `secrets` (مكتبة قياسية) |

---

## 📂 بنية المشروع ( احترافية )

```
password-generator/
├── main.py                 # نقطة الدخول الرئيسية (Click + Rich)
├── README.md               # توثيق الأداة
├── LICENSE                 # رخصة MIT
├── requirements.txt        # جميع المتطلبات
├── .env.example            # مثال على متغيرات البيئة
├── config/
│   └── config.yaml         # إعدادات الأداة
├── core/                   # نواة الأداة
│   ├── __init__.py
│   ├── generator.py        # مولد كلمات المرور (secrets)
│   ├── strength.py         # تقييم القوة (zxcvbn)
│   ├── translations.py     # النصوص (الإنجليزية فقط)
│   ├── storage.py          # التشفير والتخزين (cryptography, keyring)
│   └── qrcode_gen.py       # رموز QR (qrcode)
├── utils/                  # أدوات مساعدة
│   ├── __init__.py
│   ├── colors.py           # ألوان Rich
│   ├── banner.py           # شعار Rich
│   └── file_handler.py     # حفظ الملفات
└── assets/                 # ملفات إضافية (صور QR، إلخ)
```

---

## 🚀 التثبيت والتشغيل على كالي لينكس

### 1. الانتقال إلى المجلد
```bash
cd ~/Desktop/password-generator
```

### 2. منح صلاحية التشغيل
```bash
chmod +x install.sh run.sh
```

### 3. تشغيل التثبيت (يخلق البيئة ويعملق المكتبات تلقائياً)
```bash
./install.sh
```

### 4. تشغيل الأداة
```bash
./run.sh
```

أو مباشرة عبر سطر الأوامر:
```bash
./run.sh generate --length 20 --count 3
```

---

## 📋 أمثلة على الاستخدام

```bash
# تشغيل تفاعلي
./run.sh

# إنشاء كلمة مرور بطول 20 حرف
./run.sh generate --length 20

# إنشاء 5 كلمات مرور بطول 24 حرف
./run.sh generate --length 24 --count 5

# بدون رموز خاصة
./run.sh generate --length 16 --no-symbols

# استبعاد الأحرف الغامضة
./run.sh generate --length 16 --ambiguous

# حفظ في ملف مع تشفير ورموز QR
./run.sh generate --length 20 --count 3 --output passwords.txt --encrypt --qr

# مساعدة
./run.sh --help
./run.sh generate --help
```

---

## 🔒 لماذا هذه الكلمات غير قابلة للكسر؟

1. **وحدة `secrets`**: تستخدم مولد الأعداد العشوائية التشفيري الآمن (`cryptographically secure`) وليس المولد العادي `random`.
2. **مكتبة `zxcvbn`**: تقييم واقعي لقوة كلمة المرور بناءً على أنماط الهجمات الحقيقية (قواميس، تكرار، أنماط لوحة المفاتيح).
3. **خلط آمن**: يتم خلط الأحرف باستخدام `secrets.SystemRandom().shuffle()`.
4. **تشفير الملفات**: يمكن تشفير ملفات الحفظ باستخدام `cryptography` (Fernet + PBKDF2).
5. **تخزين آمن**: دعم حفظ في سلسلة مفاتيح النظام عبر `keyring`.

---

## 📦 متطلبات النظام

- بايثون 3.8 أو أحدث
- نظام تشغيل يدعم ألوان ANSI (كالي لينكس، أوبنتو، دبيان، macOS، ويندوز)
- مكتبة Pillow لإنشاء صور QR (تتضمنها `qrcode[pil]`)

---

## ⚙️ الإعدادات (config.yaml)

يمكن تعديل الإعدادات في ملف `config/config.yaml`:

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

## 🔐 متغيرات البيئة (.env)

انسخ `.env.example` إلى `.env` وعدل القيم:

```bash
cp .env.example .env
```

---

## ⚠️ تحذير أمني

- لا تشارك كلمات المرور المولدة مع أي شخص.
- احفظ كلمات المرور في مدير كلمات مرور موثوق (Bitwarden، KeePass، 1Password).
- إذا استخدمت التشفير، لا تنسى كلمة المرور الرئيسية (Master Password).
- الأداة تولّد كلمات مرور عشوائية في كل تشغيل، لذا تأكد من حفظ الكلمة قبل إغلاق البرنامج.

---

## 📄 الرخصة

هذه الأداة متاحة تحت رخصة MIT. راجع ملف `LICENSE` للتفاصيل.

---

## 🤝 المساهمة

المشروع مفتوح المصدر ويمكن المساهمة فيه عبر طلبات السحب (Pull Requests).

---

**PassShield v2.0** - Generate passwords that are practically unbreakable.
