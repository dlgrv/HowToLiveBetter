from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def index_page(request):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as pw:
        engine = getattr(pw, getattr(request, "param", "webkit"))
        if Path(engine.executable_path).exists():
            browser = engine.launch()
        elif engine == pw.chromium and Path("/Applications/Google Chrome.app").exists():
            browser = engine.launch(channel="chrome")
        else:
            pytest.skip(f"Requires playwright install {engine.name}")
        page = browser.new_page(reduced_motion="no-preference")
        page.route("**/*", lambda route: route.abort())
        page.route("**/ru/", lambda route: route.fulfill(path=ROOT / "site/ru/index.html"))
        page.route(
            "**/interactive.js*",
            lambda route: route.fulfill(path=ROOT / "site/assets/interactive.js"),
        )
        page.route("**/README.ru.md", lambda route: route.fulfill(body="[1](book/01.md)"))
        chapter = next((ROOT / "book/ru").glob("01-*.md"))
        page.route("**/book/01.md", lambda route: route.fulfill(path=chapter))
        yield page
        browser.close()


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
@pytest.mark.parametrize(
    ("theme", "ink"), [("light", "rgb(17, 17, 17)"), ("dark", "rgb(245, 245, 245)")]
)
def test_index_links_use_ink_and_stay_distinct_without_color(index_page, theme, ink):
    page = index_page
    page.emulate_media(color_scheme=theme, reduced_motion="reduce")
    page.route("**/reading.css*", lambda r: r.fulfill(path=ROOT / "site/assets/reading.css"))
    chapter = "# 1. Test\n### 1. Advice\n- Источники: Study <https://example.org/paper>"
    page.route("**/book/01.md", lambda route: route.fulfill(body=chapter))
    page.goto("http://localhost/ru/")
    page.wait_for_selector(".card.in-range")
    chapter_link = page.locator('#f-sec a[href="/ru/chapters/01/"]')
    assert chapter_link.count() == 1
    chapter_link.hover()
    assert chapter_link.evaluate("el => getComputedStyle(el).color") == ink
    page.locator(".src summary").press("Enter")
    for selector in (
        "#fb-star",
        "#fb-dl",
        "#fork-note a",
        ".src a",
        ".foot a",
        "#privacy-link",
    ):
        link = page.locator(selector).first
        assert link.evaluate("a => getComputedStyle(a).color") == ink, selector
        assert link.evaluate("a => getComputedStyle(a).textDecorationLine") == "underline", selector
        link.hover()
        assert link.evaluate("a => getComputedStyle(a).color") == ink, selector
    page.locator("#fb-star").press(
        "Alt+Tab" if page.context.browser.browser_type.name == "webkit" else "Tab"
    )
    focus = page.locator("#fb-dl:focus-visible")
    assert focus.count() == 1
    assert focus.evaluate("a => getComputedStyle(a).outlineStyle") == "solid"
    assert focus.evaluate("a => getComputedStyle(a).outlineColor") == ink


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
@pytest.mark.parametrize("width", [375, 1280])
def test_chapter_link_scrolls_in_place_but_keeps_native_modified_clicks(index_page, width):
    page = index_page
    page.emulate_media(reduced_motion="reduce")
    page.set_viewport_size({"width": width, "height": 760})
    page.goto("http://localhost/ru/")
    page.wait_for_selector("#sec-1")
    if width == 375:
        page.click("#menu")
    link = page.locator('#f-sec a[href="/ru/chapters/01/"]')
    assert link.count() == 1
    assert link.locator("i").text_content() == page.locator("#tot").text_content()
    assert link.get_attribute("aria-pressed") is None
    for modifier in ("ctrlKey", "metaKey", "shiftKey", "altKey"):
        assert link.evaluate(
            """(a, modifier) => {
            let handled;
            document.addEventListener('click', e => {
                handled = e.defaultPrevented;
                e.preventDefault();
            }, {once:true});
            a.dispatchEvent(new MouseEvent('click', {bubbles:true, cancelable:true, [modifier]:true}));
            return !handled;
        }""",
            modifier,
        )
    assert page.evaluate("scrollY") == 0
    link.click()
    assert page.url == "http://localhost/ru/"
    page.wait_for_selector('#f-sec a[aria-current="location"]', state="attached", timeout=2500)
    assert page.locator("#sec-1").bounding_box()["y"] == pytest.approx(
        68 if width == 375 else 76, abs=1
    )
    assert not page.locator("#sidebar.open").count()


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_language_menu_links_keep_search_and_reading_position(index_page):
    page = index_page
    page.route("**/en/**", lambda r: r.fulfill(body="English"))
    page.goto("http://localhost/ru/#e-1-1")
    page.wait_for_selector(".card.in-range")
    page.fill("#q", "test")
    page.wait_for_url("**/?q=test#e-1-1")
    page.locator("#lang summary").press("Enter")
    assert page.locator("#lang a").count() == 7
    assert page.locator('#lang a[aria-current="page"]').get_attribute("hreflang") == "ru"
    page.locator('#lang a[hreflang="en"]').press("Enter")
    page.wait_for_url("http://localhost/en/?q=test#e-1-1", timeout=2500)
    assert page.evaluate("localStorage.getItem('htlb-lang')") == "en"


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_chapters_and_language_menu_are_usable_without_javascript(index_page):
    page = index_page.context.browser.new_page(java_script_enabled=False)
    page.route("**/*", lambda r: r.abort())
    page.route("**/ru/", lambda r: r.fulfill(path=ROOT / "site/ru/index.html"))
    page.route("**/reading.css*", lambda r: r.fulfill(path=ROOT / "site/assets/reading.css"))
    page.route("**/ru/chapters/01/", lambda r: r.fulfill(body="Chapter 1"))
    page.goto("http://localhost/ru/")
    for width in (1280, 375):
        page.set_viewport_size({"width": width, "height": 760})
        assert page.locator("#f-sec a:visible").count() == 35
        assert not page.locator("#q, .chip").first.is_visible()
        assert page.locator("#lang summary").is_visible()
        page.locator("#lang summary").click()
        assert page.locator("#lang a:visible").count() == 7
        page.locator("#lang summary").click()
    page.locator('#f-sec a[href="/ru/chapters/01/"]').click(timeout=2500)
    assert page.url == "http://localhost/ru/chapters/01/"
    page.close()


