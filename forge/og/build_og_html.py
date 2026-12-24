#!/usr/bin/env python3
"""Render forge/og/{en,ru,es,zh,pt,ar,id,fa}.html from forge/og/_template.html.

Usage (from repo root):
  python3 forge/og/build_og_html.py
"""

from __future__ import annotations

import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
TEMPLATE = os.path.join(HERE, "_template.html")

# Shared stats (keep in sync with site badges / README until a stats sync lands).
TIPS_N = "772"
GRADE_A_N = "497"
LINKS_N = "2310"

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
        "grade_a_label": "Grade-A evidence",
        "grade_a_suffix": "",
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
        "tips_label": "советов",
        "grade_a_label": "Доказательства класса A",
        "grade_a_suffix": "",
        "links_label": "ссылок на первоисточники",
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
        "grade_a_label": "Evidencia de grado A",
        "grade_a_suffix": "",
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
        "grade_a_label": "Evidência nível A",
        "grade_a_suffix": "",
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
        "grade_a_label": "A 级证据",
        "grade_a_suffix": " 条",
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
        "grade_a_label": "أدلة من الدرجة A",
        "grade_a_suffix": "",
        "links_label": "رابطًا للمصادر الأولية",
        "filter_label": "صفِّ حسب القيمة مقابل الجهد",
    },
    "id": {
        "font_family": LATIN_SERIF,
        "h1_size": "52",
        "brand": "HowToLiveBetter: Panduan Hidup yang Sepadan",
        "h1_line1": "Lebih sedikit waktu, tenaga, dan biaya —",
        "h1_line2": "lebih banyak hidup, kebebasan, dan uang",
        "topics": "Umur panjang | Pertolongan pertama | Uang | Hukum | Keluarga | Keterampilan",
        "tips_label": "saran",
        "grade_a_label": "bukti tingkat A",
        "grade_a_suffix": "",
        "links_label": "tautan sumber primer",
        "filter_label": "Filter menurut nilai dibanding biaya",
    },
    "fa": {
        "rtl": True,
        "font_family": ARABIC_SERIF,
        "h1_size": "52",
        "brand": "HowToLiveBetter: راهنمای زندگی باارزش",
        "h1_line1": "زمان، زحمت و خرج کمتر،",
        "h1_line2": "عمر، آزادی و پول بیشتر",
        "topics": "طول عمر | کمک‌های اولیه | پول | قانون | خانواده | مهارت‌ها",
        "tips_label": "توصیه",
        "grade_a_label": "شواهد سطح A",
        "grade_a_suffix": "",
        "links_label": "پیوند به منابع اصلی",
        "filter_label": "غربال بر پایهٔ ارزش در برابر هزینه",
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


def main() -> None:
    template = open(TEMPLATE, encoding="utf-8").read()
    for code, loc in LOCALES.items():
        values = {
            **{k: v for k, v in loc.items() if k != "rtl"},
            "tips_n": TIPS_N,
            "grade_a_n": GRADE_A_N,
            "links_n": LINKS_N,
        }
        path = os.path.join(HERE, f"{code}.html")
        html = render(template, values)
        # Without a base direction the separators and counts of an RTL card reorder.
        if loc.get("rtl"):
            html = html.replace('<div class="in">', '<div class="in" dir="rtl">')
        open(path, "w", encoding="utf-8").write(html)
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
