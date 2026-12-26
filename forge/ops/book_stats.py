import re
from pathlib import Path


def book_stats(root):
    items = a_grade = links = 0
    for path in (Path(root) / "book").glob("[0-9][0-9]-*.md"):
        text = path.read_text(encoding="utf-8")
        items += len(re.findall(r"^### ", text, re.MULTILINE))
        a_grade += len(re.findall(r"^\s*-\s*证据等级：A", text, re.MULTILINE))
        for line in text.splitlines():
            if line.startswith(("- 来源：", "- 来源:", "- 备注：", "- 备注:")):
                links += len(re.findall(r"https?://", line))
    return {"items": items, "A-grade": a_grade, "links": links}
