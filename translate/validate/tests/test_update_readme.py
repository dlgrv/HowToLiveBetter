from pathlib import Path

from forge.ops.update_readme import check_readme, scan_chapters

from translate.test_paths import REPO_ROOT


def test_indonesian_chapter_table():
    chapters = scan_chapters(Path(REPO_ROOT) / "book/id")
    assert check_readme(chapters, "README.id.md")[0] is None


def test_indonesian_intro_link_does_not_replace_missing_table_row(tmp_path):
    chapters = scan_chapters(Path(REPO_ROOT) / "book/id")
    lines = (Path(REPO_ROOT) / "README.id.md").read_text(encoding="utf-8").splitlines()
    readme = tmp_path / "README.id.md"
    readme.write_text(
        "\n".join(line for line in lines if not line.startswith("| [7]")), encoding="utf-8"
    )
    assert check_readme(chapters, readme)[0] == "Chapters not in README: [7]"
