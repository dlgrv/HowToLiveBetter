import re
from pathlib import Path
from shutil import copytree

from translate.lib.config import default_root, load_langs

from forge.og import build_og_html as og
from forge.ops import check_content

ROOT = Path(default_root())


def test_each_readme_uses_its_number_first_cover():
    for entry in load_langs():
        code = entry["code"]
        text = (ROOT / entry["readme"]).read_text(encoding="utf-8")
        assert f"site/assets/og/{code}.png" in text
        html = (ROOT / f"forge/og/{code}.html").read_text(encoding="utf-8")
        assert len(re.findall(r"<span><b>\d+</b> ", html)) == 3, code


def test_cover_numbers_follow_source_chapters_only(tmp_path):
    book = tmp_path / "book"
    (book / "en").mkdir(parents=True)
    (book / "01-原文.md").write_text(
        "### 1. First\n- 证据等级：A\n- 来源：https://one.test http://two.test\n"
        "### 2. Second\n- 证据等级：B\n- 备注：https://three.test\nhttps://ignore.test\n",
        encoding="utf-8",
    )
    (book / "en/01-Translation.md").write_text("### 1. Ignore\n", encoding="utf-8")
    (book / "README.md").write_text("### Ignore\n", encoding="utf-8")
    stats = check_content.book_stats(tmp_path)
    assert stats == {"items": 2, "A-grade": 1, "links": 3}
    for html in og.render_covers(stats).values():
        assert re.findall(r"<b>(\d+)</b>", html) == ["2", "1", "3"]


def test_stale_png_fails_even_with_current_html(tmp_path):
    copytree(ROOT / "forge/og", tmp_path / "forge/og")
    images = tmp_path / "site/assets/og"
    copytree(ROOT / "site/assets/og", images)
    stats = check_content.book_stats(ROOT)
    assert not og.cover_issues(tmp_path, stats)
    (images / "en.png").write_bytes((images / "ru.png").read_bytes())
    (tmp_path / "forge/og/es.html").write_text("stale", encoding="utf-8")
    issues = "\n".join(og.cover_issues(tmp_path, stats))
    assert "en.png" in issues
    assert "es.html" in issues
    assert "make og" in issues
