"""Chip-checkbox contract: filter chips render a check square in both skins.

Pure CSS on .chip + [aria-pressed] (synced by syncControls), so the test
only asserts both shipped stylesheets carry the ::before box, the checked
rule, and the checkmark svg — enough to catch a dropped restyle.
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def _has_chip_checkbox(css: str) -> bool:
    return (
        ".chip::before" in css
        and bool(re.search(r'\.chip\[aria-pressed="true"\]::before', css))
        and "M20 6 9 17l-5-5" in css  # checkmark path
        and "border-radius" in css
    )


def test_v2_skin_chips_have_checkbox():
    css = (ROOT / "forge/v2.css").read_text(encoding="utf-8")
    assert _has_chip_checkbox(css), "v2.css lost the chip checkbox styling"
    assert re.search(r"\.chip::after,\.toggle::after\s*\{[^}]*background:var\(--bg\)", css)
    assert '.chip[aria-pressed="true"]::after,.toggle:has(input:checked)::after' in css


def test_v2_filter_spacing_and_touch_targets():
    css = (ROOT / "forge/v2.css").read_text(encoding="utf-8")
    assert re.search(r"\.group\+\.group\s*\{[^}]*--ui-row-pad:var\(--sp-1\) 0", css)
    for control in ("chip", "toggle", "reset"):
        assert re.search(rf"\.{control}\s*\{{[^}}]*padding:var\(--ui-row-pad\)", css)
    assert "--group-gap:var(--sp-4)" in css
    assert re.search(r"\.chip\s*\{[^}]*align-items:center", css)
    assert re.search(
        r"@media \(any-pointer:coarse\)\s*\{[^}]*\.chip,\.toggle,\.reset\)[^}]*min-height:44px", css
    )


def test_v1_skin_chips_have_checkbox():
    html = (ROOT / "site/index.html").read_text(encoding="utf-8")
    assert _has_chip_checkbox(html), "site/index.html lost the chip checkbox styling"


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
    assert re.search(r"\.search input:focus\s*\{[^}]*width:calc\(100vw", css)
    assert ":focus-within:has(input:not(:placeholder-shown))" not in css
    assert ".search:focus-within + .nav-r" in css


def test_filter_motion_keeps_original_results_in_the_list():
    html = (ROOT / "site/index.html").read_text(encoding="utf-8")
    filtering = html.split("function renderCard(", 1)[1].split("function spyTick(", 1)[0]
    assert "cloneNode(" not in filtering
    assert "appendChild(" not in filtering
    assert "el.hidden = !ok" in filtering


def test_v2_filter_and_chapter_motion_is_optional():
    css = (ROOT / "forge/v2.css").read_text(encoding="utf-8")
    normal = css.split("@media (prefers-reduced-motion:no-preference){")[-1].split(
        "@media (prefers-reduced-motion:reduce){"
    )[0]
    assert re.search(r"\.chip::after,\.toggle::after\s*\{[^}]*transition:[^}]*clip-path", normal)
    assert re.search(r"\.sec-links::before\s*\{[^}]*transition:[^}]*transform", normal)
    assert re.search(r"\.nav-r\s*\{[^}]*transition:[^}]*opacity", normal)


def test_v1_skin_disclosure_and_useful():
    html = (ROOT / "site/index.html").read_text(encoding="utf-8")
    assert _has_disclosure_markers(html), "site/index.html lost the summary/expand carets"
    assert _has_useful_bookmark(html), "site/index.html lost the useful bookmark icon"
