import sys

from translate.ops import status


def test_dashboard_counts_items_not_chapter_files(tmp_path, monkeypatch, capsys):
    book = tmp_path / "book"
    book.mkdir()
    (book / "06-清单.md").write_text("# 6. 清单\n## 目录\n### 1. 一\n### 2. 二\n", encoding="utf-8")
    monkeypatch.setattr(status, "root", str(tmp_path))
    monkeypatch.setattr(status, "unit_dir", lambda *_: tmp_path / "units")
    monkeypatch.setattr(sys, "argv", ["status.py", "06"])
    status.main()
    assert capsys.readouterr().out.splitlines()[1].split()[:2] == ["06", "2"]


def test_progress_counts_translated_intro_with_chinese_attribution(tmp_path):
    (tmp_path / "00.md").write_text("> [原文](../06-清单.md)\n\n# 6. List\n", encoding="utf-8")
    (tmp_path / "01.md").write_text("### 1. 一\n", encoding="utf-8")
    assert status.unit_progress(tmp_path) == (1, 2)
