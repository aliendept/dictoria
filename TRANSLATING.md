# Translating the Dictoria website

All text of the site lives in **one file: `i18n/en.json`**. Translate a copy of it; nothing else needs to change.

## What to translate

- Every **value** in `i18n/en.json` (the text on the right of each `"key": "value"` line).
- Keys that start with `_` (for example `"_section_support"`) are notes for you. They are not shown on the site. You may delete them or leave them in English.
- Keys are in page order: header, landing page, Support, Privacy Policy, footer, 404 page.
- Every value stands on its own. No value is glued to another one, so you can follow the grammar of your language freely.

## What NOT to translate

- The **keys** (the left side). Never rename or remove a key.
- The product name **Dictoria**.
- Format names: **StarDict, DSL, LSD, LSA, Hunspell**, and file extensions such as `.ifo`, `.dsl.dz`.
- Apple names as Apple uses them in your language: iPhone, iPad, App Store, iCloud Drive, Control Center, Shortcuts, the Files app.
- The email address and URLs.
- **Placeholders** in curly braces, kept exactly as they are: `{email}`, `{home}`, `{support}`, `{privacy}`, `{year}`, `{holder}`.
- **Inline tags**, kept exactly as they are (only the text between them is translated): `<b>…</b>`, `<strong>…</strong>`, `<i>…</i>`, `<em>…</em>`, `<code>…</code>`, `<br>`, `<a href="…">…</a>`. No other tags are allowed; the build reports them.

Names of buttons and screens of the app are in `<b>…</b>` (for example `<b>Settings → Library</b>`). Use the app's own wording in your language, so the page matches what people see in the app.

The Privacy Policy is a legal text: keep its meaning exact. The trademark line in the footer (`footer.trademarks`) is also legal text.

## Adding a language (3 steps)

1. Put the translated file next to `en.json` as `i18n/<code>.json` (for example `i18n/ru.json`, `i18n/uk.json`; use the ISO 639-1 code).
2. Add the language to `i18n/languages.json`, after English:
   ```json
   [
     {"code": "en", "name": "English", "label": "EN", "dir": "ltr", "og_locale": "en_US"},
     {"code": "ru", "name": "Русский", "label": "RU", "dir": "ltr", "og_locale": "ru_RU"}
   ]
   ```
   `name` is the language's own name (shown in the compact menu on phones), `label` is the short label of the switcher, `dir` is `ltr` or `rtl`.
3. Run `python3 build.py` and commit everything it wrote (`<code>/…`, `sitemap.xml`, `.generated.json`).

The language then appears at `/<code>/` (for example `/ru/support/`). The language switcher appears by itself in the header as soon as there are two languages. A first-time visitor whose browser prefers an available language is sent to it once; a choice made with the switcher is remembered in that browser.

Missing keys fall back to English, and `python3 build.py` lists them. `python3 build.py --check` fails while any key is missing or a value contains a tag that is not allowed.

## Right-to-left languages

Set `"dir": "rtl"` for Arabic, Hebrew, Persian and others. The page then has `dir="rtl"` and the layout mirrors itself (the styles use logical properties).

## Screenshots per language

The gallery reads `assets/screenshots/<code>/iphone/` and `assets/screenshots/<code>/ipad/` and falls back to English (`assets/screenshots/en/…`) for any picture that is missing. Each picture needs a `.webp` and a `.jpg` with the same name as the English one: iPhone 600 × 1304 px, iPad 760 × 1013 px (the App Store screenshots downscaled). The alt texts and captions are in the JSON file (`home.shots.*`).
