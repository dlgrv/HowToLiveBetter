#!/usr/bin/env python3
"""Generate llms.txt and llms-full.txt from the staged book (llmstxt.org convention).

Sections follow the primary-first language order from translate/langs.json:
each chapter is emitted as

    # <absolute URL>
    <original markdown>

so an LLM crawler can ingest the entire book with one request and still cite
stable per-chapter URLs. The Chinese source lives at /book/NN-*.md, translated
locales at /book/<lang>/NN-*.md (mirrors the publish tree layout).
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path
from urllib.parse import quote

HOST = "https://book.dlgrv.com"
ORIGINAL = (
    "[Chinese original by Liu Yuhang](https://github.com/eternity4719/HowToLiveBetter): "
    "[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)"
)


def _chapter_files(publish_dir: str, content_root: str) -> list[str]:
    """Sorted markdown chapter names directly inside a content root."""
    root = Path(publish_dir, content_root)
    return sorted(path.name for path in root.glob("[0-9][0-9]-*.md") if path.is_file())


def collect_sections(publish_dir: str, langs: list[dict]) -> list[dict]:
    """Return [{url, body}] in primary-first, chapter-stable order."""
    sections: list[dict] = []
    # front matter first: per-language README in the same language order
    for lang in langs:
        readme = os.path.join(publish_dir, lang["readme"])
        if os.path.isfile(readme):
            sections.append({"url": f"{HOST}/{lang['readme']}", "body": _read(readme)})
    # chapters per locale, primary-first (zh's contentRoot is the bare book/)
    for lang in langs:
        root_rel = lang["contentRoot"]  # e.g. "book/en", zh → "book"
        for name in _chapter_files(publish_dir, root_rel):
            path = os.path.join(publish_dir, root_rel, name)
            sections.append({"url": f"{HOST}/{root_rel}/{name}", "body": _read(path)})
    return sections


def _read(path: str | Path) -> str:
    with open(path, encoding="utf-8") as fh:
        return fh.read().rstrip()


def render_llms_full(sections: list[dict], generated_at: str) -> str:
    header = (
        f"# How to Live Better — full book (single file)\n\n"
        f"> Canonical site: {HOST}/ — file map: {HOST}/llms.txt\n"
        f"> Each section header below is the chapter's stable URL.\n"
        f"> {ORIGINAL}\n"
        f"> Generated: {generated_at}\n\n"
    )
    parts = [header]
    parts.extend(f"# {s['url']}\n\n{s['body']}\n\n---\n\n" for s in sections)
    return "".join(parts)


def _count(n: int, noun: str) -> str:
    return f"{n} {noun}{'' if n == 1 else 's'}"


def _title(body: str, fallback: str) -> str:
    heading = re.search(r"^# (.+)$", body, re.MULTILINE)
    return heading[1].strip() if heading else fallback


def _chapter_link(root: Path, code: str, chapter: dict) -> str:
    number = chapter["url"].rsplit("/", 1)[1][:2]
    title = _title(chapter["body"], f"Chapter {number}")
    html = f"{code}/chapters/{number}/"
    if (root / html / "index.html").is_file():
        title = f"[{title}]({HOST}/{html})"
    return f"{title} · [Markdown]({quote(chapter['url'], safe=':/')})"


def _render_index(root: Path, langs: list[dict], sections: list[dict]) -> str:
    primary = next((lang for lang in langs if lang.get("primary")), langs[0])
    lines = [
        "# HowToLiveBetter",
        "",
        f"> A guide to health, safety, money and personal freedom in {_count(len(langs), 'language')}.",
        "> Each recommendation lists costs, benefits and an evidence grade (A/B/C).",
        "",
        "Legal and benefits guidance generally applies to mainland China. Translations are unofficial;",
        "check the Chinese original for disputed figures or policy details.",
        "",
        "Cite canonical HTML chapters at `/{lang}/chapters/NN/`. Use Markdown for the source text.",
        "Each language's README includes a table of contents and glossary.",
        "",
        "## Languages and search",
        "",
    ]
    primary_links = []
    for lang in langs:
        code = lang["code"]
        label = lang.get("menuLabel", code)
        if (root / code / "index.html").is_file():
            label = f"[{label}]({HOST}/{code}/)"
        content = f"{HOST}/{lang['contentRoot']}"
        chapters = [s for s in sections if s["url"].rsplit("/", 1)[0] == content]
        items = sum(len(re.findall(r"^### \d+\. ", s["body"], re.MULTILINE)) for s in chapters)
        line = f"- {label}: {_count(len(chapters), 'chapter')}, {_count(items, 'recommendation')}"
        if (root / lang["readme"]).is_file():
            line += f" · [README]({HOST}/{quote(lang['readme'])})"
        if lang == primary:
            primary_links = [_chapter_link(root, code, chapter) for chapter in chapters]
        elif chapters:
            line += f" · {_chapter_link(root, code, chapters[0])}"
        lines.append(line)

    primary_label = primary.get("menuLabel", primary["code"])
    if primary_links:
        lines.extend(["", f"## Chapters ({primary_label})", ""])
        lines.extend(f"- {link}" for link in primary_links)

    research_root = root / "docs/research"
    if primary["code"] != "zh":
        research_root /= primary["code"]
    research = sorted(research_root.glob("*.md"))
    if research:
        lines.extend(["", f"## Long reads ({primary_label})", ""])
        for path in research:
            title = _title(_read(path), path.stem)
            lines.append(f"- [{title}]({HOST}/{quote(path.relative_to(root).as_posix())})")

    lines.extend(["", "## Resources", "", f"- [Full book in Markdown]({HOST}/llms-full.txt)"])
    for path, label in [("sitemap.xml", "Sitemap"), ("robots.txt", "Crawl policy")]:
        if (root / path).is_file():
            lines.append(f"- [{label}]({HOST}/{path})")
    lines.extend(
        [
            "- [Source repository](https://github.com/dlgrv/HowToLiveBetter)",
            f"- {ORIGINAL}",
            "- [EPUB and PDF](https://github.com/dlgrv/HowToLiveBetter/releases/tag/ebooks-latest)",
            "- [Verification records](https://github.com/dlgrv/HowToLiveBetter/tree/main/docs/research/%E6%A0%B8%E5%AE%9E%E8%AE%B0%E5%BD%95)",
        ]
    )
    return "\n".join(lines) + "\n"


def write_llms_full(publish_dir: str, langs: list[dict], generated_at: str) -> int:
    sections = collect_sections(publish_dir, langs)
    if not sections:
        sys.exit("llms-full: no sections collected — refusing to write an empty file")
    out_path = os.path.join(publish_dir, "llms-full.txt")
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(render_llms_full(sections, generated_at))
    root = Path(publish_dir)
    (root / "llms.txt").write_text(_render_index(root, langs, sections), encoding="utf-8")
    print(f"llms-full: {len(sections)} sections → {out_path}")
    return len(sections)
