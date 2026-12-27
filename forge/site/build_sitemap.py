#!/usr/bin/env python3
"""Generate sitemap.xml for canonical HTML pages in the staged publish tree."""

from __future__ import annotations

import os
import re
import subprocess
import sys
from pathlib import Path
from xml.sax.saxutils import escape

from translate.lib.config import load_langs

HOST = "https://book.dlgrv.com"
MAX_URLS = 50_000


def _git_lastmods(root: str) -> dict[str, str]:
    def git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], cwd=root, capture_output=True, text=True, timeout=30, check=True
        ).stdout

    try:
        if git("rev-parse", "--is-shallow-repository").strip() != "false":
            return {}
        log = git("log", "--format=@%cI", "--name-only", "--no-renames", "-z", "--", "book")
    except (OSError, subprocess.SubprocessError):
        return {}

    dates = {}
    for field in log.split("\0"):
        if field.startswith("@"):
            date = field[1:]
        elif field:
            dates.setdefault(field.removeprefix("\n"), date)
    return dates


def collect_urls(publish_dir: str, root: str, langs: list[str]) -> list[dict]:
    publish = Path(publish_dir)
    content_roots = {lang["code"]: lang["contentRoot"] for lang in load_langs(root)}
    dates = _git_lastmods(root)
    entries = {}

    def add(route: str, priority: str, lastmod: str | None = None) -> None:
        if (publish / route / "index.html").is_file():
            entries[route] = {"loc": f"{HOST}/{route}", "priority": priority, "lastmod": lastmod}

    add("", "1.0")
    for code in langs:
        add(f"{code}/", "0.9")
        for page in (publish / code / "research").glob("*/index.html"):
            slug = page.parent.name
            if re.fullmatch(r"[a-z0-9-]+", slug):
                add(f"{code}/research/{slug}/", "0.3")
        if code not in content_roots:
            continue
        for source in (Path(root) / content_roots[code]).glob("[0-9][0-9]-*.md"):
            if source.is_file():
                route = f"{code}/chapters/{source.name[:2]}/"
                add(route, "0.7", dates.get(source.relative_to(root).as_posix()))
    return [entries[route] for route in sorted(entries)[:MAX_URLS]]


def render_sitemap(entries: list[dict]) -> str:
    lines = ['<?xml version="1.0" encoding="UTF-8"?>']
    lines.append('<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">')
    for e in entries:
        lines.append("  <url>")
        lines.append(f"    <loc>{escape(e['loc'])}</loc>")
        if e["lastmod"]:
            lines.append(f"    <lastmod>{e['lastmod']}</lastmod>")
        lines.append(f"    <priority>{e['priority']}</priority>")
        lines.append("  </url>")
    lines.append("</urlset>")
    return "\n".join(lines) + "\n"


def write_sitemap(publish_dir: str, root: str, langs: list[str]) -> int:
    entries = collect_urls(publish_dir, root, langs)
    if not entries:
        sys.exit("sitemap: no URLs collected — refusing to write an empty sitemap")
    out_path = os.path.join(publish_dir, "sitemap.xml")
    with open(out_path, "w", encoding="utf-8") as fh:
        fh.write(render_sitemap(entries))
    print(f"sitemap: {len(entries)} urls → {out_path}")
    return len(entries)