def test_theme_only_animates_cards_near_the_viewport(index_page):
    page = index_page
    page.goto("http://localhost/ru/")
    page.add_style_tag(content=".card{content-visibility:visible}")
    page.wait_for_selector(".card .htlb-vote", state="attached")
    for near, far in ((0, -1), (-1, 0)):
        page.evaluate("i => window.CARDS.at(i).el.scrollIntoView()", near)
        page.wait_for_function(
            "([a,b]) => window.CARDS.at(a).vis && !window.CARDS.at(b).vis", arg=[near, far]
        )
        visible, distant = page.evaluate(
            """indices => {
                document.querySelector('#theme').click();
                return indices.map(i => window.CARDS.at(i).el.getAnimations({subtree:true})
                    .filter(a => a.transitionProperty === 'color')
                    .map(a => a.effect.getTiming().duration));
            }""",
            [near, far],
        )
        assert 220 in visible
        assert not distant
        page.evaluate("Promise.allSettled(document.getAnimations().map(a => a.finished))")


def test_update_badges_load_without_waiting_for_chapters(index_page):
    page = index_page
    events = []
    feed = {"items": {"1-1": {"changed": "2026-10-25"}}}
    page.route("**/updates.json", lambda route: route.fulfill(json=feed))
    page.on("request", lambda req: events.append(("start", req.url)))
    page.on("requestfinished", lambda req: events.append(("end", req.url)))
    page.goto("http://localhost/ru/")
    page.wait_for_selector("#e-1-1 .updb", state="attached")
    assert events.index(("start", "http://localhost/updates.json")) < events.index(
        ("end", "http://localhost/book/01.md")
    )


def hold_request(page, pattern):
    pending = []

    def hold(route):
        pending.append(route)

    page.route(pattern, hold)
    return pending


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_delayed_votes_do_not_move_restored_advice(index_page):
    page = index_page
    pending = hold_request(page, "**/guest/challenge")
    page.add_init_script("sessionStorage.setItem('htlb-pos:ru', 'e-1-20')")
    with page.expect_request("**/guest/challenge"):
        page.goto("http://localhost/ru/")
    target = page.locator("#e-1-20")
    page.wait_for_function("window.CARDS.some(c => c.vis)")
    before = target.bounding_box()
    pending.pop().abort()
    target.locator(".htlb-votes").wait_for(state="attached", timeout=3000)
    after = target.bounding_box()
    assert before["y"] == pytest.approx(76, abs=1)
    assert after["y"] == pytest.approx(before["y"], abs=1)
    assert after["height"] == pytest.approx(before["height"], abs=1)
    assert page.evaluate("sessionStorage.getItem('htlb-pos:ru')") == "e-1-20"


