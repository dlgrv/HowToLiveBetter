#!/usr/bin/env python3
"""Render forge/og/{en,ru,es,zh,pt,ar,id}.html from forge/og/_template.html.

Usage (from repo root):
  python3 forge/og/build_og_html.py
"""

from __future__ import annotations

import argparse
import hashlib
import os
import re
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

from forge.ops.book_stats import book_stats

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TEMPLATE = HERE / "_template.html"
CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"

LATIN_SERIF = 'Georgia,"Times New Roman","Noto Serif",serif'
ARABIC_SERIF = '"Noto Sans Arabic",Georgia,"Times New Roman",serif'
CJK_SERIF = (
    'Georgia,"Songti SC","STSong",SimSun,"PingFang SC","Microsoft YaHei",'
    '"Noto Serif SC","Source Han Serif SC","Times New Roman",serif'
)

LOCALES = {
    "en": {
        "font_family": LATIN_SERIF,
        "h1_size": "56",
        "brand": "HowToLiveBetter: The Best-Value Life Guide",
        "h1_line1": "Less time, effort, and expense —",
        "h1_line2": "more life, freedom, and money",
        "topics": "Longevity | First aid | Money | Law | Safety net | Family | Skills",
        "tips_label": "tips",
        "grade_a_label": "tips with grade A evidence",
        "links_label": "primary-source links",
        "filter_label": "Filter by value-for-effort",
    },
    "ru": {
        "font_family": LATIN_SERIF,
        "h1_size": "52",
        "brand": "Гид по жизни с лучшим соотношением цены и результата",
        "h1_line1": "Меньше времени, сил и расходов —",
        "h1_line2": "больше жизни, свободы и денег",
        "topics": "Долголетие | Первая помощь | Деньги | Право | Семья | Навыки",
        "filter_label": "Фильтр по выгодности",
    },
    "es": {
        "font_family": LATIN_SERIF,
        "h1_size": "52",
        "brand": "HowToLiveBetter: Guía de la vida al mejor precio",
        "h1_line1": "Menos tiempo, esfuerzo y gasto —",
        "h1_line2": "más vida, libertad y dinero",
        "topics": "Longevidad | Primeros auxilios | Dinero | Leyes | Familia | Habilidades",
        "tips_label": "consejos",
        "grade_a_label": "con evidencia de grado A",
        "links_label": "enlaces a fuentes primarias",
        "filter_label": "Filtro por relación valor-precio",
    },
    "pt": {
        "font_family": LATIN_SERIF,
        "h1_size": "52",
        "brand": "HowToLiveBetter: Guia de vida com melhor custo-benefício",
        "h1_line1": "Menos tempo, esforço e gasto —",
        "h1_line2": "mais vida, liberdade e dinheiro",
        "topics": "Longevidade | Primeiros socorros | Dinheiro | Leis | Família | Habilidades",
        "tips_label": "recomendações",
        "grade_a_label": "com evidência de nível A",
        "links_label": "links para fontes primárias",
        "filter_label": "Filtro por custo-benefício",
    },
    "zh": {
        "font_family": CJK_SERIF,
        "h1_size": "52",
        "brand": "高性价比人生指南",
        "h1_line1": "用最少的钱、时间和精力，",
        "h1_line2": "换回寿命、金钱和自由",
        "topics": "长寿防病 | 急救 | 省钱理财 | 法律红线 | 失业兜底 | 家庭 | 技能",
        "tips_label": "条建议",
        "grade_a_label": "条建议的证据等级为 A",
        "links_label": "条原始文献链接",
        "filter_label": "可按性价比筛选",
    },
    "ar": {
        "font_family": ARABIC_SERIF,
        "h1_size": "52",
        "brand": "HowToLiveBetter: دليل الحياة الأعلى قيمة",
        "h1_line1": "وقت وجهد ونفقة أقل —",
        "h1_line2": "حياة وحرية ومال أكثر",
        "topics": "طول العمر | الإسعافات الأولية | المال | القانون | الأسرة | المهارات",
        "tips_label": "نصيحة",
        "grade_a_label": "نصيحة بأدلة من الدرجة A",
        "links_label": "رابطًا للمصادر الأولية",
        "filter_label": "صفِّ حسب القيمة مقابل الجهد",
    },
    "id": {
        "font_family": LATIN_SERIF,
        "h1_size": "44",
        "brand": "HowToLiveBetter: Panduan Hidup yang Sepadan",
        "h1_line1": "Lebih sedikit waktu, tenaga, dan biaya —",
        "h1_line2": "lebih banyak hidup, kebebasan, dan uang",
        "topics": "Umur panjang | Pertolongan pertama | Uang | Hukum | Keluarga | Keterampilan",
        "tips_label": "saran",
        "grade_a_label": "saran dengan bukti tingkat A",
        "links_label": "tautan sumber primer",
        "filter_label": "Filter menurut nilai dibanding biaya",
    },
}


