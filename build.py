#!/usr/bin/env python3
"""Builds the Dictoria website: static HTML for every language.

Python 3 standard library only. Run from anywhere:

    python3 build.py            # build every language in i18n/languages.json
    python3 build.py --check    # build, then fail (exit 1) on missing keys or bad markup

Inputs
  site.json               site-wide facts: base URL, support email, copyright holder, App Store URL
  i18n/languages.json     the languages to build, in switcher order ("en" first; it goes to the site root)
  i18n/<lang>.json        every user-visible string; keys starting with "_" are comments for translators
  templates/*.html        page templates (no text in them, only keys)

Outputs (committed; GitHub Pages serves them as they are)
  index.html, support/, privacy/        English at the site root
  <lang>/index.html, <lang>/support/... every other language
  404.html, sitemap.xml, robots.txt, site.webmanifest

Template syntax
  {{ t:key }}        a string as HTML (the small inline tag set below is allowed in values)
  {{ a:key }}        a string as plain text for an attribute or <title> (tags removed, escaped)
  {{ v:name }}       a value computed by this script (paths, blocks such as the language switcher)
  {{ faq:prefix }}   a question with its answer: prefix.q, then prefix.p*/li*/n* in file order
  {{ card:prefix:icon }}  a feature card: prefix.title, prefix.text and an icon from ICONS

Placeholders inside values: {email} {home} {support} {privacy} {year} {holder}
Allowed tags inside values: <b> <strong> <i> <em> <code> <br> <a href="..."> </a>
"""

import base64
import hashlib
import html
import json
import os
import re
import sys
from datetime import date

ROOT = os.path.dirname(os.path.abspath(__file__))
TEMPLATES = os.path.join(ROOT, "templates")
I18N = os.path.join(ROOT, "i18n")
MANIFEST = os.path.join(ROOT, ".generated.json")

PAGES = [
    {"id": "home", "path": "", "template": "home.html"},
    {"id": "support", "path": "support/", "template": "support.html"},
    {"id": "privacy", "path": "privacy/", "template": "privacy.html"},
]

# The screenshot gallery: file stem -> string prefix (alt text and caption).
IPHONE_SHOTS = ["01_search", "02_fulltext", "03_article", "04_free-dictionaries", "05_widget", "06_bookmarks", "07_dark"]
IPAD_SHOTS = ["01_search", "03_article", "04_free-dictionaries", "07_dark"]
SHOT_SIZE = {"iphone": (600, 1304), "ipad": (760, 1013)}

ALLOWED_TAG = re.compile(r"</?(?:b|strong|i|em|code)>|<br\s*/?>|<a href=\"[^\"<>]*\">|</a>")
ANY_TAG = re.compile(r"<[^>]*>")
TOKEN = re.compile(r"\{\{\s*([a-z]+):([^}\s]+)\s*\}\}")