def test_large_scroll_jumps_save_the_right_card_without_scanning_the_book(index_page):
    page = index_page
    page.goto("http://localhost/ru/")
    page.add_style_tag(content=".card{content-visibility:visible}")
    page.wait_for_selector(".htlb-vote", state="attached")
    page.evaluate("""() => {
        const rect = Element.prototype.getBoundingClientRect;
        Element.prototype.getBoundingClientRect = function() {
            if (this.matches('.card')) window.reads++;
            return rect.call(this);
        };
    }""")
    for advice in ("e-1-40", "e-1-2", "e-1-35"):
        page.evaluate(
            "id => { window.reads = 0; document.getElementById(id).scrollIntoView(); }", advice
        )
        page.wait_for_function("id => sessionStorage.getItem('htlb-pos:ru') === id", arg=advice)
        assert page.evaluate("window.reads") < 20
        page.wait_for_selector(f"#{advice} .htlb-votes", state="attached")
        assert page.locator(f"#{advice} .htlb-vote").count() == 2


def test_votes_load_for_nearby_cards_only(index_page):
    page = index_page
    page.goto("http://localhost/ru/")
    page.wait_for_selector("#e-1-1 .htlb-vote", state="attached")
    assert page.locator("#e-1-40 .htlb-vote").count() == 0
    page.evaluate("document.querySelector('#e-1-40').scrollIntoView()")
    page.wait_for_selector("#e-1-40 .htlb-vote", state="attached", timeout=3000)
    assert page.locator(".htlb-votes").count() < 15


def test_glossary_matches_whole_latin_terms_and_skips_links(index_page):
    page = index_page
    title = "HR xHR HR2 HR. 1HR HR HR 体重 [HR](https://example.org/HR)"
    chapter = f"# 1. Test\n### 1. {title}"
    readme = (
        "[1](book/01.md)\n## Как читать цифры\n| HR | Hazard ratio |\n| 体重 | Weight |\n## End"
    )
    page.route("**/book/01.md", lambda route: route.fulfill(body=chapter))
    page.route("**/README.ru.md", lambda route: route.fulfill(body=readme))
    page.goto("http://localhost/ru/")
    page.wait_for_selector(".card.in-range")
    assert page.locator(".card abbr.term").all_text_contents() == ["HR"] * 4 + ["体重"]
    assert page.locator(".card .t a").inner_text() == "HR"
    assert not page.locator(".card .t a abbr").count()
    page.fill("#q", "hr")
    page.wait_for_selector(".card .t mark")
    assert page.locator(".card mark abbr.term").count() == 4


def test_sources_render_on_disclosure_and_source_only_search(index_page):
    page = index_page
    chapter = "# 1. Test\n### 1. Advice\n- Источники: Study <https://example.org/paper>"
    page.route("**/book/01.md", lambda route: route.fulfill(body=chapter))
    page.goto("http://localhost/ru/")
    page.wait_for_selector(".card.in-range")
    assert page.locator(".src li").count() == 0
    summary = page.locator(".src summary")
    assert "(1)" in summary.inner_text()
    summary.press("Enter")
    page.wait_for_selector(".src[open] a")
    assert page.locator(".src a").get_attribute("href") == "https://example.org/paper"
    summary.press("Enter")
    page.wait_for_selector(".src:not([open])")
    page.fill("#q", "study")
    page.wait_for_selector(".src[open] mark")
    assert page.locator(".src mark").inner_text() == "Study"
    assert page.locator(".src li").count() == 1
    page.fill("#q", "")
    page.wait_for_selector(".src:not([open])")
    summary.press("Enter")
    page.wait_for_selector(".src[open] a")
    assert not page.locator(".src mark").count()
    link = page.locator(".src a").element_handle()
    page.fill("#q", "advice")
    page.wait_for_selector(".card .t mark")
    assert link.evaluate("a => a.isConnected && a.closest('details').open")
    summary.press("Enter")
    page.wait_for_selector(".src:not([open])")
    summary.press("Enter")
    assert link.evaluate("a => a.isConnected && a.closest('details').open")


def test_source_match_opens_without_prior_disclosure(index_page):
    page = index_page
    page.emulate_media(reduced_motion="reduce")
    chapter = "# 1. Test\n### 1. Advice\n- Источники: Study <https://example.org/paper>"
    page.route("**/book/01.md", lambda route: route.fulfill(body=chapter))
    page.goto("http://localhost/ru/")
    page.fill("#q", "study")
    page.wait_for_selector(".src[open] mark")
    assert page.locator(".src li").count() == 1
    page.fill("#q", "")
    page.wait_for_selector(".src:not([open])")
    page.locator(".src summary").click()
    assert not page.locator(".src mark").count()