def render(template: str, values: dict[str, str]) -> str:
    out = template

    def repl(match: re.Match[str]) -> str:
        key = match.group(1).strip()
        if key not in values:
            raise SystemExit(f"unknown placeholder: {{{{{key}}}}}")
        return values[key]

    out = re.sub(r"\{\{\s*([a-z0-9_]+)\s*\}\}", repl, out)
    leftover = re.findall(r"\{\{[^}]+\}\}", out)
    if leftover:
        raise SystemExit(f"unreplaced placeholders: {leftover}")
    return out


def ru_count(n, one, few, many):
    if 11 <= n % 100 <= 14:
        return many
    if n % 10 == 1:
        return one
    return few if 2 <= n % 10 <= 4 else many


def render_covers(stats):
    template = TEMPLATE.read_text(encoding="utf-8")
    covers = {}
    for code, loc in LOCALES.items():
        values = {
            **loc,
            "language": code,
            "direction": "rtl" if code == "ar" else "ltr",
            "tips_n": str(stats["items"]),
            "grade_a_n": str(stats["A-grade"]),
            "links_n": str(stats["links"]),
        }
        if code == "ru":
            values["tips_label"] = ru_count(stats["items"], "совет", "совета", "советов")
            grade = ru_count(stats["A-grade"], "совет", "совета", "советов")
            values["grade_a_label"] = f"{grade} с уровнем доказательности A"
            links = ru_count(stats["links"], "ссылка", "ссылки", "ссылок")
            values["links_label"] = f"{links} на источники"
        covers[code] = render(template, values)
    return covers


def fingerprint(html, png):
    return hashlib.sha256(html.encode() + png).hexdigest()


def cover_issues(root, stats):
    folder = Path(root) / "forge/og"
    manifest = folder / "covers.sha256"
    if not manifest.is_file():
        return ["[og] missing covers.sha256; run make og"]
    hashes = manifest.read_text(encoding="utf-8").splitlines()
    issues = []
    for code, html in render_covers(stats).items():
        path = folder / f"{code}.html"
        png = Path(root) / f"site/assets/og/{code}.png"
        if not path.is_file() or path.read_text(encoding="utf-8") != html:
            issues.append(f"[og] stale or missing {path.name}; run make og")
        if not png.is_file() or f"{code} {fingerprint(html, png.read_bytes())}" not in hashes:
            issues.append(f"[og] stale or missing {png.name}; run make og")
    return issues


def screenshot(path, target):
    with TemporaryDirectory() as tmp:
        png = Path(tmp) / target.name
        subprocess.run(
            [
                os.environ.get("CHROME", CHROME),
                "--headless",
                "--disable-gpu",
                "--hide-scrollbars",
                "--force-device-scale-factor=1",
                "--window-size=1200,630",
                f"--user-data-dir={tmp}/profile",
                f"--screenshot={png}",
                path.as_uri(),
            ],
            check=True,
            timeout=60,
        )
        data = png.read_bytes()
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise SystemExit(f"Invalid Chrome screenshot: {path.name}")
        target.write_bytes(data)
        return data


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--png", action="store_true")
    args = parser.parse_args()
    images = ROOT / "site/assets/og"
    hashes = []
    if args.png:
        images.mkdir(parents=True, exist_ok=True)
    for code, html in render_covers(book_stats(ROOT)).items():
        path = HERE / f"{code}.html"
        path.write_text(html, encoding="utf-8")
        print(f"wrote {path}")
        if args.png:
            data = screenshot(path, images / f"{code}.png")
            hashes.append(f"{code} {fingerprint(html, data)}\n")
    if args.png:
        (HERE / "covers.sha256").write_text("".join(hashes), encoding="utf-8")


if __name__ == "__main__":
    main()