# Line icons drawn for this site (24x24, stroke = currentColor).
ICONS = {
    "stack": '<rect x="4" y="9" width="16" height="11" rx="2"/><path d="M6.5 6h11M9 3h6"/><path d="M8 13.5h8M8 16.5h5"/>',
    "files": '<path d="M4 6.5A1.5 1.5 0 0 1 5.5 5H9l2 2h7.5A1.5 1.5 0 0 1 20 8.5v9a1.5 1.5 0 0 1-1.5 1.5h-13A1.5 1.5 0 0 1 4 17.5z"/><path d="M8 12h8M8 15h5"/>',
    "download": '<path d="M12 4v10m0 0-4-4m4 4 4-4"/><path d="M5 15v2.5A1.5 1.5 0 0 0 6.5 19h11a1.5 1.5 0 0 0 1.5-1.5V15"/>',
    "offline": '<path d="M3 3l18 18"/><path d="M8.5 16.5a5 5 0 0 1 7 0M5 13a10 10 0 0 1 4.2-2.6M19 13a10 10 0 0 0-3-2.1M2 9.5a14.5 14.5 0 0 1 4.4-2.8M22 9.5A14.5 14.5 0 0 0 10.5 6"/><circle cx="12" cy="19.5" r=".6"/>',
    "search": '<circle cx="10.5" cy="10.5" r="6"/><path d="m15 15 5 5"/><path d="M8 10.5h5"/>',
    "tap": '<path d="M9 11V5.5a1.5 1.5 0 0 1 3 0V11"/><path d="M12 10.5V9a1.5 1.5 0 0 1 3 0v2m0-.5a1.5 1.5 0 0 1 3 0V15a6 6 0 0 1-6 6h-.5a6 6 0 0 1-4.9-2.6L4.4 15a1.5 1.5 0 0 1 2.4-1.8L9 15.5"/>',
    "bookmark": '<path d="M7 4h10a1 1 0 0 1 1 1v15l-6-4-6 4V5a1 1 0 0 1 1-1z"/>',
    "widget": '<rect x="4" y="4" width="7" height="7" rx="2"/><rect x="13" y="4" width="7" height="7" rx="2"/><rect x="4" y="13" width="16" height="7" rx="2"/>',
    "moon": '<path d="M19 14.5A7.5 7.5 0 0 1 9.5 5a7.5 7.5 0 1 0 9.5 9.5z"/>',
    "devices": '<rect x="3" y="4" width="13" height="16" rx="2"/><rect x="15" y="9" width="6" height="11" rx="1.5"/><path d="M9 17h1"/>',
    "language": '<path d="M4 6h9M8.5 4v2M6 6c.5 3 2.5 5.5 5 7M11 6c-.7 3.5-3 6.5-6.5 8"/><path d="m12 20 4-9 4 9M13.4 17h5.2"/>',
    "lock": '<rect x="5" y="10.5" width="14" height="9.5" rx="2"/><path d="M8 10.5V8a4 4 0 0 1 8 0v2.5"/>',
    "mail": '<rect x="3.5" y="5.5" width="17" height="13" rx="2"/><path d="m4.5 7 7.5 6 7.5-6"/>',
    "audio": '<path d="M5 10v4h3l4 3.5v-11L8 10z"/><path d="M15.5 9a4 4 0 0 1 0 6M18 6.5a7.5 7.5 0 0 1 0 11"/>',
}


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def strings_of(raw):
    """Translator comments (keys starting with "_") are left out."""
    return {k: v for k, v in raw.items() if not k.startswith("_")}


class Problems:
    def __init__(self):
        self.items = []

    def add(self, message):
        self.items.append(message)


def check_markup(lang, key, value, problems):
    leftover = ALLOWED_TAG.sub("", value)
    for tag in ANY_TAG.findall(leftover):
        problems.add(f"{lang}: {key}: tag not allowed: {tag}")


def plain(value):
    return html.escape(html.unescape(ANY_TAG.sub("", value)), quote=True)


