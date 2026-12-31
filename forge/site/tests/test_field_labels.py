"""I18N field labels in translate/rules must appear in glass/src/model.js entry parser.

Catches the PT bug: cards showed empty Custo/Benefício and Fontes(0) because
the markdown parser only listed CN/RU/ES/EN label alternates.
"""

from __future__ import annotations

import re
import unittest
from pathlib import Path

from translate.lib.config import default_root, translation_langs
from translate.lib.labels import field_labels, source_label

ROOT = Path(default_root())
MODEL = ROOT / "forge" / "site" / "glass" / "src" / "model.js"


def _parser_block() -> str:
    text = MODEL.read_text(encoding="utf-8")
    m = re.search(
        r"if \(entry\)\{([\s\S]*?)continue;\s*\n\s*\}",
        text,
    )
    assert m, "entry field parser block not found in glass/src/model.js"
    return m.group(1)


class TestSiteFieldLabelCoverage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.block = _parser_block()

    def test_every_translation_lang_labels_appear_in_parser(self):
        missing: list[str] = []
        for lang in translation_langs(ROOT):
            labels = (*field_labels(lang, root=ROOT), source_label(lang, root=ROOT))
            missing.extend(f"{lang}:{label}" for label in labels if label not in self.block)
        self.assertEqual(
            missing,
            [],
            "glass/src/model.js entry parser missing language field labels "
            "(cards will render empty cost/gain/sources)",
        )

    def test_pt_labels_parse_sample_lines(self):
        """Smoke: Portuguese lines must populate cost/gain/grade/src/note."""
        # Exercise the actual alternatives rather than a second hand-maintained list.
        patterns = {
            name: re.compile(pattern)
            for pattern, name in re.findall(
                r"m = /(.+?)/\.exec\(line\).*?entry\.(\w+) = m\[1\]", self.block
            )
        }
        lines = {
            "cost": "- Custo: Nenhum custo.",
            "human": "- Em linguagem simples: Usar o cinto ajuda.",
            "gain": "- Benefício: Reduz cerca de 45%.",
            "grade": "- Nível de evidência: A",
            "src": "- Fontes:NHTSA (2024). <https://example.com>",
            "note": "- Notas: Também no banco de trás.",
        }
        for field, line in lines.items():
            self.assertRegex(line, patterns[field])
        self.assertEqual(patterns["grade"].match(lines["grade"]).group(1), "A")
        self.assertIn("https://example.com", patterns["src"].match(lines["src"]).group(1))


if __name__ == "__main__":
    unittest.main()
