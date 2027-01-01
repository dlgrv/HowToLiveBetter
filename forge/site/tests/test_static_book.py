import re
from pathlib import Path
from urllib.parse import quote

from translate.lib.config import default_root, load_langs

from forge.site import pages_artifact

ROOT = Path(default_root())
HOST = "https://book.dlgrv.com"
CONTROLS = '<link rel="stylesheet" href="/assets/ui-v8/controls.css?v=11">'


def test_controls_styles_precede_the_page_skin():
    for page in (ROOT / "site").rglob("index.html"):
        html = page.read_text(encoding="utf-8")
        if 'src="/assets/app.min.js' not in html:
            continue
        head = html.split("</head>")[0]
        assert head.count(CONTROLS) == 1, page
        skin = "assets/v2.css" if "assets/v2.css" in head else "<style>"
        assert head.index(CONTROLS) < head.index(skin), page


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
    nav = root.split("<nav ")[1].split("</nav>")[0]
    assert dict(re.findall(r'hreflang="([^"]+)" href="([^"]+)"', nav)) == versions
    assert "<h1>HowToLiveBetter</h1>" in root
    for token in (
        'id="book"',
        'id="f-sec"',
        "app.min.js",
        "interactive.js",
        "SearchAction",
        '"Book"',
    ):
        assert token not in root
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
            href = f'href="/{quote(path.relative_to(ROOT).as_posix())}"'
            assert f'id="sec-{int(path.name[:2])}"' in sidebar
            assert href in sidebar
            assert body.count(href) == 1
        for other, route in versions.items():
            href = f'href="{route}"'
            assert f'hreflang="{other}"' in languages
            assert href in languages
            assert body.count(href) == 1
        assert f'href="/{code}/" aria-current="page"' in languages


def test_staged_book_has_only_locale_routes_and_all_sources(tmp_path, monkeypatch):
    out = tmp_path / "staged"
    monkeypatch.setattr(pages_artifact, "OUT", str(out))
    assert pages_artifact.main() == 0
    assets = out / "assets"
    assert not list(assets.rglob("*.test.mjs"))
    for asset in ("app.min.js", "ui-v8/controls.css", "ui-v8/glass-layer.js"):
        assert (assets / asset).stat().st_size > 0
    langs = {lang["code"]: lang for lang in load_langs()}
    assert not (assets / "reading.js").exists()
    assert (out / "index.html").read_bytes() == (ROOT / "site/index.html").read_bytes()
    assert not (out / "reader.html").exists()
    for code, lang in langs.items():
        html = (out / code / "index.html").read_text(encoding="utf-8")
        assert "/chapters/" not in html
        assert f"window.__HTLB_LANG__='{code}';window.__HTLB_BASE__='../';" in html
        assert "<!-- locale -->" not in html
        assert html.count("partialLoad:") == len(langs)
        assert '"@type": "Book"' in html
        assert f'<html lang="{lang["htmlLang"]}"' in html
        assert ('dir="rtl"' in html.split("<head>")[0]) == (code == "ar")
        assert (out / lang["readme"]).is_file()
        chapters = sorted((ROOT / lang["contentRoot"]).glob("[0-9][0-9]-*.md"))
        assert chapters
        assert re.findall(r'id="sec-(\d+)"', html) == [str(int(p.name[:2])) for p in chapters]
        for source in chapters:
            assert (out / source.relative_to(ROOT)).read_bytes() == source.read_bytes()
            number = source.name[:2]
            redirect = (out / code / "chapters" / number / "index.html").read_text()
            assert f'content="0;url=/{code}/#sec-{int(number)}"' in redirect
            assert f"#e-{int(number)}-" in redirect
    expected = {HOST + "/", *(f"{HOST}/{code}/" for code in langs)}
    assert sorted(
        re.findall("<loc>(.*?)</loc>", (out / "sitemap.xml").read_text(encoding="utf-8"))
    ) == sorted(expected)