class Page:
    """One page in one language: resolves strings, paths and blocks."""

    def __init__(self, site, lang, page, strings, en_strings, languages, problems, missing):
        self.site = site
        self.lang = lang
        self.page = page
        self.strings = strings
        self.en = en_strings
        self.languages = languages
        self.problems = problems
        self.missing = missing
        self.is_404 = page["id"] == "404"
        code = lang["code"]
        self.lang_dir = "" if code == languages[0]["code"] else code + "/"
        if self.is_404:
            # GitHub Pages serves 404.html at any depth: absolute paths only.
            self.root = site["base_path"]
        else:
            depth = (self.lang_dir + page["path"]).count("/")
            self.root = "../" * depth
        # Link to this language's home page ("./" at the site root).
        self.home = (self.root + self.lang_dir) or "./"

    # Strings -----------------------------------------------------------------
    def raw(self, key):
        if key in self.strings:
            return self.strings[key]
        if key in self.en:
            self.missing.add((self.lang["code"], key))
            return self.en[key]
        self.problems.add(f"unknown key: {key} (page {self.page['id']})")
        return f"[{key}]"

    def placeholders(self, value):
        values = {
            "email": self.site["support_email"],
            "home": self.home,
            "support": self.home + "support/",
            "privacy": self.home + "privacy/",
            "year": str(self.site["copyright_year"]),
            "holder": self.site["copyright_holder"],
        }
        return re.sub(r"\{(email|home|support|privacy|year|holder)\}", lambda m: values[m.group(1)], value)

    def t(self, key):
        return self.placeholders(self.raw(key))

    def a(self, key):
        return plain(self.t(key))

    # Blocks ------------------------------------------------------------------
    def url_for(self, lang_code, page_path):
        """Absolute URL of a page in a language (canonical, hreflang, sitemap)."""
        prefix = "" if lang_code == self.languages[0]["code"] else lang_code + "/"
        return self.site["base_url"] + prefix + page_path

    def rel_for(self, lang_code, page_path):
        prefix = "" if lang_code == self.languages[0]["code"] else lang_code + "/"
        target = self.root + prefix + page_path
        return target or "./"

    def head_links(self):
        if self.is_404:
            return '<meta name="robots" content="noindex">'
        out = [f'<link rel="canonical" href="{self.url_for(self.lang["code"], self.page["path"])}">']
        for lang in self.languages:
            out.append(f'<link rel="alternate" hreflang="{lang["code"]}" href="{self.url_for(lang["code"], self.page["path"])}">')
        out.append(f'<link rel="alternate" hreflang="x-default" href="{self.url_for(self.languages[0]["code"], self.page["path"])}">')
        return "\n    ".join(out)

    def og_locale(self):
        return self.lang.get("og_locale", self.lang["code"])

    def lang_switcher(self):
        """Hidden (empty) while only one language exists."""
        if len(self.languages) < 2 or self.is_404:
            return ""
        path = self.page["path"]
        links = []
        for lang in self.languages:
            code = lang["code"]
            label = html.escape(lang.get("label", code.upper()))
            name = html.escape(lang["name"])
            current = ' aria-current="true"' if code == self.lang["code"] else ""
            links.append(
                f'<a href="{self.rel_for(code, path)}" hreflang="{code}" lang="{code}" data-lang="{code}"'
                f' title="{name}"{current}><span aria-hidden="true">{label}</span><span class="sr-only">{name}</span></a>'
            )
        joined = "".join(links)
        menu_links = "".join(
            f'<a href="{self.rel_for(l["code"], path)}" hreflang="{l["code"]}" lang="{l["code"]}" data-lang="{l["code"]}"'
            + (' aria-current="true"' if l["code"] == self.lang["code"] else "")
            + f'>{html.escape(l["name"])}</a>'
            for l in self.languages
        )
        current_label = html.escape(self.lang.get("label", self.lang["code"].upper()))
        return (
            f'<nav class="lang-switch glass" aria-label="{self.a("nav.language_label")}">{joined}</nav>'
            f'<details class="lang-menu"><summary class="glass icon-button" aria-label="{self.a("nav.language_label")}">'
            f'<span aria-hidden="true">{current_label}</span></summary>'
            f'<nav class="lang-menu-list glass" aria-label="{self.a("nav.language_label")}">{menu_links}</nav></details>'
        )

    def download(self):
        url = self.site.get("app_store_url", "").strip()
        if not url:
            return f'<p class="soon glass"><span class="soon-dot" aria-hidden="true"></span>{self.t("common.coming_soon")}</p>'
        # Apple's official badge, when it has been added for this language (never an imitation).
        code = self.lang["code"]
        for candidate in (code, self.languages[0]["code"]):
            badge = os.path.join(ROOT, "assets", "badges", candidate, "app-store.svg")
            if os.path.exists(badge):
                return (
                    f'<a class="store-badge" href="{html.escape(url)}">'
                    f'<img src="{self.root}assets/badges/{candidate}/app-store.svg" alt="{self.a("common.download_alt")}"'
                    f' width="160" height="53"></a>'
                )
        return f'<a class="button primary glass" href="{html.escape(url)}">{self.t("common.download")}</a>'

    def shot_dir(self, device, stem):
        """Screenshots of this language, else English."""
        for code in (self.lang["code"], self.languages[0]["code"]):
            if os.path.exists(os.path.join(ROOT, "assets", "screenshots", code, device, stem + ".webp")):
                return f"{self.root}assets/screenshots/{code}/{device}/"
        self.problems.add(f"missing screenshot {device}/{stem}")
        return f"{self.root}assets/screenshots/en/{device}/"

    def picture(self, device, stem, alt_key, eager=False, extra_class=""):
        w, h = SHOT_SIZE[device]
        base = self.shot_dir(device, stem) + stem
        loading = 'fetchpriority="high"' if eager else 'loading="lazy"'
        cls = f' class="{extra_class}"' if extra_class else ""
        return (
            f'<picture{cls}><source srcset="{base}.webp" type="image/webp">'
            f'<img src="{base}.jpg" width="{w}" height="{h}" alt="{self.a(alt_key)}" {loading} decoding="async"></picture>'
        )

    def gallery(self, device):
        stems = IPHONE_SHOTS if device == "iphone" else IPAD_SHOTS
        items = []
        for stem in stems:
            key = "home.shots." + stem.split("_", 1)[1].replace("-", "_")
            items.append(
                f'<li class="shot shot-{device}"><figure>{self.picture(device, stem, key + ".alt")}'
                f'<figcaption>{self.t(key + ".caption")}</figcaption></figure></li>'
            )
        return "".join(items)

    def faq(self, prefix):
        keys = [k for k in self.en if k.startswith(prefix + ".")]
        if prefix + ".q" not in keys:
            self.problems.add(f"faq {prefix}: no question")
        body = []
        open_list = None
        for key in keys:
            part = key[len(prefix) + 1:]
            kind = re.match(r"[a-z]+", part).group(0)
            if kind == "q":
                continue
            wanted = {"li": "ul", "n": "ol"}.get(kind)
            if open_list and open_list != wanted:
                body.append(f"</{open_list}>")
                open_list = None
            if wanted and not open_list:
                body.append(f"<{wanted}>")
                open_list = wanted
            if kind == "p":
                body.append(f"<p>{self.t(key)}</p>")
            elif wanted:
                body.append(f"<li>{self.t(key)}</li>")
            else:
                self.problems.add(f"faq {prefix}: unknown part {part}")
        if open_list:
            body.append(f"</{open_list}>")
        anchor = prefix.split(".")[-1].replace("_", "-")
        return (
            f'<details class="faq glass-card" id="{anchor}"><summary><span>{self.t(prefix + ".q")}</span>'
            f'<svg class="chev" viewBox="0 0 24 24" aria-hidden="true"><path d="m7 10 5 5 5-5"/></svg></summary>'
            f'<div class="answer">{"".join(body)}</div></details>'
        )

    def card(self, prefix, icon):
        if icon not in ICONS:
            self.problems.add(f"unknown icon {icon}")
        return (
            f'<article class="card glass-card reveal"><span class="card-icon" aria-hidden="true">{svg(icon)}</span>'
            f'<h3>{self.t(prefix + ".title")}</h3><p>{self.t(prefix + ".text")}</p></article>'
        )

    def variables(self):
        return {
            "lang": self.lang["code"],
            "dir": self.lang.get("dir", "ltr"),
            "root": self.root,
            "home": self.home,
            "support": self.home + "support/",
            "privacy": self.home + "privacy/",
            "head_links": self.head_links(),
            "og_locale": self.og_locale(),
            "og_url": self.url_for(self.lang["code"], self.page["path"]) if not self.is_404 else self.site["base_url"],
            "og_image": self.site["base_url"] + "assets/img/og-image.jpg",
            "lang_switcher": self.lang_switcher(),
            "download": self.download(),
            "gallery_iphone": self.gallery("iphone") if self.page["id"] == "home" else "",
            "gallery_ipad": self.gallery("ipad") if self.page["id"] == "home" else "",
            "hero_back": self.picture("iphone", "07_dark", "home.hero.shot_back_alt", eager=True, extra_class="hero-shot back"),
            "hero_front": self.picture("iphone", "01_search", "home.hero.shot_front_alt", eager=True, extra_class="hero-shot front"),
            "email": html.escape(self.site["support_email"]),
            "icon_mail": svg("mail"),
            "icon_lock": svg("lock"),
            "theme_script_hash": THEME_SCRIPT_HASH,
            "nav_home_current": ' aria-current="page"' if self.page["id"] == "home" else "",
            "nav_support_current": ' aria-current="page"' if self.page["id"] == "support" else "",
            "nav_privacy_current": ' aria-current="page"' if self.page["id"] == "privacy" else "",
            "page_id": self.page["id"],
            "year": str(self.site["copyright_year"]),
        }

    def render(self, template):
        variables = self.variables()

        def replace(match):
            kind, arg = match.group(1), match.group(2)
            if kind == "t":
                return self.t(arg)
            if kind == "a":
                return self.a(arg)
            if kind == "v":
                if arg not in variables:
                    self.problems.add(f"unknown variable {arg}")
                    return ""
                return variables[arg]
            if kind == "faq":
                return self.faq(arg)
            if kind == "card":
                prefix, icon = arg.split(":")
                return self.card(prefix, icon)
            self.problems.add(f"unknown token {kind}:{arg}")
            return ""

        # Twice: blocks from the first pass may contain tokens (the layout embeds the page).
        out = TOKEN.sub(replace, template)
        return TOKEN.sub(replace, out)


