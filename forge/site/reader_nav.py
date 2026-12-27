from html import escape

from forge.site.build_pages import i18n_str

LABELS = {
    "en": ("Chapters", "Chapter {}", "In this chapter", "Introduction", "Skip to text"),
    "ru": ("Главы", "Глава {}", "В этой главе", "Введение", "К тексту"),
    "zh": ("目录", "第 {} 章", "本章内容", "导言", "跳到正文"),
    "es": ("Capítulos", "Capítulo {}", "En este capítulo", "Introducción", "Ir al texto"),
    "pt": ("Capítulos", "Capítulo {}", "Neste capítulo", "Introdução", "Ir para o texto"),
    "ar": ("الفصول", "الفصل {}", "في هذا الفصل", "مقدمة", "انتقل إلى النص"),
    "id": ("Daftar bab", "Bab {}", "Dalam bab ini", "Pengantar", "Langsung ke teks"),
}

APPEARANCE = {
    "en": ("Themes & settings", "Smaller text", "Larger text", "Auto", "Light", "Paper", "Dark"),
    "ru": (
        "Темы и настройки",
        "Уменьшить текст",
        "Увеличить текст",
        "Авто",
        "Светлая",
        "Бумага",
        "Тёмная",
    ),
    "zh": ("主题与设置", "缩小字号", "放大字号", "自动", "浅色", "纸张", "深色"),
    "es": ("Temas y ajustes", "Reducir texto", "Ampliar texto", "Auto", "Claro", "Papel", "Oscuro"),
    "pt": (
        "Temas e ajustes",
        "Diminuir texto",
        "Aumentar texto",
        "Auto",
        "Claro",
        "Papel",
        "Escuro",
    ),
    "ar": ("السمات والإعدادات", "تصغير النص", "تكبير النص", "تلقائي", "فاتح", "ورق", "داكن"),
    "id": (
        "Tema dan pengaturan",
        "Perkecil teks",
        "Perbesar teks",
        "Otomatis",
        "Terang",
        "Kertas",
        "Gelap",
    ),
}

PATHS = {
    "back": "M15 4l-8 8 8 8",
    "chapters": "M12 6Q7 3 2 5v14q5-2 10 1 5-3 10-1V5q-5-2-10 1v14",
    "outline": "M8 5h13M8 12h13M8 19h13M3 5h.3M3 12h.3M3 19h.3",
    "magnifier": "M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0ZM16 16l5 5",
    "globe": "M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM2 12h20M12 2c-6 5-6 15 0 20 6-5 6-15 0-20Z",
    "down": "M6 9l6 6 6-6",
}


def icon(name):
    return f'<svg class="{name}" viewBox="0 0 24 24" aria-hidden="true"><path d="{PATHS[name]}"/></svg>'


def toolbar(lang, block, book):
    code = lang["code"]
    chapters, _, outline, _, skip = LABELS[code]
    search = escape(i18n_str(block, "searchShort"))
    languages = escape(i18n_str(block, "ddTitle"))
    settings = escape(APPEARANCE[code][0])
    return f"""<header class="reader-bar">
<a class="skip-text" href="#chapter">{skip}</a>
<div class="tools">
<a href="/{code}/" aria-label="{escape(book)}" title="{escape(book)}">{icon("back")}</a>
<button popovertarget="chapters" aria-label="{chapters}" title="{chapters}">{icon("chapters")}</button>
<button popovertarget="outline" aria-label="{outline}" title="{outline}">{icon("outline")}</button>
</div>
<a class="running-title" href="/{code}/">{escape(book)}</a>
<div class="tools">
<button hidden popovertarget="appearance" aria-label="{settings}" title="{settings}"><span dir="ltr">Aa</span></button>
<a class="book-search" href="/{code}/#q" aria-label="{search}" title="{search}">{icon("magnifier")}</a>
<button popovertarget="languages" aria-label="{languages}" title="{languages}">{icon("globe")}</button>
</div>
</header>"""


def appearance(code):
    title, smaller, larger, *labels = APPEARANCE[code]
    samples = "".join(
        f'<button data-paper="{name}"><span dir="ltr" aria-hidden="true">Aa</span>{label}</button>'
        for name, label in zip(("auto", "light", "paper", "dark"), labels, strict=True)
    )
    return f"""<section id="appearance" popover aria-label="{escape(title)}">
<strong>{escape(title)}</strong>
<div class="size-control">
<button data-step="-1" aria-label="{smaller}">A</button>
<output dir="ltr"></output>
<button data-step="1" aria-label="{larger}">A</button>
</div>
<div class="samples">{samples}</div>
</section>"""


def row(href, number, title, current=False):
    selected = ' aria-current="page"' if current else ""
    return f'<li><a href="{href}"{selected}><b>{number}</b><span>{escape(title)}</span></a></li>'


def panel(name, label, count, rows):
    return f"""<nav id="{name}" popover aria-label="{label}">
<div class="rail-title">{label}<span>{count}</span></div>
<ol>{rows}</ol>
</nav>"""


def navigation(code, block, number, titles, contents, editions):
    chapters, _, outline, intro, _ = LABELS[code]
    links = "".join(
        row(f"/{code}/chapters/{n}/", n, title.partition(". ")[2], n == number)
        for n, title in titles.items()
    )
    topics = row("#chapter", "", intro) + "".join(contents)
    languages = escape(i18n_str(block, "ddTitle"))
    return f"""{appearance(code)}
<nav id="languages" popover aria-label="{languages}">{editions}</nav>
{panel("chapters", chapters, len(titles), links)}
{panel("outline", outline, len(contents), topics)}"""
