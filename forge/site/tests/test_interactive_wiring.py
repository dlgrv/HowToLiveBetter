"""Keep the account and voting service wired to the React book on published pages."""

from pathlib import Path

import pytest

from forge.site.tests import test_index_browser

index_page = test_index_browser.index_page

SITE = Path(__file__).resolve().parents[3] / "site"


@pytest.mark.parametrize(("path", "base"), [("index.html", ""), ("en/index.html", "../")])
def test_service_loaded_before_react_book(path, base):
    html = (SITE / path).read_text(encoding="utf-8")
    config = html.index("__HTLB_API__")
    service = html.index(f'src="{base}assets/interactive.js')
    app = html.index('src="/assets/app.min.js')
    assert config < service < app
    assert "window.CARDS" not in html
    assert (SITE / "assets/app.min.js").is_file()


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_votes_follow_sources_and_restore_state_on_rate_limit(index_page):
    page = index_page
    page.set_default_timeout(5000)
    chapter = "# 1. Test\n### 1. Advice\n- Источники: Study <https://example.org/paper>"
    page.route("**/book/01.md", lambda route: route.fulfill(body=chapter))
    page.add_init_script("""{
        localStorage.setItem('htlb_sync_token', 'guest');
        const original = window.fetch;
        window.fetch = async (url, opts) => {
            if (url.includes('/useful?')) return Response.json({items:[{entryId:'1-1',likes:4}]});
            if (url.endsWith('/useful')) return Response.json({}, {status:429});
            return original(url, opts);
        };
    }""")
    page.goto("http://localhost/ru/")
    actions = page.locator("#e-1-1 > details.src + .htlb-actions")
    like = actions.get_by_role("button", name="Нравится", exact=True)
    like.wait_for()
    assert actions.get_by_role("button").count() == 2
    assert actions.get_by_role("button", name="Не нравится", exact=True).is_visible()
    page.wait_for_function("document.querySelector('[data-vote=like]').textContent === '4'")
    like.click()
    toast = page.locator("[data-glass-toast][data-type=warning]")
    toast.wait_for()
    assert "Слишком много оценок" in toast.inner_text()
    assert like.is_enabled()
    assert like.get_attribute("aria-pressed") == "false"
    assert like.text_content() == "4"
    toast.wait_for(state="detached")


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_off_host_book_shows_content_without_account_or_votes(index_page):
    page = index_page
    requests = []
    page.on("request", lambda req: requests.append(req.url))
    page.goto("https://example.org/ru/")
    page.wait_for_selector(".card.in-range", timeout=5000)
    assert page.locator("#account").is_hidden()
    assert not page.locator(".htlb-vote").count()
    assert not any("/api/htlb/" in url for url in requests)
