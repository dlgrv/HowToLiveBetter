import json
import re
from html import unescape
from pathlib import Path
from urllib.parse import unquote, urlsplit

from translate.lib.config import default_root, load_langs

from forge.site import pages_artifact

ROOT = Path(default_root())
HOST = "https://book.dlgrv.com"


def check_head(html, route, versions, fallback):
    head = html.split("</head>")[0]
    assert b'<meta charset="utf-8">' in head.encode()[:1024]
    assert re.findall(r'<link rel="canonical" href="([^"]+)"', head) == [HOST + route]
    assert f'property="og:url" content="{HOST}{route}"' in head
    links = re.findall(r'<link rel="alternate" hreflang="([^"]+)" href="([^"]+)"', head)
    expected = {lang: HOST + path for lang, path in versions.items()}
    expected["x-default"] = HOST + fallback
    assert sorted(links) == sorted(expected.items())
    assert html.count("<h1>") == 1
    assert "numberOfPages" not in html


def test_hubs_offer_real_localized_navigation_without_script():
    langs = load_langs()
    versions = {lang["code"]: f"/{lang['code']}/" for lang in langs}
    root = (ROOT / "site/index.html").read_text(encoding="utf-8")
    check_head(root, "/", versions, "/")
    for lang in langs:
        code = lang["code"]
        html = (ROOT / "site" / code / "index.html").read_text(encoding="utf-8")
        check_head(html, versions[code], versions, "/")
        assert re.search("<title>.*?</title>", html)[0] not in root
        assert re.search('<meta name="description" content=".*?">', html)[0] not in root
        title = re.search("<title>(.*?)</title>", html)[1]
        assert f"<h1>{title}</h1>" in html
        assert "31 раздел" not in html
        assert 'href="../book/ru/"' not in html
        assert 'href="/privacy/"' in html
        body = re.sub(r"<(script|noscript)\b.*?</\1>", "", html.split("<body>")[1], flags=re.DOTALL)
        sidebar = body.split('<aside class="sidebar"')[1].split("</aside>")[0]
        languages = body.split('id="lang"')[1].split("</details>")[0]
        assert 'id="chapter-index"' not in body
        for path in (ROOT / lang["contentRoot"]).glob("[0-9][0-9]-*.md"):
            href = f'href="/{code}/chapters/{path.name[:2]}/"'
            assert href in sidebar
            assert body.count(href) == 1
        for other, route in versions.items():
            href = f'href="{route}"'
            assert f'hreflang="{other}"' in languages
            assert href in languages
            assert body.count(href) == 1
        assert f'href="/{code}/" aria-current="page"' in languages