def svg(name):
    return f'<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">{ICONS[name]}</svg>'


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def theme_script():
    return read(os.path.join(TEMPLATES, "theme-inline.js")).strip()


THEME_SCRIPT_HASH = "sha256-" + base64.b64encode(hashlib.sha256(theme_script().encode("utf-8")).digest()).decode()


def write(path, text, written):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    written.append(path)


def sitemap(site, languages):
    lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">',
    ]

    def url(code, path):
        prefix = "" if code == languages[0]["code"] else code + "/"
        return site["base_url"] + prefix + path

    for page in PAGES:
        for lang in languages:
            lines.append("  <url>")
            lines.append(f"    <loc>{url(lang['code'], page['path'])}</loc>")
            lines.append(f"    <lastmod>{site['lastmod']}</lastmod>")
            if len(languages) > 1:
                for other in languages:
                    lines.append(f'    <xhtml:link rel="alternate" hreflang="{other["code"]}" href="{url(other["code"], page["path"])}"/>')
                lines.append(f'    <xhtml:link rel="alternate" hreflang="x-default" href="{url(languages[0]["code"], page["path"])}"/>')
            lines.append("  </url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def main():
    check = "--check" in sys.argv
    site = load_json(os.path.join(ROOT, "site.json"))
    site.setdefault("lastmod", date.today().isoformat())
    languages = load_json(os.path.join(I18N, "languages.json"))
    if not languages or languages[0]["code"] != "en":
        sys.exit("languages.json: English must be listed first (it is the site root and the fallback).")
    codes = [l["code"] for l in languages]
    if len(set(codes)) != len(codes):
        sys.exit("languages.json: a language is listed twice.")

    en_strings = strings_of(load_json(os.path.join(I18N, "en.json")))
    layout = read(os.path.join(TEMPLATES, "layout.html")).replace("{{ v:theme_script }}", theme_script())
    problems = Problems()
    missing = set()
    written = []

    for lang in languages:
        path = os.path.join(I18N, lang["code"] + ".json")
        if not os.path.exists(path):
            sys.exit(f"missing {path}")
        strings = strings_of(load_json(path))
        for key, value in strings.items():
            if not isinstance(value, str):
                problems.add(f"{lang['code']}: {key}: not a string")
                continue
            check_markup(lang["code"], key, value, problems)
            if key not in en_strings:
                problems.add(f"{lang['code']}: {key}: not in en.json (unused)")
        pages = PAGES + ([{"id": "404", "path": "", "template": "404.html"}] if lang is languages[0] else [])
        for page in pages:
            body = read(os.path.join(TEMPLATES, page["template"]))
            source = layout.replace("{{ v:content }}", body)
            renderer = Page(site, lang, page, strings, en_strings, languages, problems, missing)
            out = renderer.render(source)
            if page["id"] == "404":
                target = "404.html"
            else:
                target = renderer.lang_dir + page["path"] + "index.html"
            write(target, out, written)

    write("sitemap.xml", sitemap(site, languages), written)
    write("robots.txt", f"User-agent: *\nAllow: /\n\nSitemap: {site['base_url']}sitemap.xml\n", written)
    manifest = {
        "name": "Dictoria",
        "short_name": "Dictoria",
        "start_url": "./",
        "display": "browser",
        "background_color": "#F4EFE7",
        "theme_color": "#F4EFE7",
        "icons": [
            {"src": "assets/img/icon-192.png", "sizes": "192x192", "type": "image/png"},
            {"src": "assets/img/icon-512.png", "sizes": "512x512", "type": "image/png"},
        ],
    }
    write("site.webmanifest", json.dumps(manifest, indent=2) + "\n", written)

    # Remove pages of languages that were dropped since the last build.
    previous = load_json(MANIFEST) if os.path.exists(MANIFEST) else []
    for old in previous:
        if old not in written and os.path.exists(os.path.join(ROOT, old)):
            os.remove(os.path.join(ROOT, old))
            folder = os.path.dirname(os.path.join(ROOT, old))
            while folder != ROOT and os.path.isdir(folder) and not os.listdir(folder):
                os.rmdir(folder)
                folder = os.path.dirname(folder)
            print(f"removed {old}")
    with open(MANIFEST, "w", encoding="utf-8") as f:
        json.dump(sorted(written), f, indent=1)
        f.write("\n")

    print(f"built {len(written)} files for: {', '.join(codes)}")
    if missing:
        print(f"\n{len(missing)} missing translation(s), English used instead:")
        for code, key in sorted(missing):
            print(f"  {code}: {key}")
    if problems.items:
        print(f"\n{len(problems.items)} problem(s):")
        for item in sorted(set(problems.items)):
            print(f"  {item}")
    if check and (problems.items or missing):
        sys.exit(1)


if __name__ == "__main__":
    main()
