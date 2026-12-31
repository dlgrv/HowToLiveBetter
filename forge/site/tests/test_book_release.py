import json

import pytest


@pytest.fixture
def release(tmp_path):
    root = tmp_path / "web"
    old = root / "releases/previous"
    old.mkdir(parents=True)
    (root / "current").symlink_to(old)
    site = tmp_path / "new"
    files = [
        "README.md",
        "assets/v2.css",
        "assets/interactive.js",
        "assets/app.min.js",
        "assets/ui-v8/controls.css",
        "assets/ui-v8/glass-layer.js",
        "book/chapter.md",
    ]
    key = "7f63dd172bcfa3b6a981f13a38e03eaf"
    site.mkdir()
    (site / f"{key}.txt").write_text(key)
    routes = ("/", "/ar/", "/en/", "/es/", "/id/", "/pt/", "/ru/", "/zh/")
    files.extend(route[1:] + "index.html" for route in routes)
    for route in routes[1:]:
        files.extend(f"{route[1:]}chapters/{n:02}/index.html" for n in range(1, 36))
    for name in files:
        file = site / name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text("content")
    entries = "".join(f"<url><loc>https://book.dlgrv.com{route}</loc></url>" for route in routes)
    (site / "sitemap.xml").write_text(f"<urlset>{entries}</urlset>")
    (site / "updates.json").write_text(json.dumps({"items": {"01-1": {}}}))
    return root, site, old


@pytest.mark.parametrize(
    ("defect", "reason"),
    [
        ("symlink", "unsafe"),
        ("missing", "incomplete"),
        ("missing-redirect", "incomplete"),
        ("empty-history", "history"),
        ("stale", "main changed"),
        ("race", "current changed"),
        ("partial-map", "sitemap"),
        ("extra-route", "sitemap"),
        ("no-key", "IndexNow"),
        ("empty-css", "incomplete"),
        ("empty-app", "incomplete"),
        ("empty-controls", "incomplete"),
        ("empty-glass", "incomplete"),
    ],
)
def test_bad_release_leaves_current_intact(release, defect, reason):
    from deploy.book.publish import publish

    root, site, old = release
    sha = "a" * 40
    if defect == "symlink":
        (site / "extra").symlink_to(old)
    if defect == "missing":
        (site / "ru/index.html").unlink()
    if defect == "empty-history":
        (site / "updates.json").write_text('{"items": {}}')
    if defect == "partial-map":
        (site / "sitemap.xml").write_text(
            "<urlset><url><loc>https://book.dlgrv.com/</loc></url></urlset>"
        )
    if defect == "missing-redirect":
        (site / "ru/chapters/01/index.html").unlink()
    if defect == "extra-route":
        sitemap = site / "sitemap.xml"
        extra = "<url><loc>https://book.dlgrv.com/ru/chapters/01/</loc></url>"
        sitemap.write_text(sitemap.read_text().replace("</urlset>", extra + "</urlset>"))
    if defect == "no-key":
        next(site.glob("*.txt")).unlink()
    empty_assets = {
        "empty-app": "app.min.js",
        "empty-controls": "ui-v8/controls.css",
        "empty-glass": "ui-v8/glass-layer.js",
        "empty-css": "v2.css",
    }
    if defect in empty_assets:
        (site / "assets" / empty_assets[defect]).write_bytes(b"")
    if defect == "race":
        (root / "current").unlink()
        (root / "current").symlink_to(root / "releases/other")
    with pytest.raises(ValueError, match=reason):
        publish(root, site, sha, old.name, lambda: "b" * 40 if defect == "stale" else sha)
    assert (root / "current").readlink().name == ("other" if defect == "race" else "previous")
    assert list((root / "releases").iterdir()) == [old]


def test_release_is_atomic_and_preserves_previous(release):
    from deploy.book.publish import publish

    root, site, old = release
    sha = "a" * 40

    def tip():
        assert (root / "current").resolve() == old
        return sha

    publish(root, site, sha, old.name, tip)
    current = (root / "current").resolve(strict=True)
    assert current.parent == root / "releases"
    assert current.name.endswith(sha)
    assert (current / "ru/index.html").read_text() == "content"
    assert old.is_dir()


@pytest.mark.parametrize("last_response", [b"content200", b"different200", b"content302"])
def test_verify_local_https_or_rollback(release, monkeypatch, last_response):
    from deploy.book import publish as book

    root, site, old = release
    sha = "b" * 40
    urls = []

    def curl(args, *, timeout):
        assert args[0] == "curl"
        assert args[args.index("--resolve") + 1] == "book.dlgrv.com:443:127.0.0.1"
        assert args[args.index("--noproxy") + 1] == "*"
        assert timeout > 0
        urls.append(args[-1])
        assert book.current_name(root).endswith(sha)
        assert (root / book.JOURNAL).is_file()
        return b"content200" if len(urls) == 1 else last_response

    monkeypatch.setattr(book.subprocess, "check_output", curl)
    if last_response == b"content200":
        book.publish(root, site, sha, old.name, lambda: sha, book.check_https)
        assert book.current_name(root).endswith(sha)
    else:
        with pytest.raises(ValueError, match="unexpected local HTTPS"):
            book.publish(root, site, sha, old.name, lambda: sha, book.check_https)
        assert book.current_name(root) == old.name
    assert urls == ["https://book.dlgrv.com/", "https://book.dlgrv.com/en/"]
    assert not (root / book.JOURNAL).exists()


def test_recover_interrupted_book_switch(release):
    from deploy.book import publish as book

    root, site, old = release
    sha = "b" * 40

    def interrupt(_site):
        raise KeyboardInterrupt

    with pytest.raises(KeyboardInterrupt):
        book.publish(root, site, sha, old.name, lambda: sha, interrupt)
    assert book.current_name(root).endswith(sha)
    assert (root / book.JOURNAL).exists()
    book.recover(root)
    book.recover(root)
    assert book.current_name(root) == old.name
    assert not (root / book.JOURNAL).exists()


def test_recover_preserves_manual_switch_and_rejects_unsafe_target(release):
    from deploy.book import publish as book

    root, _, old = release
    journal = root / book.JOURNAL
    (old.parent / "manual").mkdir()
    for target in ("../outside", "missing", "manual"):
        journal.write_text(json.dumps([target, "20261228T131000Z-" + "b" * 40]))
        with pytest.raises(ValueError, match=r"journal|recovery"):
            book.recover(root)
        assert book.current_name(root) == old.name
        assert journal.exists()


def test_timer_only_builds_changed_main():
    from deploy.book.publish import pending

    sha = "f" * 40
    assert pending("20261228T131000Z", sha)
    assert pending("20261228T131000Z-" + "b" * 40, sha)
    assert not pending("20261228T131000Z-" + sha, sha)


def test_prune_only_owned_releases_and_keep_rollback(release):
    from deploy.book.publish import prune

    root, _, old = release
    releases = old.parent
    automatic = [releases / (f"20261228T1300{i:02}Z-" + "a" * 40) for i in range(8)]
    for path in automatic:
        path.mkdir()
    (root / "current").unlink()
    (root / "current").symlink_to(automatic[-1])
    link = releases / ("20261228T120000Z-" + "b" * 40)
    link.symlink_to(old)
    prune(root, automatic[0].name)
    assert old.is_dir()
    assert link.is_symlink()
    assert automatic[0].is_dir()
    assert automatic[-1].is_dir()
    assert not automatic[1].exists()
