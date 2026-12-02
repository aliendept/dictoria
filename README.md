# Dictoria website

The website of Dictoria, an offline dictionary app for iPhone and iPad: landing page, Support and Privacy Policy.

Live at https://wavecoreapp.github.io/dictoria/ (GitHub Pages from `main`, repository root).

## How it is built

Plain static HTML, CSS and a little vanilla JavaScript. No framework, no npm, no CI build. The pages are generated locally by `build.py` (Python 3 standard library only) and the output is committed:

```sh
python3 build.py          # writes index.html, support/, privacy/, 404.html, sitemap.xml, robots.txt, site.webmanifest
python3 build.py --check  # the same, but fails on missing translations or disallowed markup
```

- `site.json`: site facts (base URL, support email, copyright holder, `app_store_url`).
- `i18n/en.json`: every string of the site. `i18n/languages.json`: the languages to build. See `TRANSLATING.md`.
- `templates/`: page templates (no text in them, only string keys).
- `assets/`: styles, script, the self-hosted font, images and screenshots.

Do not edit the generated HTML by hand; edit the templates or strings and run `build.py`.

## When the app is live

Set `app_store_url` in `site.json` to the app's App Store address and run `build.py`: the "Coming soon to the App Store" line becomes a link to the App Store. If Apple's official "Download on the App Store" badge is added (as Apple provides it, never redrawn) at `assets/badges/<lang>/app-store.svg`, the link shows the badge instead.

## Privacy

No cookies, no analytics, no trackers, no external fonts, scripts or images. A Content Security Policy in every page allows resources from this site only. The theme and language choices are kept in the visitor's own browser (`localStorage`).

## Licences

- Site text, design and images: © 2026 Valerii Lubenets. All rights reserved.
- Cormorant Garamond: SIL Open Font License 1.1, see `assets/fonts/OFL.txt` (subset to Latin and Cyrillic, WOFF2).
- Apple, iPhone, iPad and App Store are trademarks of Apple Inc.
