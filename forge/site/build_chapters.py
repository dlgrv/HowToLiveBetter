from __future__ import annotations

import json
import re
from html import escape
from pathlib import Path
from urllib.parse import quote, unquote, urljoin, urlsplit

from markdown_it import MarkdownIt
from markdown_it.common.utils import escapeHtml

from forge.site.build_pages import (
    HOST,
    ORIGIN_REPO,
    alternates,
    chapter_sources,
    chapter_title,
    i18n_block,
    i18n_str,
    language_links,
    og_image_url,
)
from forge.site.reader_nav import LABELS, icon, navigation, row, toolbar

REPO = "https://github.com/dlgrv/HowToLiveBetter"


def book_link(href, source, chapters, code):
    link = urlsplit(href)
    if link.scheme or link.netloc or not link.path:
        return href
    path = unquote(urljoin("/" + source, link.path))
    if re.fullmatch(r"/README(?:\.\w+)?\.md", path):
        return f"/{code}/"
    if path in chapters:
        path = chapters[path]
    elif path in ("/LICENSE", "/LICENSE-CODE"):
        path = REPO + "/blob/main" + path
    elif path.startswith("/docs/") and not path.startswith("/docs/research/"):
        path = path.replace("/docs/", "/docs/research/", 1)
    return link._replace(path=quote(path, safe="/:")).geturl()


def citation_label(url, index):
    link = urlsplit(url)
    host = link.hostname.removeprefix("www.")
    identifier = unquote(link.path.strip("/"))
    if host == "doi.org":
        return f"DOI: {identifier}"
    if host == "pubmed.ncbi.nlm.nih.gov" and identifier.isdigit():
        return f"PubMed: {identifier}"
    suffix = " (PDF)" if identifier.lower().endswith(".pdf") else ""
    return f"[{index}] {host}{suffix}"


def render_inline_text(tokens, index, _options, env):
    text = escapeHtml(tokens[index].content)
    if env["lang"] == "ar":
        return re.sub(
            r"(?:\d+% CI )?\d+(?:\.\d+)?%?\s*[–−-]\s*\d+(?:\.\d+)?%?",
            r'<bdi dir="ltr">\g<0></bdi>',
            text,
        )
    return text


def render_text(parser, source, number, relative, chapters, code):
    text = re.sub(
        r"^(?:<!-- .*?-->|§(?:TAG|SRC)§|(?:Tautan Balik: )?\[← .+\]\([^)]*README[^)]*\)|# .+)[ \t]*$",
        "",
        source,
        flags=re.MULTILINE,
    )
    tokens = parser.parse(text)
    contents = []
    citations = {}
    description = ""
    for i, token in enumerate(tokens):
        if token.type == "heading_open" and token.tag == "h3":
            heading = tokens[i + 1]
            item = heading.content.split(".", 1)[0]
            anchor = f"advice-{int(number)}-{int(item)}"
            token.tag = tokens[i + 2].tag = "h2"
            token.attrSet("id", anchor)
            label = "".join(child.content for child in heading.children)
            contents.append(row(f"#{anchor}", item.zfill(2), label.partition(". ")[2]))
        if token.type != "inline":
            continue
        if not description and token.level == 1 and tokens[i - 1].type == "paragraph_open":
            description = " ".join(
                "".join(
                    " " if ch.type == "softbreak" else ch.content for ch in token.children
                ).split()
            )
        for j, child in enumerate(token.children):
            if child.type == "link_open":
                href = book_link(child.attrGet("href"), relative, chapters, code)
                child.attrSet("href", href)
                label = token.children[j + 1]
                if (
                    label.type == "text"
                    and label.content.startswith(("http://", "https://"))
                    and urlsplit(href).hostname
                ):
                    label.content = citation_label(
                        href, citations.setdefault(href, len(citations) + 1)
                    )
                    child.attrSet("dir", "ltr")
            elif child.type == "image":
                child.attrSet("src", book_link(child.attrGet("src"), relative, chapters, code))
    if len(description) > 180:
        short = description[:177]
        if " " in short[-30:]:
            short = short.rsplit(" ", 1)[0]
        description = short.rstrip(" ,.;:") + "…"
    article = parser.renderer.render(tokens, parser.options, {"lang": code})
    article = re.sub(
        r"(<li>(?:<p>)?)([^<>:：\n]{1,28}[:：])", r'\1<span class="field-label">\2</span>', article
    )
    return article, contents, description


def reader_styles(out):
    assets = out / "assets"
    skin = (assets / "v2.css").read_text(encoding="utf-8")
    base = skin[: skin.index(".nav{")]
    base = re.sub(r"/\*.*?\*/", "", base, flags=re.DOTALL)
    return base + (assets / "chapter.css").read_text(encoding="utf-8")