def test_late_tallies_do_not_overwrite_a_vote_or_a_new_session(index_page):
    page = index_page
    page.add_init_script("""{
        const original = window.fetch;
        localStorage.setItem('htlb_auth_token', 'reader');
        localStorage.setItem('htlb_sync_token', 'guest');
        window.delayed = [];
        window.fetch = async (url, opts) => {
            if (url.endsWith('/auth-refresh')) return Response.json({record:{name:'Reader'}});
            if (url.endsWith('/guest/session')) return Response.json({token:'new-guest'});
            if (url.endsWith('/useful')) return Response.json({vote:'like', likes:5});
            if (!url.includes('/useful?')) return original(url, opts);
            const ids = new URL(url).searchParams.get('entryIds').split(',');
            if (opts.headers.Authorization) {
                await new Promise(resolve => delayed.push(resolve));
                return Response.json({items:ids.map(entryId => ({entryId,likes:4}))});
            }
            return Response.json({items:ids.map(entryId => ({entryId,likes:7}))});
        };
    }""")
    page.goto("http://localhost/ru/")
    page.wait_for_function("window.delayed?.length")
    like = page.locator("#e-1-1 [data-vote=like]")
    like.click()
    page.wait_for_selector("#e-1-1 [data-vote=like]:enabled[aria-pressed=true]")
    page.evaluate("delayed.splice(0).forEach(resolve => resolve())")
    assert like.text_content() == "5"
    page.evaluate("document.querySelector('#e-1-40').scrollIntoView()")
    page.wait_for_function("window.delayed.length && document.querySelector('#e-1-40 .htlb-vote')")
    page.evaluate("window.HTLBInteractive.logout()")
    page.wait_for_function("document.querySelector('#e-1-40 .htlb-vote').textContent === '7'")
    page.evaluate("delayed.splice(0).forEach(resolve => resolve())")
    assert page.locator("#e-1-40 [data-vote=like]").text_content() == "7"
    assert like.get_attribute("aria-pressed") == "false"


def test_signed_in_reader_needs_no_guest_session(index_page):
    page = index_page
    page.add_init_script("localStorage.setItem('htlb_auth_token', 'reader')")
    requests = []
    page.on("request", lambda req: requests.append(req.url))
    page.route("**/auth-refresh", lambda route: route.fulfill(json={"record": {"name": "Reader"}}))
    page.goto("http://localhost/ru/")
    page.wait_for_selector("#account[data-signed-in='1'] .account-note", state="attached")
    page.wait_for_selector(".htlb-votes", state="attached")
    assert sum(url.endswith("/auth-refresh") for url in requests) == 1
    assert not any("/guest/" in url for url in requests)


def test_failed_session_can_retry_on_first_vote(index_page):
    page = index_page
    page.add_init_script("""{
        const original = window.fetch;
        window.sessions = 0;
        window.fetch = async (url, opts) => {
            if (url.endsWith('/guest/challenge')) return Response.json({});
            if (url.endsWith('/guest/session')) {
                if (++sessions === 1) throw new Error('offline');
                return Response.json({token:'new-guest'});
            }
            if (url.endsWith('/useful') && opts.headers['X-HTLB-Sync'] === 'new-guest') {
                return Response.json({vote:'like',likes:3});
            }
            return original(url, opts);
        };
    }""")
    page.goto("http://localhost/ru/")
    like = page.locator("#e-1-1 [data-vote=like]")
    like.click()
    page.wait_for_selector("#e-1-1 [data-vote=like]:enabled")
    assert page.evaluate("sessions") == 2
    assert like.text_content() == "3"


