#!/usr/bin/env python3
"""Generate language pages under site/ from site/index.html + translate/langs.json.

Layout (git):
  site/index.html              language selector / shared head
  forge/site/reader.html       reader template and UI strings
  site/{lang}/index.html       generated locale pages
  site/assets/v2.css           copy of forge/v2.css (synced each run)
  site/assets/og/{lang}.png    OG images (make og)

Published Pages artifact flattens site/ to the host root and adds book/ + README*
beside it (see forge/site/pages_artifact.py). Locale pages use __HTLB_BASE__='../'
so fetch paths resolve to that flat root.

I18N prose lives in forge/site/reader.html; every langs.json code needs I18N.{code}:{…}.

Run from repo root:  python3 forge/site/build_pages.py
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sys
from pathlib import Path
from urllib.parse import quote

from translate.lib.config import default_root
from translate.lib.config import load_langs as load_langs_registry

ROOT = default_root()
SITE = os.path.join(ROOT, "site")
INDEX_PATH = os.path.join(SITE, "index.html")
V2_CSS_SRC = os.path.join(ROOT, "forge", "v2.css")
V2_CSS_DST = os.path.join(SITE, "assets", "v2.css")

HOST = "https://book.dlgrv.com"
ORIGIN_PAGES = "https://eternity4719.github.io/HowToLiveBetter/"
ORIGIN_REPO = "https://github.com/eternity4719/HowToLiveBetter"


def og_image_url(lang: str) -> str:
    return f"{HOST}/assets/og/{lang}.png"


CANON_RE = re.compile(r'<link rel="canonical" href="[^"]*">')
OGURL_RE = re.compile(r'<meta property="og:url" content="[^"]*">')
OGIMG_RE = re.compile(r'<meta property="og:image" content="[^"]*">')
TWIMG_RE = re.compile(r'<meta name="twitter:image" content="[^"]*">')
HTML_LANG_RE = re.compile(r'(<html\s[^>]*lang=")[^"]*(")')
TITLE_RE = re.compile(r"<title>[^<]*</title>")
STYLESHEET_V2_RE = re.compile(
    r'<link\s+rel="stylesheet"\s+href="(?:\.\./)?assets/v2\.css"\s*>\s*',
    re.IGNORECASE,
)
META_NAME_RE = {
    "description": re.compile(r'<meta name="description" content="[^"]*">'),
    "keywords": re.compile(r'<meta name="keywords" content="[^"]*">'),
    "author": re.compile(r'<meta name="author" content="[^"]*">'),
}
OG_PROP_RE = {
    "og:site_name": re.compile(r'<meta property="og:site_name" content="[^"]*">'),
    "og:locale": re.compile(r'<meta property="og:locale" content="[^"]*">'),
    "og:title": re.compile(r'<meta property="og:title" content="[^"]*">'),
    "og:description": re.compile(r'<meta property="og:description" content="[^"]*">'),
}
TW_RE = {
    "twitter:title": re.compile(r'<meta name="twitter:title" content="[^"]*">'),
    "twitter:description": re.compile(r'<meta name="twitter:description" content="[^"]*">'),
}
LD_RE = re.compile(r'<script type="application/ld\+json">\s*.*?\s*</script>', re.DOTALL)
LANGS_BLOCK_RE = re.compile(
    r"<script>\s*/\* HTLB_LANGS_BEGIN \*/.*?/\* HTLB_LANGS_END \*/\s*</script>",
    re.DOTALL,
)


def write(path: str, text: str) -> None:
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    print("built", os.path.relpath(path, ROOT))


def esc_attr(s: str) -> str:
    return s.replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")


def sync_v2_css() -> str:
    """Copy forge/v2.css → site/assets/v2.css; return CSS text for locale inlining."""
    if not os.path.isfile(V2_CSS_SRC):
        sys.exit(f"missing {V2_CSS_SRC}")
    os.makedirs(os.path.dirname(V2_CSS_DST), exist_ok=True)
    shutil.copy2(V2_CSS_SRC, V2_CSS_DST)
    print("synced", os.path.relpath(V2_CSS_DST, ROOT))
    with open(V2_CSS_SRC, encoding="utf-8") as f:
        return f.read()


def load_langs():
    langs = load_langs_registry(ROOT)
    if not isinstance(langs, list) or not langs:
        sys.exit("translate/langs.json: languages[] required")
    primary = None
    for lang_entry in langs:
        for key in (
            "code",
            "contentRoot",
            "readme",
            "htmlLang",
            "ogLocale",
            "inLanguage",
            "shortLabel",
            "menuLabel",
        ):
            if key not in lang_entry or not lang_entry[key]:
                sys.exit(f"translate/langs.json: language missing {key!r}")
        if lang_entry.get("primary"):
            if primary:
                sys.exit("translate/langs.json: only one primary language allowed")
            primary = lang_entry["code"]
    if not primary:
        sys.exit("translate/langs.json: set primary:true on exactly one language")
    return langs, primary


def langs_payload(langs, primary):
    return {
        "codes": [entry["code"] for entry in langs],
        "primary": primary,
        "shortLabels": {entry["code"]: entry["shortLabel"] for entry in langs},
        "menuLabels": {entry["code"]: entry["menuLabel"] for entry in langs},
        "readmes": {entry["code"]: entry["readme"] for entry in langs},
        "ogLocales": {entry["code"]: entry["ogLocale"] for entry in langs},
        "inLanguages": {entry["code"]: entry["inLanguage"] for entry in langs},
    }


def langs_script(payload) -> str:
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":"))
    return (
        "<script>\n"
        "/* HTLB_LANGS_BEGIN */\n"
        f"window.__HTLB_LANGS__={body};\n"
        "/* HTLB_LANGS_END */\n"
        "</script>"
    )


def i18n_block(src_html: str, lang: str) -> str:
    """Slice the I18N.{lang}:{ ... } object body from reader.html (brace-aware)."""
    start = re.search(rf"\n {lang}:\{{", src_html)
    if not start:
        sys.exit(
            f"I18N block not found for lang={lang} (add I18N.{lang}:{{…}} in forge/site/reader.html)"
        )
    i = start.end()
    depth = 1
    while i < len(src_html) and depth:
        c = src_html[i]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        elif c == "'":
            i += 1
            while i < len(src_html):
                if src_html[i] == "\\":
                    i += 2
                    continue
                if src_html[i] == "'":
                    break
                i += 1
        i += 1
    return src_html[start.end() : i - 1]


def i18n_str(block: str, key: str) -> str:
    m = re.search(rf"\b{key}:'((?:\\'|[^'])*)'", block)
    if not m:
        sys.exit(f"I18N key {key!r} missing")
    return m.group(1).replace("\\'", "'")


def i18n_about(block: str):
    m = re.search(r"\babout:\[([^\]]*)\]", block)
    if not m:
        sys.exit("I18N about[] missing")
    return re.findall(r"'([^']*)'", m.group(1))


def chapter_sources(root, lang):
    sources = {}
    for path in sorted((Path(root) / lang["contentRoot"]).glob("[0-9][0-9]-*.md")):
        number = path.name[:2]
        if number in sources:
            raise ValueError(f"Duplicate chapter {number}: {path}")
        sources[number] = path
    return sources


def chapter_title(source):
    match = re.search(r"^# (.+)$", source, re.MULTILINE)
    if not match:
        raise ValueError("Missing chapter heading")
    return match[1].strip()


def alternates(routes, default):
    return "\n".join(
        f'<link rel="alternate" hreflang="{code}" href="{HOST}{route}">'
        for code, route in {**routes, "x-default": default}.items()
    )


def language_links(langs, routes, current):
    links = []
    for lang in langs:
        code = lang["code"]
        if code in routes:
            active = ' aria-current="page"' if code == current else ""
            links.append(
                f'<a lang="{lang["htmlLang"]}" hreflang="{code}" href="{routes[code]}"{active}>{esc_attr(lang["menuLabel"])}</a>'
            )
    return '<div class="editions" dir="ltr">' + " ".join(links) + "</div>"


def hub_content(page, langs, lang):
    code = lang["code"]
    block = i18n_block(page, code)
    routes = {entry["code"]: f"/{entry['code']}/" for entry in langs}
    languages = language_links(langs, routes, code)
    label = esc_attr(i18n_str(block, "ddTitle"))
    summary = (
        f'<summary title="{label}" aria-label="{label}">'
        f'<span id="lang-label">{esc_attr(lang["shortLabel"])}</span>'
    )
    links = []
    for number, path in chapter_sources(ROOT, lang).items():
        n = int(number)
        title = chapter_title(path.read_text(encoding="utf-8")).removeprefix(f"{n}. ")
        links.append(
            f'      <a class="sec-link" data-v="{n}" id="sec-{n}" '
            f'href="/{quote(path.relative_to(ROOT).as_posix())}">'
            f'<span class="sec-no">{n}.</span> <span>{esc_attr(title)}</span></a>'
        )
    chapters = "\n".join(links)
    sections = esc_attr(i18n_str(block, "sections"))
    rail = f'<nav class="sec-links" id="f-sec" data-dim="sec" aria-label="{sections}">\n{chapters}\n    </nav>'
    intro = "\n      ".join(
        f"<{tag}>{esc_attr(i18n_str(block, key))}</{tag}>"
        for tag, key in [("h1", "title"), ("p", "docHead"), ("p", "docHead2")]
    )
    for pattern, content in (
        (r'<summary [^>]+><span id="lang-label">.*?</span>', summary),
        (
            r'<div class="lang-menu">.*?</div>\s*(?=</details>)',
            f'<div class="lang-menu">{languages}</div>\n      ',
        ),
        (r'<nav class="sec-links" .*?</nav>', rail),
        (
            r'<a id="privacy-link" .*?</a>',
            f'<a id="privacy-link" href="/privacy/">{esc_attr(i18n_str(block, "privacyLink"))}</a>',
        ),
        (r"<h1>.*?</h1>\s*<p>.*?</p>\s*<p>.*?</p>", intro),
    ):
        page, count = re.subn(pattern, lambda _, html=content: html, page, flags=re.DOTALL)
        if count != 1:
            sys.exit(f"reader.html: expected one match for {pattern}")
    return page


def by_code(langs):
    return {entry["code"]: entry for entry in langs}


def apply_lang_head(html: str, src_for_i18n: str, lang_meta: dict, path_suffix: str) -> str:
    lang = lang_meta["code"]
    block = i18n_block(src_for_i18n, lang)
    title = i18n_str(block, "title")
    meta_desc = i18n_str(block, "metaDesc")
    if not path_suffix:
        title = f"HowToLiveBetter · {i18n_str(block, 'ddTitle')}"
        meta_desc = "Choose a language to read the full guide to health, safety, money and personal freedom. Browse the chapters or search by cost, benefit and evidence."
    keywords = i18n_str(block, "keywords")
    author = i18n_str(block, "author") if path_suffix else "HowToLiveBetter"
    html_lang = lang_meta["htmlLang"] or i18n_str(block, "htmlLang")
    about = i18n_about(block)
    page_url = f"{HOST}/{path_suffix}"
    locale = lang_meta["ogLocale"]
    in_lang = lang_meta["inLanguage"]
    og = og_image_url(lang)

    html = HTML_LANG_RE.sub(rf"\1{html_lang}\2", html, count=1)
    if lang == "ar" and " dir=" not in html.split(">", 1)[0]:
        html = re.sub(r"<html([^>]*?)>", r'<html\1 dir="rtl">', html, count=1)
    html = TITLE_RE.sub(f"<title>{esc_attr(title)}</title>", html, count=1)
    html = META_NAME_RE["description"].sub(
        f'<meta name="description" content="{esc_attr(meta_desc)}">', html, count=1
    )
    html = META_NAME_RE["keywords"].sub(
        f'<meta name="keywords" content="{esc_attr(keywords)}">', html, count=1
    )
    html = META_NAME_RE["author"].sub(
        f'<meta name="author" content="{esc_attr(author)}">', html, count=1
    )
    html = CANON_RE.sub(f'<link rel="canonical" href="{page_url}">', html, count=1)
    html = OGURL_RE.sub(f'<meta property="og:url" content="{page_url}">', html, count=1)
    html = OGIMG_RE.sub(f'<meta property="og:image" content="{og}">', html, count=1)
    html = TWIMG_RE.sub(f'<meta name="twitter:image" content="{og}">', html, count=1)
    site_name = title if path_suffix else "HowToLiveBetter"
    html = OG_PROP_RE["og:site_name"].sub(
        f'<meta property="og:site_name" content="{esc_attr(site_name)}">', html, count=1
    )
    html = OG_PROP_RE["og:locale"].sub(
        f'<meta property="og:locale" content="{locale}">', html, count=1
    )
    html = OG_PROP_RE["og:title"].sub(
        f'<meta property="og:title" content="{esc_attr(title)}">', html, count=1
    )
    html = OG_PROP_RE["og:description"].sub(
        f'<meta property="og:description" content="{esc_attr(meta_desc)}">',
        html,
        count=1,
    )
    html = TW_RE["twitter:title"].sub(
        f'<meta name="twitter:title" content="{esc_attr(title)}">', html, count=1
    )
    html = TW_RE["twitter:description"].sub(
        f'<meta name="twitter:description" content="{esc_attr(meta_desc)}">',
        html,
        count=1,
    )

    ld = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebSite",
                "@id": page_url + "#website",
                "url": page_url,
                "name": title,
                "description": meta_desc,
                "inLanguage": in_lang,
                "potentialAction": {
                    "@type": "SearchAction",
                    "target": {
                        "@type": "EntryPoint",
                        "urlTemplate": page_url + "?q={search_term_string}",
                    },
                    "query-input": "required name=search_term_string",
                },
                "isBasedOn": ORIGIN_PAGES,
            },
            {
                "@type": "Book",
                "@id": page_url + "#book",
                "name": title,
                "url": page_url,
                "inLanguage": in_lang,
                "bookFormat": "https://schema.org/EBook",
                "abstract": meta_desc,
                "about": about,
                "isAccessibleForFree": True,
                "isBasedOn": ORIGIN_PAGES,
            },
        ],
    }
    if not path_suffix:
        ld = {
            "@context": "https://schema.org",
            "@type": "WebSite",
            "name": "HowToLiveBetter",
            "url": page_url,
            "description": meta_desc,
        }
    ld_html = f'<script type="application/ld+json">\n{json.dumps(ld, ensure_ascii=False, indent=1)}\n</script>'
    html, n = LD_RE.subn(ld_html, html, count=1)
    if n != 1:
        sys.exit(f"JSON-LD block not replaced for lang={lang}")
    return html


def inject_root(src: str, langs, primary: str) -> str:
    payload = langs_payload(langs, primary)
    script = langs_script(payload)
    if not LANGS_BLOCK_RE.search(src):
        sys.exit("site/index.html: missing /* HTLB_LANGS_BEGIN */ marker script")
    src = LANGS_BLOCK_RE.sub(script, src, count=1)

    # Router page OG → primary locale image
    og = og_image_url(primary)
    src = OGIMG_RE.sub(f'<meta property="og:image" content="{og}">', src, count=1)
    return TWIMG_RE.sub(f'<meta name="twitter:image" content="{og}">', src, count=1)


def build_locale_page(src: str, v2css: str, lang_meta: dict) -> str:
    lang = lang_meta["code"]
    page = src.replace(
        "<!-- locale -->",
        f"<script>window.__HTLB_LANG__='{lang}';window.__HTLB_BASE__='../';</script>",
    )
    # Locale pages inline the same stylesheet that the router links to.
    page, count = STYLESHEET_V2_RE.subn(lambda _: "<style>\n" + v2css + "\n</style>\n", page)
    if count != 1:
        sys.exit("reader.html: expected one assets/v2.css link")
    return apply_lang_head(page, src, lang_meta, lang + "/")


def sync_account_init() -> None:
    script = Path(__file__).with_name("account-init.js").read_text(encoding="utf-8")
    for route in ("login", "useful", "privacy"):
        path = Path(SITE) / route / "index.html"
        html = path.read_text(encoding="utf-8")
        updated, count = re.subn(
            r"(<script data-account-init>).*?(</script>)",
            lambda m: m[1] + "\n" + script + m[2],
            html,
            flags=re.DOTALL,
        )
        if count != 1:
            sys.exit(f"{path}: expected one account initializer")
        if updated != html:
            write(str(path), updated)


def main() -> int:
    if not os.path.isfile(INDEX_PATH):
        sys.exit(f"missing {INDEX_PATH}")

    langs, primary = load_langs()
    meta = by_code(langs)
    codes = [entry["code"] for entry in langs]
    v2css = sync_v2_css()
    sync_account_init()

    src = open(INDEX_PATH, encoding="utf-8").read()
    reader = Path(__file__).with_name("reader.html").read_text(encoding="utf-8")
    if reader.count("<!-- locale -->") != 1:
        sys.exit("reader.html: expected one locale marker")
    for code in codes:
        i18n_block(reader, code)

    src = inject_root(src, langs, primary)
    routes = {code: f"/{code}/" for code in codes}
    src = re.sub(
        r'^<link rel="alternate" hreflang="[^"\n]+" href="[^"\n]+">\n', "", src, flags=re.MULTILINE
    )
    src = CANON_RE.sub(lambda m: m[0] + "\n" + alternates(routes, "/"), src, count=1)
    src = apply_lang_head(src, reader, meta[primary], "")
    src, count = re.subn(
        r'<div class="editions" dir="ltr">.*?</div>',
        lambda _: language_links(langs, routes, None),
        src,
        flags=re.DOTALL,
    )
    if count != 1 or src.count("<!-- selector -->") != 1:
        sys.exit("site/index.html: expected one selector and edition list")
    write(INDEX_PATH, src)

    template = src.split("<!-- selector -->")[0] + reader
    for lang in codes:
        page = build_locale_page(template, v2css, meta[lang])
        page = hub_content(page, langs, meta[lang])
        write(os.path.join(SITE, lang, "index.html"), page)

    return 0


if __name__ == "__main__":
    sys.exit(main())
