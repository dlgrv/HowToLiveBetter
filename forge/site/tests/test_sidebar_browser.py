"""Chapter summaries and filter combinations on the shipped index."""

import pytest

from forge.site.tests import test_index_browser

index_page = test_index_browser.index_page


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_chapter_summary_follows_hover_and_keyboard_focus(index_page):
    page = index_page
    page.emulate_media(reduced_motion="reduce")
    chapter = "# 1. Chapter\n" + "word " * 70 + "\n### 1. Advice"
    page.route("**/book/01.md", lambda route: route.fulfill(body=chapter))
    page.goto("http://localhost/ru/")
    page.wait_for_selector("#sec-1")
    page.click("#menu")
    link = page.locator('#f-sec a[data-v="1"]')
    tip = page.locator("#pop.sec-tip")
    link.hover(position={"x": 50, "y": 10})
    tip.wait_for(state="visible", timeout=2500)
    assert tip.locator("b").text_content() == "1. Chapter"
    assert tip.locator("span").text_content() == ("word " * 44).rstrip() + "…"
    assert tip.bounding_box()["x"] == pytest.approx(link.bounding_box()["x"] + 64, abs=1)
    assert link.get_attribute("aria-describedby") == "pop"
    page.mouse.move(800, 300)
    tip.wait_for(state="hidden", timeout=2500)
    assert link.get_attribute("aria-describedby") is None
    link.focus()
    tip.wait_for(state="visible", timeout=2500)
    assert link.get_attribute("aria-describedby") == "pop"
    page.locator("#q").focus()
    tip.wait_for(state="hidden", timeout=2500)
    assert link.get_attribute("aria-describedby") is None


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_freshness_select_changes_period_and_filter_results(index_page, theme):
    page = index_page
    page.emulate_media(color_scheme=theme, reduced_motion="reduce")
    page.add_init_script("Date.now = () => Date.parse('2026-10-26')")
    chapter = "# 1. Chapter\n### 1. First\n### 2. Second\n### 3. Third"
    feed = {"items": {"1-1": {"added": "2026-10-22"}, "1-2": {"added": "2026-10-10"}}}
    page.route("**/book/01.md", lambda route: route.fulfill(body=chapter))
    page.route("**/updates.json", lambda route: route.fulfill(json=feed))
    page.goto("http://localhost/ru/")
    page.wait_for_selector("#sec-1")
    page.click("#menu")
    trigger = page.get_by_role("combobox", name="Окно в днях")
    assert trigger.inner_text() == "30"
    trigger.click()
    options = page.get_by_role("listbox", name="Окно в днях")
    options.wait_for()
    assert options.get_by_role("option").all_text_contents() == ["7", "30", "90"]
    assert options.get_by_role("option", selected=True).inner_text() == "30"
    assert options.evaluate("el => getComputedStyle(el).color") == (
        "rgb(245, 245, 245)" if theme == "dark" else "rgb(17, 17, 17)"
    )
    options.get_by_role("option", name="7").click()
    assert trigger.inner_text() == "7"
    assert page.url == "http://localhost/ru/"
    page.locator("#f-upd-added").get_by_role("checkbox").check()
    page.wait_for_url("**/?upd=added&days=7")
    assert page.locator("#cnt").inner_text() == "1"
    trigger.press("Enter")
    options.wait_for()
    page.keyboard.press("End")
    page.keyboard.press("Enter")
    page.wait_for_url("**/?upd=added&days=90")
    assert trigger.inner_text() == "90"
    assert page.locator("#cnt").inner_text() == "2"
    assert trigger.evaluate("el => document.activeElement === el")
    page.click("#reset")
    page.wait_for_url("http://localhost/ru/")
    assert page.locator("#cnt").inner_text() == "3"
    assert trigger.inner_text() == "90"


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_filters_combine_survive_chapter_navigation_and_reset(index_page):
    page = index_page
    page.emulate_media(reduced_motion="reduce")
    chapter = """# 1. Chapter
### 1. First
<!-- 成本标签: 钱=0 -->
- Уровень доказательности: A
### 2. Second
<!-- 成本标签: 钱=多 -->
- Уровень доказательности: A
### 3. Third
<!-- 成本标签: 钱=0 -->
- Уровень доказательности: B
- Примечания: Спорно
"""
    page.route("**/book/01.md", lambda route: route.fulfill(body=chapter))
    page.goto("http://localhost/ru/")
    page.wait_for_selector("#sec-1")
    page.click("#menu")
    grade = page.locator('[data-dim="grade"]')
    grade_a = grade.get_by_role("checkbox", name="Уровень A")
    grade_b = grade.get_by_role("checkbox", name="Уровень B")
    free = page.locator('[data-dim="money"]').get_by_role("checkbox", name="Бесплатно")
    grade_a.check()
    page.wait_for_url("**/?grade=A", timeout=2500)
    assert page.locator("#cnt").text_content() == "2"
    page.locator('[data-dim="money"] [data-v="0"] label').click()
    page.wait_for_url("**/?grade=A&money=0", timeout=2500)
    assert free.is_checked()
    assert page.locator("#cnt").text_content() == "1"
    grade_b.press("Space")
    page.wait_for_url("**/?grade=A%2CB&money=0", timeout=2500)
    assert grade_a.is_checked()
    assert grade_b.is_checked()
    assert grade_b.evaluate("el => document.activeElement === el")
    assert page.locator("#cnt").text_content() == "2"
    dispute = page.locator("#f-dispute").get_by_role("checkbox", name="только спорные")
    field = page.locator('input[type=checkbox][name="f-dispute"]')
    dispute.check()
    assert field.is_checked()
    page.wait_for_url("**/?grade=A%2CB&money=0&dispute=1", timeout=2500)
    page.locator('#f-sec a[data-v="1"]').click()
    assert page.url == "http://localhost/ru/?grade=A%2CB&money=0&dispute=1#sec-1"
    assert page.locator("#cnt").text_content() == "1"
    assert page.locator("#e-1-3").is_visible()
    page.locator("#reset").click()
    page.wait_for_url("http://localhost/ru/", timeout=2500)
    assert page.locator("#cnt").text_content() == "3"
    assert not dispute.is_checked()
    assert not field.is_checked()
    assert not page.locator("[data-dim]").get_by_role("checkbox", checked=True).count()
    assert not page.locator('[data-dim] input[type="checkbox"]:checked').count()
