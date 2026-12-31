"""llms-full.txt generator over a staged publish tree."""

from forge.site import build_llms_full

LANGS = [
    {"code": "en", "contentRoot": "book/en", "readme": "README.md"},
    {"code": "ru", "contentRoot": "book/ru", "readme": "README.ru.md"},
    {"code": "zh", "contentRoot": "book", "readme": "README.zh.md"},
]


def _make_publish(tmp_path):
    pub = tmp_path / "staged"
    (pub / "book" / "en").mkdir(parents=True)
    (pub / "book" / "ru").mkdir(parents=True)
    (pub / "README.md").write_text("# Book (en)")
    (pub / "README.ru.md").write_text("# Книга (ru)")
    (pub / "book" / "01-source.md").write_text("# 第一章")
    (pub / "book" / "en" / "01-source.md").write_text("# Chapter One")
    (pub / "book" / "ru" / "01-source.md").write_text("# Глава One")
    (pub / "book" / "en" / "99-late.md").write_text("# Chapter Ninety-Nine")
    return pub


def test_sections_order_is_readmes_then_chapters_per_lang(tmp_path):
    pub = _make_publish(tmp_path)
    urls = [s["url"] for s in build_llms_full.collect_sections(str(pub), LANGS)]

    assert urls == [
        "https://book.dlgrv.com/README.md",
        "https://book.dlgrv.com/README.ru.md",
        # chapters follow langs.json order (en, ru, zh); zh root is the bare book/
        "https://book.dlgrv.com/book/en/01-source.md",
        "https://book.dlgrv.com/book/en/99-late.md",
        "https://book.dlgrv.com/book/ru/01-source.md",
        "https://book.dlgrv.com/book/01-source.md",
    ]


def test_render_has_header_and_separators(tmp_path):
    pub = _make_publish(tmp_path)
    sections = build_llms_full.collect_sections(str(pub), LANGS)
    text = build_llms_full.render_llms_full(sections, "2026-10-21")

    assert text.startswith("# How to Live Better — full book")
    assert "https://book.dlgrv.com/llms.txt" in text
    assert "Generated: 2026-10-21" in text
    # every section header is a stable URL followed by its body
    assert "# https://book.dlgrv.com/book/en/01-source.md\n\n# Chapter One" in text
    assert text.count("\n---\n\n") == len(sections)


def test_write_llms_full_roundtrip(tmp_path):
    pub = _make_publish(tmp_path)
    count = build_llms_full.write_llms_full(str(pub), LANGS, "2026-10-21")

    out = pub / "llms-full.txt"
    assert out.is_file()
    assert count == 6
    assert "# Книга (ru)" in out.read_text(encoding="utf-8")


def test_license_is_attributed_to_the_chinese_original(tmp_path):
    pub = _make_publish(tmp_path)
    build_llms_full.write_llms_full(str(pub), LANGS, "2026-10-21")

    for name in ("llms-full.txt", "llms.txt"):
        text = (pub / name).read_text()
        assert "Unlicense" not in text
        credit = next((line for line in text.splitlines() if "CC BY 4.0" in line), "")
        assert "Chinese original" in credit
        assert "https://github.com/eternity4719/HowToLiveBetter" in credit
        assert "https://creativecommons.org/licenses/by/4.0/" in credit


def test_index_replaces_fallback_with_staged_counts_per_language(tmp_path):
    pub = _make_publish(tmp_path)
    index = pub / "llms.txt"
    index.write_text("old counts")
    for code in ("en", "zh"):
        (pub / code).mkdir()
        (pub / code / "index.html").write_text("<html></html>")
    (pub / "book/01-source.md").write_text("# 第一章\n### 1. 一\n### 2. 二\n### Notes")
    (pub / "book/en/99-late.md").write_text("# Update\n### 1. New item")
    (pub / "book/notes.md").write_text("### 1. Not a chapter")
    (pub / "README.md").write_text("### 1. Not a recommendation")
    langs = [dict(LANGS[0], menuLabel="English"), dict(LANGS[2], menuLabel="中文")]

    build_llms_full.write_llms_full(str(pub), langs, "2026-10-21")

    text = index.read_text()
    assert "old counts" not in text
    assert "2 languages" in text
    assert "[English](https://book.dlgrv.com/en/): 2 chapters, 1 recommendation" in text
    assert "[中文](https://book.dlgrv.com/zh/): 1 chapter, 2 recommendations" in text
    assert "https://book.dlgrv.com/README.md" in text
    assert "README.zh.md" not in text
    assert "https://book.dlgrv.com/ru/" not in text


def test_index_pairs_section_anchors_with_real_markdown_paths(tmp_path):
    pub = _make_publish(tmp_path)
    (pub / "llms.txt").write_text("stale")
    (pub / "sitemap.xml").write_text("<urlset/>")
    research = pub / "docs/research/en"
    research.mkdir(parents=True)
    (research / "guide.md").write_text("# Useful guide")
    for code in ("en", "zh", "fr"):
        directory = pub / code
        directory.mkdir()
        (directory / "index.html").write_text("<html></html>")
    (pub / "translations").mkdir()
    (pub / "translations/07-La vie.md").write_text("# 7. La vie")
    french = {"code": "fr", "contentRoot": "translations", "readme": "README.fr.md"}

    build_llms_full.write_llms_full(str(pub), [LANGS[0], LANGS[2], french], "2026-10-21")

    text = (pub / "llms.txt").read_text()
    assert "/chapters/" not in text
    assert "[Chapter One](https://book.dlgrv.com/en/#sec-1)" in text
    assert "[Chapter Ninety-Nine](https://book.dlgrv.com/en/#sec-99)" in text
    assert "https://book.dlgrv.com/book/en/99-late.md" in text
    assert "https://book.dlgrv.com/zh/#sec-1" in text
    assert "https://book.dlgrv.com/book/01-source.md" in text
    assert "https://book.dlgrv.com/fr/#sec-7" in text
    assert "https://book.dlgrv.com/translations/07-La%20vie.md" in text
    assert "https://book.dlgrv.com/llms-full.txt" in text
    assert "https://book.dlgrv.com/sitemap.xml" in text
    assert "https://book.dlgrv.com/docs/research/en/guide.md" in text


def test_index_omits_unstaged_html_and_keeps_markdown(tmp_path):
    pub = _make_publish(tmp_path)
    build_llms_full.write_llms_full(str(pub), LANGS, "2026-10-21")

    index = pub / "llms.txt"
    assert index.is_file()
    text = index.read_text()
    assert "https://book.dlgrv.com/en/" not in text
    assert "https://book.dlgrv.com/book/en/01-source.md" in text


def test_index_lists_all_chapters_and_long_reads_in_registry_primary_language(tmp_path):
    pub = _make_publish(tmp_path)
    (pub / "book/ru/02-next.md").write_text("# Дальше")
    research = pub / "docs/research/ru"
    research.mkdir(parents=True)
    (research / "guide.md").write_text("# Руководство")
    langs = [LANGS[0], dict(LANGS[1], primary=True, menuLabel="Русский")]

    build_llms_full.write_llms_full(str(pub), langs, "2026-10-21")

    text = (pub / "llms.txt").read_text()
    assert "https://book.dlgrv.com/book/ru/02-next.md" in text
    assert "https://book.dlgrv.com/docs/research/ru/guide.md" in text
    assert "https://book.dlgrv.com/book/en/99-late.md" not in text
