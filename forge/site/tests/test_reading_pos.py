"""Resume-reading model and browser behavior of the React index."""

from __future__ import annotations

import unittest

import pytest

from forge.site.reading_pos import (
    CardGeom,
    TargetState,
    parse_hash_id,
    parse_nav_h_css,
    pick_current_pos_id,
    pos_key,
    pos_nav_offset,
    resolve_restore_id,
)
from forge.site.tests import test_index_browser

index_page = test_index_browser.index_page


class TestPosKey(unittest.TestCase):
    def test_lang_scoped(self):
        self.assertEqual(pos_key("ru"), "htlb-pos:ru")
        self.assertEqual(pos_key("en"), "htlb-pos:en")
        self.assertNotEqual(pos_key("ru"), pos_key("en"))


class TestNavOffset(unittest.TestCase):
    def test_default_when_none(self):
        self.assertEqual(pos_nav_offset(None), 80.0)

    def test_nan_and_inf_use_default(self):
        self.assertEqual(pos_nav_offset(float("nan")), 80.0)
        self.assertEqual(pos_nav_offset(float("inf")), 80.0)

    def test_css_px_value(self):
        self.assertEqual(pos_nav_offset(56.0), 80.0)
        self.assertEqual(pos_nav_offset(parse_nav_h_css("56px")), 80.0)

    def test_parse_nav_h_empty(self):
        self.assertIsNone(parse_nav_h_css(""))
        self.assertIsNone(parse_nav_h_css("   "))


class TestPickCurrentPosId(unittest.TestCase):
    def setUp(self):
        self.limit = 80.0
        self.cards = [
            CardGeom("e-1-1", top=200, hidden=False),
            CardGeom("e-1-2", top=40, hidden=False),
            CardGeom("e-1-3", top=-10, hidden=False),
            CardGeom("e-1-4", top=90, hidden=False),
        ]

    def test_clears_near_page_top(self):
        self.assertIsNone(pick_current_pos_id(self.cards, limit=self.limit, scroll_y=0))
        self.assertIsNone(pick_current_pos_id(self.cards, limit=self.limit, scroll_y=11.9))

    def test_picks_closest_below_limit(self):
        # e-1-2 (40) and e-1-3 (-10) qualify; prefer larger top → e-1-2
        self.assertEqual(
            pick_current_pos_id(self.cards, limit=self.limit, scroll_y=100),
            "e-1-2",
        )

    def test_long_card_still_above_viewport(self):
        cards = [
            CardGeom("e-2-1", top=-400, hidden=False),
            CardGeom("e-2-2", top=120, hidden=False),
        ]
        self.assertEqual(
            pick_current_pos_id(cards, limit=self.limit, scroll_y=500),
            "e-2-1",
        )

    def test_skips_hidden(self):
        cards = [
            CardGeom("e-1-2", top=40, hidden=True),
            CardGeom("e-1-3", top=-10, hidden=False),
        ]
        self.assertEqual(
            pick_current_pos_id(cards, limit=self.limit, scroll_y=100),
            "e-1-3",
        )

    def test_nothing_qualifies_clears(self):
        cards = [CardGeom("e-1-1", top=200, hidden=False)]
        self.assertIsNone(pick_current_pos_id(cards, limit=self.limit, scroll_y=50))

    def test_skips_empty_id(self):
        cards = [CardGeom("", top=10, hidden=False)]
        self.assertIsNone(pick_current_pos_id(cards, limit=self.limit, scroll_y=50))


class TestResolveRestore(unittest.TestCase):
    def setUp(self):
        self.lookup = {
            "e-1-1": TargetState(exists=True, hidden=False),
            "e-1-2": TargetState(exists=True, hidden=True),
            "e-1-3": TargetState(exists=True, hidden=False, block_hidden=True),
            "e-9-9": TargetState(exists=True, hidden=False),
        }

    def test_hash_wins_when_visible(self):
        self.assertEqual(
            resolve_restore_id("#e-1-1", "e-9-9", self.lookup),
            "e-1-1",
        )

    def test_no_hash_uses_storage(self):
        self.assertEqual(
            resolve_restore_id("", "e-9-9", self.lookup),
            "e-9-9",
        )
        self.assertEqual(
            resolve_restore_id("#", "e-9-9", self.lookup),
            "e-9-9",
        )

    def test_hidden_hash_falls_through_to_storage(self):
        self.assertEqual(
            resolve_restore_id("#e-1-2", "e-9-9", self.lookup),
            "e-9-9",
        )

    def test_block_hidden_hash_falls_through(self):
        self.assertEqual(
            resolve_restore_id("#e-1-3", "e-9-9", self.lookup),
            "e-9-9",
        )

    def test_missing_hash_falls_through(self):
        self.assertEqual(
            resolve_restore_id("#e-missing", "e-9-9", self.lookup),
            "e-9-9",
        )

    def test_hidden_storage_skipped(self):
        self.assertIsNone(resolve_restore_id("", "e-1-2", self.lookup))

    def test_missing_storage_skipped(self):
        self.assertIsNone(resolve_restore_id("", "e-nope", self.lookup))

    def test_parse_hash_id(self):
        self.assertEqual(parse_hash_id("#e-1-1"), "e-1-1")
        self.assertIsNone(parse_hash_id(""))
        self.assertIsNone(parse_hash_id("#"))


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
@pytest.mark.parametrize(("fragment", "expected"), [("e-1-3", "e-1-20"), ("e-1-8", "e-1-8")])
def test_resume_respects_filters_and_clears_only_this_language(index_page, fragment, expected):
    page = index_page
    page.emulate_media(reduced_motion="reduce")
    page.add_init_script("""{
        sessionStorage.setItem('htlb-pos:en', 'e-1-4');
        sessionStorage.setItem('htlb-pos:ru', 'e-1-20');
    }""")
    chapter = "# 1. Test\n" + "\n".join(
        f"### {n}. {'Hidden' if n == 3 else 'Match'}" for n in range(1, 41)
    )
    page.route("**/book/01.md", lambda route: route.fulfill(body=chapter))
    page.route(
        "http://localhost/ru/?q=match",
        lambda route: route.fulfill(path=test_index_browser.ROOT / "site/ru/index.html"),
    )
    page.goto(f"http://localhost/ru/?q=match#{fragment}")
    page.wait_for_function(
        "id => Math.abs(document.getElementById(id)?.getBoundingClientRect().top - 76) <= 1",
        arg=expected,
        timeout=3500,
    )
    assert page.evaluate("history.scrollRestoration") == "manual"
    assert not page.locator("#e-1-3").is_visible()
    page.wait_for_function("id => sessionStorage.getItem('htlb-pos:ru') === id", arg=expected)
    page.click("#menu")
    page.locator("#reset").click()
    page.wait_for_function(
        "!scrollY && !location.hash && sessionStorage.getItem('htlb-pos:ru') === null"
    )
    assert page.evaluate("sessionStorage.getItem('htlb-pos:en')") == "e-1-4"


if __name__ == "__main__":
    unittest.main()
