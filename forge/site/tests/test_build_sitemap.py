"""Sitemap generator over a staged publish tree."""

import subprocess
from xml.etree import ElementTree as ET

import pytest

from forge.site import build_sitemap

NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"


@pytest.fixture
def publish(tmp_path):
    (tmp_path / "translate").mkdir()
    (tmp_path / "translate/langs.json").write_text(
        '{"languages": [{"code":"en","contentRoot":"book/en"},'
        '{"code":"zh","contentRoot":"book"},{"code":"ru","contentRoot":"book/ru"}]}'
    )
    (tmp_path / "book/en").mkdir(parents=True)
    (tmp_path / "book/en/01-first.md").write_text("# First")
    (tmp_path / "book/01-第一章.md").write_text("# 第一章")
    (tmp_path / "book/en/02-second.md").write_text("# Unpublished")
    pub = tmp_path / ".publish"
    for rel in (
        "index.html",
        "en/index.html",
        "zh/index.html",
        "en/chapters/01/index.html",
        "zh/chapters/01/index.html",
        "en/research/first-aid/index.html",
    ):
        path = pub / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()
    return pub


def test_only_staged_canonical_pages_in_sitemap(publish, tmp_path):
    for rel in (
        "README.md",
        "README.ru.md",
        "book/en/01-first.md",
        "docs/research/en/first-aid.md",
        "login/index.html",
        "en/privacy/index.html",
        "unknown/index.html",
        "unknown/research/first-aid/index.html",
        "en/chapters/index.html",
        "en/chapters/1/index.html",
        "en/chapters/03/index.html",
        "en/research/index.html",
        "en/research/notes.md/index.html",
        "en/research/first-aid/draft/index.html",
    ):
        path = publish / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch()

    count = build_sitemap.write_sitemap(str(publish), str(tmp_path), ["en", "zh", "ru"])
    urls = ET.ElementTree(file=publish / "sitemap.xml").findall(f"{NS}url")
    assert [url.findtext(f"{NS}loc") for url in urls] == [
        "https://book.dlgrv.com/",
        "https://book.dlgrv.com/en/",
        "https://book.dlgrv.com/en/chapters/01/",
        "https://book.dlgrv.com/en/research/first-aid/",
        "https://book.dlgrv.com/zh/",
        "https://book.dlgrv.com/zh/chapters/01/",
    ]
    assert count == len(urls)
    assert all(url.find(f"{NS}lastmod") is None for url in urls)


def test_priorities_by_url_kind(publish, tmp_path):
    entries = build_sitemap.collect_urls(str(publish), str(tmp_path), ["en"])
    assert {e["loc"]: e["priority"] for e in entries} == {
        "https://book.dlgrv.com/": "1.0",
        "https://book.dlgrv.com/en/": "0.9",
        "https://book.dlgrv.com/en/chapters/01/": "0.7",
        "https://book.dlgrv.com/en/research/first-aid/": "0.3",
    }


@pytest.fixture
def history(publish, monkeypatch):
    tmp_path = publish.parent
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("GIT_AUTHOR_NAME", "Test")
    monkeypatch.setenv("GIT_AUTHOR_EMAIL", "test@example.com")
    monkeypatch.setenv("GIT_COMMITTER_NAME", "Test")
    monkeypatch.setenv("GIT_COMMITTER_EMAIL", "test@example.com")

    def git(*args):
        subprocess.run(["git", *args], cwd=tmp_path, check=True, capture_output=True)

    git("init", "-q")
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2025-01-01T12:00:00+08:00")
    git("add", "book", "translate")
    git("commit", "-m", "Original chapters")
    (tmp_path / "book/en/01-first.md").write_text("# Updated")
    monkeypatch.setenv("GIT_COMMITTER_DATE", "2025-02-01T12:00:00+03:00")
    git("add", "book")
    git("commit", "-m", "Update English text")
    return tmp_path


def test_shallow_history_cannot_date_unchanged_chapters(publish, history):
    shallow = history / "shallow"
    subprocess.run(
        ["git", "clone", "--depth=1", history.as_uri(), str(shallow)],
        check=True,
        capture_output=True,
    )
    entries = build_sitemap.collect_urls(str(publish), str(shallow), ["zh"])
    by_loc = {e["loc"]: e["lastmod"] for e in entries}
    assert by_loc["https://book.dlgrv.com/zh/chapters/01/"] is None


def test_lastmod_only_from_latest_commit_to_matching_chapter(publish, history):
    (history / "book/en/03-new.md").touch()
    (publish / "en/chapters/03").mkdir()
    (publish / "en/chapters/03/index.html").touch()

    build_sitemap.write_sitemap(str(publish), str(history), ["en", "zh"])
    urls = ET.ElementTree(file=publish / "sitemap.xml").findall(f"{NS}url")
    assert {
        url.findtext(f"{NS}loc"): url.findtext(f"{NS}lastmod")
        for url in urls
        if url.find(f"{NS}lastmod") is not None
    } == {
        "https://book.dlgrv.com/en/chapters/01/": "2025-02-01T12:00:00+03:00",
        "https://book.dlgrv.com/zh/chapters/01/": "2025-01-01T12:00:00+08:00",
    }
    assert any(url.findtext(f"{NS}loc") == "https://book.dlgrv.com/en/chapters/03/" for url in urls)