def chapter_html(lang, block, number, titles, routes, editions, fallback, rendered, styles):
    code = lang["code"]
    book = i18n_str(block, "title")
    title = titles[number]
    url = HOST + routes[code]
    hub = f"/{code}/"
    article, contents, intro = rendered
    description = title + " — " + intro if intro else title
    graph = [
        {
            "@type": "Chapter",
            "@id": url + "#chapter",
            "url": url,
            "name": title,
            "position": int(number),
            "description": description,
            "inLanguage": lang["inLanguage"],
            "isPartOf": {
                "@type": "Book",
                "@id": HOST + hub + "#book",
                "name": book,
                "url": HOST + hub,
            },
            "isAccessibleForFree": True,
        },
        {
            "@type": "BreadcrumbList",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": book, "item": HOST + hub},
                {"@type": "ListItem", "position": 2, "name": title, "item": url},
            ],
        },
    ]
    schema = json.dumps(
        {"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False
    ).replace("<", r"\u003c")
    direction = ' dir="rtl"' if code == "ar" else ""
    numbers = list(titles)
    pos = numbers.index(number)
    adjacent = []
    for rel, index in [("prev", pos - 1), ("next", pos + 1)]:
        if 0 <= index < len(numbers):
            n = numbers[index]
            adjacent.append(f'<a rel="{rel}" href="/{code}/chapters/{n}/">{escape(titles[n])}</a>')
    return f"""<!doctype html>
<html lang="{lang["htmlLang"]}"{direction}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(title)} · {escape(book)}</title>
<meta name="description" content="{escape(description)}">
<meta name="robots" content="index,follow,max-image-preview:large,max-snippet:-1">
<link rel="canonical" href="{url}">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
{alternates(routes, fallback)}
<meta property="og:type" content="article">
<meta property="og:locale" content="{lang["ogLocale"]}">
<meta property="og:site_name" content="{escape(book)}">
<meta property="og:title" content="{escape(title)}">
<meta property="og:description" content="{escape(description)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og_image_url(code)}">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{schema}</script>
<style>{styles}</style>
<script>try{{
const page=document.documentElement;
const paper=localStorage.getItem('readerPaper')||localStorage.getItem('theme');
if(['light','dark','paper'].includes(paper))page.dataset.paper=paper;
const size=Number(localStorage.getItem('readerSize'));
if(Number.isInteger(size)&&size>=8&&size<=15)page.style.setProperty('--scale',size/10);
}}catch{{}}</script>
<script defer src="/assets/reading.js"></script>
</head>
<body>
{toolbar(lang, block, book)}
<div class="reader-frame reader-layout">
{navigation(code, block, number, titles, contents, editions)}
<main class="reading" id="chapter" tabindex="-1">
<article>
<div class="chapter-number">{LABELS[code][1].format(int(number))}</div>
<h1>{escape(title.partition(". ")[2])}</h1>
<button class="jump" popovertarget="outline">{LABELS[code][2]} · {len(contents)} {icon("down")}</button>
{article}
</article>
<footer>
<nav aria-label="{escape(i18n_str(block, "sections"))}">{" ".join(adjacent)}</nav>
<p>{i18n_str(block, "forkNote")}</p>
<a href="{ORIGIN_REPO}" lang="zh">刘宇航 · 高性价比人生指南</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>
</footer>
</main>
</div>
<div class="folio" hidden><span>{LABELS[code][1].format(int(number))}</span><bdi dir="ltr"></bdi></div>
</body>
</html>
"""


def write_chapters(publish_dir, langs):
    out = Path(publish_dir)
    active = [lang for lang in langs if (out / lang["code"] / "index.html").is_file()]
    sources = {lang["code"]: chapter_sources(out, lang) for lang in active}
    routes = {
        "/" + path.relative_to(out).as_posix(): f"/{code}/chapters/{number}/"
        for code, paths in sources.items()
        for number, path in paths.items()
    }
    template = (out / "index.html").read_text(encoding="utf-8")
    parser = MarkdownIt("commonmark", {"html": False, "linkify": True}).enable(["linkify", "table"])
    parser.linkify.set({"fuzzy_link": False, "fuzzy_email": False})
    parser.renderer.rules["text"] = render_inline_text
    styles = reader_styles(out) if routes else ""
    for lang in active:
        code = lang["code"]
        block = i18n_block(template, code)
        texts = {n: path.read_text(encoding="utf-8") for n, path in sources[code].items()}
        titles = {n: chapter_title(text) for n, text in texts.items()}
        for number, text in texts.items():
            versions = {
                c: f"/{c}/chapters/{number}/" for c, paths in sources.items() if number in paths
            }
            default = next(
                (e["code"] for e in active if e.get("primary") and e["code"] in versions),
                next(iter(versions)),
            )
            editions = language_links(active, versions, code)
            relative = sources[code][number].relative_to(out).as_posix()
            rendered = render_text(parser, text, number, relative, routes, code)
            html = chapter_html(
                lang, block, number, titles, versions, editions, versions[default], rendered, styles
            )
            target = out / versions[code].strip("/") / "index.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(html, encoding="utf-8")
    print(f"chapters: {len(routes)} HTML pages")
