"""The router and locale pages share the chip and card disclosure styles."""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def test_filter_rows_leave_the_mark_to_glass_checkbox():
    css = (ROOT / "forge/v2.css").read_text(encoding="utf-8")
    assert not re.search(r"\.(?:chip|toggle)::(?:before|after)", css)
    assert ".toggle input" not in css
    # The label extends over the row, but the glass button still receives presses.
    assert re.search(r"\.toggle label::after\s*\{[^}]*position:absolute;inset:0", css)
    assert re.search(r"\.toggle \[role=checkbox\]\s*\{[^}]*z-index:1", css)


def test_v2_filter_spacing_and_touch_targets():
    css = (ROOT / "forge/v2.css").read_text(encoding="utf-8")
    assert re.search(r"\.group\+\.group\s*\{[^}]*--ui-row-pad:var\(--sp-1\) 0", css)
    for control in ("toggle", "reset"):
        assert re.search(rf"\.{control}\s*\{{[^}}]*padding:var\(--ui-row-pad\)", css)
    assert "--group-gap:var(--sp-4)" in css
    assert re.search(r"\.toggle\s*\{[^}]*align-items:center", css)
    assert "--tap-h:44px" in css
    assert re.search(
        r"@media \(any-pointer:coarse\)\s*\{[^}]*\.toggle,\.reset\)[^}]*min-height:var\(--tap-h\)",
        css,
    )


def test_router_links_shared_stylesheet():
    html = (ROOT / "site/index.html").read_text(encoding="utf-8")
    assert '<link rel="stylesheet" href="assets/v2.css">' in html
    assert (ROOT / "site/assets/v2.css").read_bytes() == (ROOT / "forge/v2.css").read_bytes()


def _has_disclosure_markers(css: str) -> bool:
    return (
        ".src summary::before" in css
        and ".src[open] summary::before" in css
        and ".card-expand::before" in css
        and ".card.expanded .card-expand::before{transform:rotate(45deg)}" in css
    )


def _has_useful_bookmark(css: str) -> bool:
    return (
        ".htlb-vote::before" in css
        and "mask-image" in css
        and "M7 10v12" in css  # thumb path
        and bool(re.search(r'\.htlb-vote\[aria-pressed="true"\]::before', css))
        and "fill='black' stroke='black'" in css  # pressed = filled thumb
        and ".htlb-vote-dislike" in css  # dislike = rotated thumb
    )


def test_v2_skin_disclosure_and_useful():
    css = (ROOT / "forge/v2.css").read_text(encoding="utf-8")
    assert _has_disclosure_markers(css), "v2.css lost the summary/expand carets"
    assert _has_useful_bookmark(css), "v2.css lost the useful bookmark icon"


def test_v2_card_motion():
    css = (ROOT / "forge/v2.css").read_text(encoding="utf-8")
    motion = css.split("@media (prefers-reduced-motion:no-preference){")[-1]
    normal, reduced = motion.split("@media (prefers-reduced-motion:reduce){", 1)
    assert re.search(r"\.reveal\s*\{[^}]*transition:[^}]*grid-template-rows[^}]*opacity", normal)
    assert re.search(
        r"\.switching-view>\.card-expand\s*\{[^}]*transition:[^}]*height[^}]*opacity", normal
    )
    assert re.search(r"\.compact-btn svg\s*\{[^}]*transition:[^}]*transform", normal)
    assert re.search(r"\.htlb-vote[^{}]*:active\s*\{[^}]*scale:", normal)
    assert re.search(r"\.htlb-vote[^{}]*::before\s*\{[^}]*animation:", normal)
    assert "*,*::before,*::after{transition:none!important;animation:none!important}" in reduced


def test_mobile_search_opens_on_focus_even_before_typing():
    css = (ROOT / "forge/v2.css").read_text(encoding="utf-8")
    assert re.search(r"\.search-lens:focus-within\s*\{[^}]*width:calc\(100vw", css)
    assert ":focus-within:has(input:not(:placeholder-shown))" not in css
    assert ".search:focus-within + .nav-r" in css


def test_filter_motion_keeps_original_results_in_the_list():
    cards = (ROOT / "forge/site/glass/src/cards.jsx").read_text(encoding="utf-8")
    assert "cloneNode(" not in cards
    assert "appendChild(" not in cards
    assert "hidden={!visible}" in cards
    assert "<Card key={e.id}" in cards


def test_v2_filter_and_chapter_motion_is_optional():
    css = (ROOT / "forge/v2.css").read_text(encoding="utf-8")
    normal = css.split("@media (prefers-reduced-motion:no-preference){")[-1].split(
        "@media (prefers-reduced-motion:reduce){"
    )[0]
    assert re.search(r"\.toggle\s*\{[^}]*transition:color", normal)
    assert re.search(r"\.sec-links::before\s*\{[^}]*transition:[^}]*transform", normal)
    assert re.search(r"\.nav-r\s*\{[^}]*transition:[^}]*opacity", normal)


def test_locale_embeds_shared_stylesheet():
    html = (ROOT / "site/ru/index.html").read_text(encoding="utf-8")
    css = (ROOT / "forge/v2.css").read_text(encoding="utf-8")
    assert f"<style>\n{css}\n</style>" in html