def test_staged_chapters_match_sources_and_sitemap(tmp_path, monkeypatch):
    out = tmp_path / "staged"
    monkeypatch.setattr(pages_artifact, "OUT", str(out))
    assert pages_artifact.main() == 0
    langs = {lang["code"]: lang for lang in load_langs()}
    sources = {
        (code, p.name[:2]): p
        for code, lang in langs.items()
        for p in (ROOT / lang["contentRoot"]).glob("[0-9][0-9]-*.md")
    }
    expected = {HOST + "/", *(f"{HOST}/{code}/" for code in langs)}
    descriptions = set()
    for (code, number), path in sources.items():
        routes = {
            lang: f"/{lang}/chapters/{number}/" for lang in langs if (lang, number) in sources
        }
        route = routes[code]
        expected.add(HOST + route)
        page = out / route.strip("/") / "index.html"
        assert page.is_file(), route
        html = page.read_text(encoding="utf-8")
        check_head(html, route, routes, routes.get("en", next(iter(routes.values()))))
        assert f'<html lang="{langs[code]["htmlLang"]}"' in html
        assert ('dir="rtl"' in html.split("<head>")[0]) == (code == "ar")
        md = path.read_text(encoding="utf-8")
        title = re.search("^# (.+)", md, re.MULTILINE)[1]
        assert f"<h1>{title.split('. ', 1)[-1]}</h1>" in unescape(html)
        assert f"<title>{title}" in unescape(html)
        description = re.search('<meta name="description" content="([^"]+)"', html)[1]
        assert "§TAG§" not in html
        assert "§SRC§" not in html
        assert "←" not in description
        assert description not in descriptions
        descriptions.add(description)
        graph = json.loads(
            re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.DOTALL)[1]
        )["@graph"]
        assert {"Chapter", "BreadcrumbList"} <= {node["@type"] for node in graph}
        body = html.split("<body>")[1]
        assert "<article" in body
        header = body.split("</header>")[0]
        assert title not in unescape(header)
        assert f'href="/{code}/"' in header
        panels = {}
        for name in ("chapters", "outline", "languages"):
            assert f'popovertarget="{name}"' in header
            panel = re.search(
                rf'<nav id="{name}" popover aria-label="[^"]+">(.*?)</nav>', body, re.DOTALL
            )
            assert panel, (route, name)
            panels[name] = panel[1]
        assert set(re.findall('href="([^"]+)"', panels["languages"])) == set(routes.values())
        assert re.findall('href="([^"]+)"', panels["chapters"]) == sorted(
            f"/{code}/chapters/{n}/" for c, n in sources if c == code
        )
        assert re.findall('href="([^"]+)" aria-current="page"', panels["chapters"]) == [route]
        assert 'href="#chapter"' in panels["outline"]
        assert 'id="chapter"' in body
        assert 'href="#chapter"' in header
        assert 'popovertarget="appearance"' in header
        settings = re.search(
            r'<section id="appearance" popover aria-label="[^"]+">(.*?)</section>', body, re.DOTALL
        )
        assert settings, route
        assert re.findall('data-paper="([^"]+)"', settings[1]) == ["auto", "light", "paper", "dark"]
        assert re.findall('data-step="([^"]+)"', settings[1]) == ["-1", "1"]
        assert 'popovertarget="outline"' in body.split("<article>")[1].split("<h2")[0]
        if (code, number) == ("ar", "13"):
            assert '<bdi dir="ltr">1.05–1.51</bdi>' in body
            assert '<bdi dir="ltr">95% CI 1.35–2.27</bdi>' in body
        assert 'src="/assets/reading.js"' in html
        assert (out / "assets/reading.js").is_file()
        assert "成本标签" not in body
        assert not re.search(r"<a [^>]*>https?://", body)
        assert '<link rel="icon"' in html
        assert '<link rel="stylesheet"' not in html
        assert "--measure:" in html
        assert ".reader-layout" in html
        assert ".login-page" not in html
        assert all(
            re.search(r"<span>.+</span>", row) for row in panels["outline"].split("<li>")[1:]
        )
        ids = [f"advice-{int(number)}-{i}" for i in re.findall(r"^### (\d+)\. ", md, re.MULTILINE)]
        assert ids
        assert re.findall('id="(advice-[^"]+)"', body) == ids
        assert re.findall('href="#(advice-[^"]+)"', body) == ids
        for href in re.findall('href="([^"]+)"', body):
            link = urlsplit(unescape(href))
            if link.netloc or not link.path:
                continue
            assert link.path.startswith("/")
            target = out / unquote(link.path[1:])
            assert (target / "index.html" if link.path.endswith("/") else target).is_file(), (
                page,
                href,
            )
        if (code, number) == ("en", "13"):
            assert "A windlass tourniquet costs anywhere from a few dozen to over 100 yuan." in body
            assert 'href="https://doi.org/10.1161/CIRCOUTCOMES.109.889576"' in body
            assert ">DOI: 10.1161/CIRCOUTCOMES.109.889576</a>" in body
        if (code, number) == ("id", "01"):
            assert 'href="/en/chapters/01/">versi Inggris' in body
            assert "Panduan-Untuk-Indonesia.md#bab-01" in body
    assert sorted(
        re.findall("<loc>(.*?)</loc>", (out / "sitemap.xml").read_text(encoding="utf-8"))
    ) == sorted(expected)
