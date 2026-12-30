"""Research notes linked from the book must survive Pages staging."""

from forge.site import pages_artifact


def test_stages_research_with_book_and_removes_stale_files(tmp_path, monkeypatch):
    site = tmp_path / "site"
    site.mkdir()
    (site / "index.html").write_text("<html></html>")
    assets = {
        "app.min.js": "export {};",
        "ui-v8/controls.css": ".toggle { display: flex; }",
        "ui-v8/glass-layer.js": "export {};",
    }
    (site / "assets/ui-v8").mkdir(parents=True)
    for asset, content in assets.items():
        (site / "assets" / asset).write_text(content)
    (site / "assets/interactive.test.mjs").write_text("// test only")
    langs = tmp_path / "translate"
    langs.mkdir()
    (langs / "langs.json").write_text(
        '{"languages": [{"code": "id", "contentRoot": "book/id", "readme": "README.id.md"}]}'
    )
    book = tmp_path / "book" / "id"
    book.mkdir(parents=True)
    (book / "07-example.md").write_text("[Guide](../../docs/research/id/guide.md)")
    research = tmp_path / "docs" / "research" / "id"
    research.mkdir(parents=True)
    (research / "guide.md").write_text("# Indonesia")
    (tmp_path / "README.id.md").write_text("# Book")
    out = tmp_path / ".publish"
    out.mkdir()
    (out / "stale.md").write_text("stale")
    monkeypatch.setattr(pages_artifact, "ROOT", str(tmp_path))
    monkeypatch.setattr(pages_artifact, "SITE", str(site))
    monkeypatch.setattr(pages_artifact, "OUT", str(out))

    assert pages_artifact.main() == 0
    assert (out / "book/id/07-example.md").is_file()
    redirect = (out / "id/chapters/07/index.html").read_text()
    assert 'content="0;url=/id/#sec-7"' in redirect
    assert "#advice-7-" in redirect
    assert "#e-7-" in redirect
    assert "/chapters/" not in (out / "sitemap.xml").read_text()
    assert (out / "docs/research/id/guide.md").read_text() == "# Indonesia"
    assert (out / "README.id.md").is_file()
    assert not (out / "stale.md").exists()
    for asset, content in assets.items():
        assert (out / "assets" / asset).read_text() == content
    assert not (out / "assets/interactive.test.mjs").exists()