def test_chapter_spy_skips_hidden_sections_and_limits_layout_reads(index_page):
    page = index_page
    page.emulate_media(reduced_motion="reduce")
    chapter = "\n".join(
        f"# {n}. Test\n### 1. {'Match' if n % 2 else 'Other'}" for n in range(1, 65)
    )
    page.route("**/book/01.md", lambda route: route.fulfill(body=chapter))
    page.goto("http://localhost/ru/")
    page.add_style_tag(content=".card{content-visibility:visible}")
    page.wait_for_selector(".card.in-range")
    page.fill("#q", "match")
    page.wait_for_function("document.getElementById('cnt').textContent === '32'")
    page.evaluate("""() => {
        const rect = Element.prototype.getBoundingClientRect;
        window.reads = 0;
        Element.prototype.getBoundingClientRect = function() {
            if (this.matches('.sec-block, .card')) window.reads++;
            return rect.call(this);
        };
        document.getElementById('e-49-1').scrollIntoView();
    }""")
    page.wait_for_function("sessionStorage.getItem('htlb-pos:ru') === 'e-49-1'")
    assert page.locator("#f-sec [aria-current]").get_attribute("data-v") == "49"
    assert page.evaluate("window.reads") < 20


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_restore_yields_to_manual_scroll(index_page):
    page = index_page
    page.add_init_script("""addEventListener('htlb:ready', () => {
        scrollBy(0, 160);
        window.readerTop = document.getElementById('e-1-20').getBoundingClientRect().top;
    })""")
    page.goto("http://localhost/ru/#e-1-20")
    page.wait_for_selector(".card.in-range")
    page.evaluate("new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
    top = page.evaluate("readerTop")
    assert top == pytest.approx(76 - 160, abs=1)
    assert page.locator("#e-1-20").bounding_box()["y"] == pytest.approx(top, abs=1)


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_loading_crossfades_book_and_contents_without_moving_counts(index_page):
    page = index_page
    pending = hold_request(page, "**/README.ru.md")
    page.add_init_script("""addEventListener('htlb:ready', () => {
        window.fades = ['list','f-sec','skel','skel-nav'].map(id => {
            const animation = document.getElementById(id)?.getAnimations().find(a =>
                a.effect.getKeyframes().some(frame => frame.opacity != null));
            if (!animation) return null;
            const frames = animation.effect.getKeyframes();
            return [animation.effect.getTiming().duration, +frames[0].opacity, +frames.at(-1).opacity,
                frames.some(f => f.transform || f.translate || f.filter)];
        });
    })""")
    page.goto("http://localhost/ru/")
    page.wait_for_function(
        """['skel','skel-nav'].every(id => {
        const el = document.getElementById(id);
        return el.childElementCount && +getComputedStyle(el).opacity === 1;
    })""",
        timeout=3000,
    )
    before = page.locator("#tot").bounding_box()
    pending.pop().fulfill(body="[1](book/01.md)")
    page.wait_for_function("window.fades")
    assert page.evaluate("fades") == [[180, 0, 1, False]] * 2 + [[180, 1, 0, False]] * 2
    page.wait_for_selector("#skel, #skel-nav", state="detached", timeout=3000)
    assert not page.locator("[aria-busy=true]").count()
    after = page.locator("#tot").bounding_box()
    assert after["x"] == pytest.approx(before["x"], abs=0.5)
    assert after["width"] == pytest.approx(before["width"], abs=0.5)


def test_fast_load_skips_skeleton_and_reduced_motion_skips_fades(index_page):
    page = index_page
    page.emulate_media(reduced_motion="reduce")
    page.add_init_script("""document.addEventListener('DOMContentLoaded', () => {
        window.bars = document.querySelectorAll('#skel .skel-bar,#skel-nav .skel-bar').length;
    });
    addEventListener('htlb:ready', () => {
        window.effects = document.getAnimations().length;
    })""")
    page.goto("http://localhost/ru/")
    page.wait_for_selector(".card.in-range")
    assert page.evaluate("bars") == 0
    assert page.evaluate("effects") == 0
    assert not page.locator(".skel-bar").count()


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
@pytest.mark.parametrize(("width", "destination"), [(375, ""), (1280, "#e-1-20")])
def test_resume_keeps_the_page_and_loading_bars_in_place(index_page, width, destination):
    page = index_page
    page.set_viewport_size({"width": width, "height": 844})
    if not destination:
        page.add_init_script("sessionStorage.setItem('htlb-pos:ru', 'e-1-20')")
    page.add_init_script("""addEventListener('htlb:ready', () => {
        window.barTop = document.querySelector('#skel .skel-bar').getBoundingClientRect().top;
    })""")
    pending = hold_request(page, "**/README.ru.md")
    page.goto("http://localhost/ru/" + destination)
    slot = page.locator(".doc .load-slot")
    start = slot.bounding_box()["y"]
    bar = page.wait_for_selector("#skel .skel-bar").bounding_box()["y"]
    assert 56 <= bar < 160
    assert not page.locator(".doc-head").is_visible()
    pending.pop().fulfill(body="[1](book/01.md)")
    page.wait_for_selector("#skel", state="detached")
    assert slot.evaluate("el => el.getBoundingClientRect().top + scrollY") == pytest.approx(
        start, abs=1
    )
    assert page.evaluate("barTop") == pytest.approx(bar, abs=1)
    assert page.locator("#e-1-20").bounding_box()["y"] == pytest.approx(
        68 if width == 375 else 76, abs=1
    )


@pytest.mark.parametrize("destination", ["#e-1-20", ""])
def test_resume_skips_the_intro_and_recovers_on_network_error(index_page, destination):
    page = index_page
    if not destination:
        page.add_init_script("sessionStorage.setItem('htlb-pos:ru', 'e-1-20')")
    pending = hold_request(page, "**/README.ru.md")
    page.goto("http://localhost/ru/" + destination)
    assert not page.locator(".doc-head").is_visible()
    assert page.locator(".nav").is_visible()
    pending.pop().abort()
    page.wait_for_selector("#status:not([hidden])")
    assert page.locator(".doc-head").is_visible()
    assert not page.locator("[aria-busy=true],.skel-bar").count()


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_advice_links_align_and_highlight_only_the_destination(index_page):
    page = index_page
    page.add_init_script("""window.targets = [];
        document.addEventListener('animationstart', e => {
            if (e.target.matches('.card-h')) targets.push(e.target.parentElement.id);
        });""")
    page.goto("http://localhost/ru/#e-1-20")
    for number in (20, 40):
        if number == 40:
            page.evaluate("location.hash='e-1-40'")
        page.wait_for_selector(f"#e-1-{number}.in-range", timeout=2500)
        page.evaluate(
            "new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))"
        )
        assert page.locator(f"#e-1-{number}").bounding_box()["y"] == pytest.approx(76, abs=1)
    assert page.evaluate("targets") == ["e-1-20", "e-1-40"]
    page.emulate_media(reduced_motion="reduce")
    link = page.locator("#e-1-41 .anchor")
    link.press("Enter")
    page.wait_for_url("**/#e-1-41")
    page.wait_for_function("!viewAnchor")
    assert page.locator("#e-1-41").bounding_box()["y"] == pytest.approx(76, abs=1)
    assert page.evaluate("targets") == ["e-1-20", "e-1-40"]


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
@pytest.mark.parametrize("motion", ["no-preference", "reduce"])
def test_search_and_votes_give_optional_feedback_without_shifting_text(index_page, motion):
    page = index_page
    page.emulate_media(reduced_motion=motion)
    chapter = "# 1. Test\n### 1. Advice\n### 2. Other"
    page.route("**/book/01.md", lambda route: route.fulfill(body=chapter))
    page.add_init_script("""window.effects = {};
        document.addEventListener('animationstart', e => {
            const label = ['mark','#empty','#cnt','.htlb-actions'].find(s => e.target.closest(s));
            if (!label) return;
            const effect = e.target.getAnimations().find(a => a.animationName === e.animationName)?.effect;
            if (effect) effects[label] = [effect.getTiming().duration,
                effect.getKeyframes().some(f => f.transform || f.translate || f.scale || f.filter),
                effect.getKeyframes().some(f => f.backgroundColor != null && f.opacity == null)];
        });""")
    page.goto("http://localhost/ru/")
    page.wait_for_selector("#e-1-1 .htlb-vote")
    pos = page.locator("#tot").bounding_box()["x"]
    heading = page.locator("#e-1-1 .t")
    before = heading.bounding_box()
    page.fill("#q", "advice")
    page.wait_for_selector(".card mark")
    assert page.locator("#cnt").inner_text() == "1"
    assert page.locator("#tot").bounding_box()["x"] == pos
    page.evaluate("Promise.allSettled(document.getAnimations().map(a => a.finished))")
    assert heading.bounding_box() == before
    assert page.locator("mark").evaluate("""el => {
        const style = getComputedStyle(el);
        const [r,g,b,alpha] = style.backgroundColor.match(/[0-9.]+/g).map(Number);
        return r > 200 && g > 150 && b < 100 && alpha > 0 && alpha < 0.5 &&
            style.color === getComputedStyle(el.parentElement).color && style.opacity === '1';
    }""")
    page.fill("#q", "missing")
    page.wait_for_selector("#empty")
    assert page.locator("#cnt").inner_text() == "0"
    page.evaluate("Promise.allSettled(document.getAnimations().map(a => a.finished))")
    expected = {
        "mark": [140, False, True],
        "#empty": [180, False, False],
        "#cnt": [140, False, False],
        ".htlb-actions": [160, False, False],
    }
    assert page.evaluate("effects") == (expected if motion == "no-preference" else {})


@pytest.fixture
def account_page(index_page):
    page = index_page
    page.set_default_timeout(3500)
    page.route(
        "http://localhost/login/**", lambda r: r.fulfill(path=ROOT / "site/login/index.html")
    )
    page.route(
        "http://localhost/useful/**", lambda r: r.fulfill(path=ROOT / "site/useful/index.html")
    )
    page.route("**/v2.css*", lambda r: r.fulfill(path=ROOT / "forge/v2.css"))
    page.route("**/account.css*", lambda r: r.fulfill(path=ROOT / "site/assets/account.css"))
    page.add_init_script("""{
        const fetchFile = window.fetch;
        window.fetch = async (url, opts) => {
            if (url.endsWith('/auth-refresh') && !window.delayProfile) return Response.json({record:{name:'Lee Kim'}});
            if (url.endsWith('/dev/status')) return Response.json({enabled:true});
            if (url.endsWith('/guest/session')) return Response.json({token:'guest'});
            if (url.endsWith('/merge')) return Response.json({});
            return fetchFile(url, opts);
        };
        window.open = () => ({close(){}});
        window.PocketBase = class {
            collection() { return this; }
            authWithOAuth2(opts) {
                opts.urlCallback('about:blank');
                return new Promise((resolve, reject) => {
                    this.reject = reject;
                    window.finish = () => resolve({token:'reader'});
                });
            }
            cancelRequest() { this.reject(new Error('cancelled')); }
        };
    }""")
    return page


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_login_preserves_the_book_and_keeps_controls_still_on_error(account_page):
    page = account_page
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.set_viewport_size({"width": 375, "height": 700})
    page.add_init_script("localStorage.setItem('htlb-lang', 'en')")
    page.goto("http://localhost/login/?next=http%3A%2F%2Flocalhost%2Fru%2F%3Fq%3Dtest%23e-1-2")
    page.evaluate("window.open = () => null")
    assert page.locator("html").get_attribute("lang") == "ru"
    assert (
        page.locator("#login-back").evaluate("a => a.href") == "http://localhost/ru/?q=test#e-1-2"
    )
    page.wait_for_selector("#login-dev")
    button = page.locator("#login-google")
    page.evaluate("Promise.allSettled(document.getAnimations().map(a => a.finished))")
    before = button.bounding_box()
    assert before["height"] >= 48
    button.press("Enter")
    page.wait_for_selector("#login-status[data-tone=error]")
    assert button.bounding_box()["y"] == before["y"]
    assert button.is_enabled()
    assert not errors
    page.goto("http://localhost/login/?next=https://example.org/ru/")
    assert page.locator("#login-back").evaluate("a => a.href") == "http://localhost/en/"


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
@pytest.mark.parametrize("motion", ["no-preference", "reduce"])
def test_login_busy_cancel_retry_and_return(account_page, motion):
    page = account_page
    page.emulate_media(reduced_motion=motion, color_scheme="dark")
    page.add_init_script("""window.motion = [];
        document.addEventListener('animationstart', e => motion.push(e.animationName));""")
    page.goto("http://localhost/login/?lang=ru&next=/ru/%23e-1-2")
    page.wait_for_selector("#login-dev")
    button = page.locator("#login-google")
    button.click()
    assert button.get_attribute("aria-busy") == "true"
    assert page.locator(".login-actions button:disabled").count() == 3
    assert page.locator("#login-status").is_visible()
    assert bool(page.evaluate("motion.length")) == (motion == "no-preference")
    assert bool(page.evaluate("document.getAnimations().length")) == (motion == "no-preference")
    page.click("#login-cancel")
    page.wait_for_selector("#login-google:enabled")
    assert not page.locator("#login-status").inner_text()
    page.click("#login-github")
    page.evaluate("finish()")
    page.wait_for_url("http://localhost/ru/#e-1-2")
    page.wait_for_selector("#account[data-signed-in='1']")


def test_login_from_private_list_keeps_its_language_and_a_public_way_back(account_page):
    page = account_page
    page.goto("http://localhost/useful/?lang=ar")
    page.wait_for_url("http://localhost/login/**")
    assert page.locator("html").get_attribute("dir") == "rtl"
    assert page.locator("#login-back").evaluate("a => a.href") == "http://localhost/ar/"
    assert page.locator("#privacy-link").evaluate("a => a.search") == "?lang=ar"


def test_guest_can_open_account_while_session_is_pending(account_page):
    page = account_page
    pending = hold_request(page, "**/guest/challenge")
    with page.expect_request("**/guest/challenge"):
        page.goto("http://localhost/ru/")
    page.click("#account-btn")
    page.wait_for_selector("#account-menu button")
    page.keyboard.press("Escape")
    page.wait_for_selector("#account[open]", state="detached")
    assert page.evaluate("document.activeElement.id") == "account-btn"
    page.click("#account-btn")
    page.locator(".doc-head h1").click(position={"x": 2, "y": 2})
    page.wait_for_selector("#account[open]", state="detached")
    pending.pop().abort()


def test_account_logout_while_profile_is_loading_does_not_sign_back_in(account_page):
    page = account_page
    page.add_init_script("""{
        window.delayProfile = true;
        localStorage.setItem('htlb_auth_token', 'reader');
        localStorage.setItem('htlb_auth_user', JSON.stringify({name:'Cached Reader'}));
        localStorage.setItem('pocketbase_auth', JSON.stringify({token:'reader'}));
    }""")
    pending = hold_request(page, "**/auth-refresh")
    with page.expect_request("**/auth-refresh"):
        page.goto("http://localhost/ru/")
    page.click("#account-btn")
    assert page.locator("#htlb-account-who").inner_text() == "Cached Reader"
    page.locator("#account-menu button").last.click()
    pending.pop().fulfill(json={"token": "late", "record": {"name": "Late"}})
    page.wait_for_selector(".htlb-vote", state="attached")
    assert page.locator("#account").get_attribute("data-signed-in") == "0"
    assert not page.evaluate("localStorage.htlb_auth_token || localStorage.pocketbase_auth")


@pytest.mark.parametrize("lang", ["pt", "zh"])
def test_account_ratings_uses_book_locale_not_regional_html_tag(account_page, lang):
    page = account_page
    page.route(
        f"http://localhost/{lang}/", lambda r: r.fulfill(path=ROOT / f"site/{lang}/index.html")
    )
    page.goto(f"http://localhost/{lang}/")
    assert page.evaluate("HTLBInteractive.usefulHref()") == f"../useful/?lang={lang}"


def test_account_menu_logout_and_ratings_language(account_page):
    page = account_page
    page.add_init_script("localStorage.setItem('htlb_auth_token','reader')")
    page.goto("http://localhost/ru/")
    page.click("#account-btn")
    page.wait_for_selector("#htlb-account-who")
    assert page.locator("#htlb-account-who").text_content() == "Lee Kim"
    assert page.locator("#account-menu button").first.inner_text() == "Мои оценки"
    assert page.evaluate("HTLBInteractive.usefulHref().endsWith('useful/?lang=ru')")
    page.locator("#account-menu button").last.press("Enter")
    page.wait_for_selector("#account[data-signed-in='0']:not([open])")
    assert page.evaluate("document.activeElement.id") == "account-btn"
    assert not page.locator("#htlb-account-who").count()


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_ratings_loading_error_retry_and_vote_labels(account_page):
    page = account_page
    page.add_init_script("localStorage.setItem('htlb_auth_token','reader')")
    page.route("**/README.ru.md", lambda r: r.fulfill(body="[1](book/ru/01-test.md)"))
    chapter = "# 1. Chapter\n### 1. First\n### 2. Second"
    page.route("**/01-test.md", lambda r: r.fulfill(body=chapter))
    pending = hold_request(page, "**/useful/mine")
    with page.expect_request("**/useful/mine"):
        page.goto("http://localhost/useful/?lang=ru")
    assert page.locator("#useful-list").get_attribute("aria-busy") == "true"
    top = page.locator("h1").bounding_box()["y"]
    pending.pop().fulfill(status=503, json={})
    page.wait_for_selector("#useful-retry")
    items = [{"entryId": "1-1", "vote": "dislike"}, {"entryId": "1-2", "vote": "like"}]
    page.route("**/useful/mine", lambda r: r.fulfill(json={"items": items}), times=1)
    page.click("#useful-retry")
    page.wait_for_selector(".useful-list a")
    assert page.locator(".useful-list a").all_inner_texts() == ["First", "Second"]
    assert page.locator(".useful-mark").first.get_attribute("aria-label") == "Не нравится"
    assert page.locator(".useful-list a").first.get_attribute("href") == "../ru/#e-1-1"
    assert not page.locator("[aria-busy=true],#useful-retry:visible").count()
    assert page.locator("h1").bounding_box()["y"] == top
    page.get_by_role("button", name="Не нравится", exact=True).click()
    assert page.locator(".useful-list a:visible").all_inner_texts() == ["First"]
    page.get_by_role("button", name="Нравится", exact=True).press("Enter")
    assert page.locator(".useful-list a:visible").all_inner_texts() == ["Second"]
    assert not pending
    page.route("**/useful/mine", lambda r: r.fulfill(json={"items": []}))
    page.reload()
    page.wait_for_selector("#useful-empty")
    assert not page.locator("#useful-list").is_visible()
    assert page.locator("#useful-back").is_visible()
