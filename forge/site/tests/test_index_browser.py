from pathlib import Path
from urllib.parse import unquote

import pytest

ROOT = Path(__file__).resolve().parents[3]


@pytest.fixture
def index_page(request):
    playwright = pytest.importorskip("playwright.sync_api")
    with playwright.sync_playwright() as pw:
        engine = getattr(pw, getattr(request, "param", "chromium"))
        if Path(engine.executable_path).exists():
            browser = engine.launch()
        elif engine == pw.chromium and Path("/Applications/Google Chrome.app").exists():
            browser = engine.launch(channel="chrome")
        else:
            pytest.skip(f"Requires playwright install {engine.name}")
        page = browser.new_page(reduced_motion="no-preference")
        page.route("**/*", lambda route: route.abort())
        page.route("**/ru/", lambda route: route.fulfill(path=ROOT / "site/ru/index.html"))
        # Keep normal CSS motion enabled, but avoid starting a GPU in each functional test.
        if "graphics" not in request.fixturenames:
            page.add_init_script("window.WebGL2RenderingContext = undefined")
        page.set_default_timeout(6000)
        for name in (
            "interactive.js",
            "app.min.js",
            "ui-v8/controls.css",
            "ui-v8/glass-layer.js",
        ):
            page.route(
                f"**/assets/{name}*",
                lambda route, _request, asset=name: route.fulfill(
                    path=ROOT / "site/assets" / asset
                ),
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
    chapter = "# 1. Test\n### 1. Advice\n- Источники: Study <https://example.org/paper>"
    page.route("**/book/01.md", lambda route: route.fulfill(body=chapter))
    page.goto("http://localhost/ru/")
    page.wait_for_selector(".card.in-range")
    page.click("#menu")
    chapter_link = page.locator('#f-sec a[href="/ru/#sec-1"]')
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
    assert page.locator("#menu").get_attribute("aria-expanded") == "false"
    assert page.locator("#sidebar").evaluate("el => el.inert")
    page.click("#menu")
    link = page.locator('#f-sec a[href="/ru/#sec-1"]')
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
    assert page.url == "http://localhost/ru/#sec-1"
    page.wait_for_selector('#f-sec a[aria-current="location"]', state="attached", timeout=2500)
    assert page.locator("#sec-1").bounding_box()["y"] == pytest.approx(
        68 if width == 375 else 76, abs=1
    )
    assert not page.locator("#sidebar.open").count()


def test_section_link_opens_a_filtered_out_section_and_survives_reload(index_page):
    page = index_page
    page.emulate_media(reduced_motion="reduce")
    page.goto("http://localhost/ru/")
    page.wait_for_selector("section#sec-1")
    page.fill("#q", "nonexistentfilterterm")
    page.wait_for_selector("#empty")
    page.click("#menu")
    page.locator('#f-sec a[href="/ru/#sec-1"]').click()
    page.wait_for_url("http://localhost/ru/#sec-1")
    assert page.locator("#q").input_value() == ""
    assert page.locator("section#sec-1").is_visible()
    page.reload()
    page.wait_for_function(
        "Math.abs(document.querySelector('section#sec-1')?.getBoundingClientRect().top - 76) <= 1"
    )


def route_selector(page):
    page.route("http://localhost/", lambda r: r.fulfill(path=ROOT / "site/index.html"))
    page.route("http://localhost/\\?*", lambda r: r.fulfill(path=ROOT / "site/index.html"))
    page.route("**/assets/v2.css", lambda r: r.fulfill(path=ROOT / "site/assets/v2.css"))


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
@pytest.mark.parametrize("javascript", [True, False])
def test_selector_offers_all_languages_regardless_of_browser_locale(index_page, javascript):
    page = index_page.context.browser.new_page(java_script_enabled=javascript, locale="ru-RU")
    page.set_default_timeout(6000)
    page.route("**/*", lambda r: r.abort())
    route_selector(page)
    page.route("**/ru/", lambda r: r.fulfill(path=ROOT / "site/ru/index.html"))
    page.goto("http://localhost/")
    for width in (375, 1280):
        page.set_viewport_size({"width": width, "height": 760})
        assert page.locator("nav a:visible").count() == 7
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.locator('nav a[hreflang="ru"]').click()
    page.wait_for_url("http://localhost/ru/")
    assert page.locator("#f-sec a").count() == 35
    if javascript:
        assert page.evaluate("localStorage.getItem('htlb-lang')") == "ru"
        page.goto("http://localhost/", wait_until="commit")
        page.wait_for_url("http://localhost/ru/")
    page.close()


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_selector_prefers_explicit_language_and_preserves_reader_state(index_page):
    page = index_page
    route_selector(page)
    page.add_init_script("localStorage.setItem('htlb-lang', 'en')")
    page.route("**/ru/**", lambda r: r.fulfill(path=ROOT / "site/ru/index.html"))
    page.goto("http://localhost/?lang=ru&perf=1#e-1-20", wait_until="commit")
    page.wait_for_url("http://localhost/ru/?perf=1#e-1-20")
    for visit in range(2):
        if visit:
            page.reload()
        page.wait_for_function(
            "Math.abs(document.querySelector('#e-1-20')?.getBoundingClientRect().top - 76) <= 1"
        )
        assert page.evaluate("window.__HTLB_LANG__") == "ru"
    page.goto("http://localhost/ru/?lang=en")
    page.wait_for_selector("#e-1-1")
    assert page.evaluate("window.__HTLB_LANG__") == "ru"


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_selector_handles_blocked_storage_and_legacy_bookmarks(index_page):
    page = index_page
    route_selector(page)
    page.add_init_script("Object.defineProperty(window, 'localStorage', {get(){throw Error()}})")
    page.route("**/en/**", lambda r: r.fulfill(body="English"))
    page.goto("http://localhost/?lang=unknown&q=hello#choose")
    page.locator('nav a[hreflang="en"]').click()
    page.wait_for_url("http://localhost/en/?q=hello#choose")
    for fragment in ("#sec-2", "#e-2-1"):
        page.goto("http://localhost/" + fragment, wait_until="commit")
        page.wait_for_url("http://localhost/en/" + fragment)


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_language_menu_links_keep_search_and_reading_position(index_page):
    page = index_page
    page.route("**/en/**", lambda r: r.fulfill(body="English"))
    page.goto("http://localhost/ru/#e-1-1")
    page.wait_for_selector(".card.in-range")
    page.fill("#q", "test")
    page.wait_for_url("**/?q=test#e-1-1")
    page.locator("#lang-btn").press("Enter")
    page.wait_for_selector('#lang-menu[role="dialog"]')
    assert page.locator("#lang-btn").get_attribute("aria-controls") == "lang-menu"
    assert page.locator("#lang-menu a").count() == 7
    assert page.locator('#lang-menu a[aria-current="page"]').get_attribute("hreflang") == "ru"
    page.locator('#lang-menu a[hreflang="en"]').press("Enter")
    page.wait_for_url("http://localhost/en/?q=test#e-1-1", timeout=2500)
    assert page.evaluate("localStorage.getItem('htlb-lang')") == "en"


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
@pytest.mark.parametrize("width", [1440, 375])
def test_slow_app_keeps_intro_in_place_without_showing_static_chapters(index_page, width):
    page = index_page
    page.set_viewport_size({"width": width, "height": 900})
    pending = hold_request(page, "**/assets/app.min.js*")
    with page.expect_request("**/assets/app.min.js*"):
        page.goto("http://localhost/ru/", wait_until="commit")
    page.wait_for_function("document.readyState === 'interactive'")
    intro = page.locator(".doc-head h1")
    assert intro.is_visible()
    before = intro.bounding_box()
    assert page.locator("#f-sec a").count() == 35
    assert not page.locator("#sidebar:visible, .nav:visible, .foot-legal:visible").count()

    pending.pop().fulfill(path=ROOT / "site/assets/app.min.js")
    page.wait_for_selector(".card.in-range")
    assert intro.bounding_box() == pytest.approx(before, abs=1)
    assert page.locator("#sidebar").evaluate("el => getComputedStyle(el).position") == "fixed"


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_chapters_and_language_menu_are_usable_without_javascript(index_page):
    page = index_page.context.browser.new_page(java_script_enabled=False)
    page.route("**/*", lambda r: r.abort())
    page.route("**/ru/", lambda r: r.fulfill(path=ROOT / "site/ru/index.html"))
    page.goto("http://localhost/ru/")
    for width in (1280, 375):
        page.set_viewport_size({"width": width, "height": 760})
        assert page.locator("#f-sec a:visible").count() == 35
        assert not page.locator("#q:visible, #sidebar [role=checkbox]:visible").count()
        assert page.locator("#lang summary").is_visible()
        page.locator("#lang summary").click()
        assert page.locator("#lang a:visible").count() == 7
        page.locator("#lang summary").click()
    link = page.locator("#f-sec a#sec-1")
    href = unquote(link.get_attribute("href"))
    assert href.startswith("/book/ru/01-")
    assert href.endswith(".md")
    assert (ROOT / href.lstrip("/")).is_file()
    link.scroll_into_view_if_needed()
    assert link.bounding_box()["x"] >= 0
    page.close()


def test_diagnostics_are_opt_in_and_follow_filters(index_page):
    page = index_page
    page.goto("http://localhost/ru/")
    page.wait_for_selector("#sec-1")
    assert not page.locator("#perf").count()
    page.route("**/ru/?perf=1", lambda r: r.fulfill(path=ROOT / "site/ru/index.html"))
    page.goto("http://localhost/ru/?perf=1")
    page.wait_for_selector("#sec-1")
    assert "parse" in page.locator("#perf").inner_text()
    assert "first card" in page.locator("#perf").inner_text()
    page.fill("#q", "no_result_htlb")
    page.wait_for_selector('#perf:has-text("0 matches")')
    assert "perf=1" in page.url


@pytest.fixture(params=["light", "dark"])
def graphics(request, index_page):
    page = index_page
    page.emulate_media(color_scheme=request.param)
    if not page.evaluate("""() => {
        const gl = document.createElement('canvas').getContext('webgl2', {failIfMajorPerformanceCaveat: true});
        gl?.getExtension('WEBGL_lose_context')?.loseContext();
        return !!gl;
    }"""):
        pytest.skip("Requires accelerated WebGL2")
    return request.param


def test_desktop_sidebar_remembers_explicit_choice(index_page):
    page = index_page
    page.emulate_media(reduced_motion="reduce")
    page.goto("http://localhost/ru/")
    menu = page.locator("#menu")
    assert menu.get_attribute("aria-expanded") == "false"
    for expanded in ("true", "false"):
        menu.click()
        assert menu.get_attribute("aria-expanded") == expanded
        page.reload()
        assert menu.get_attribute("aria-expanded") == expanded
        assert page.locator("#sidebar").evaluate("el => el.inert") == (expanded == "false")


@pytest.mark.parametrize("width", [1110, 1440])
def test_desktop_sidebar_centers_search_and_book_without_shifting_card_styles(index_page, width):
    page = index_page
    page.emulate_media(reduced_motion="reduce")
    page.set_viewport_size({"width": width, "height": 720})
    page.goto("http://localhost/ru/")
    page.wait_for_selector(".card.in-range")
    doc = page.locator(".content > .doc")
    search = page.locator(".nav .search")
    card = page.locator(".card").first
    shift = "el => getComputedStyle(el).getPropertyValue('--column-shift')"
    inherited = card.evaluate(shift)
    book_closed, search_closed = doc.bounding_box(), search.bounding_box()
    for item in (doc, search):
        box = item.bounding_box()
        assert box["x"] + box["width"] / 2 == pytest.approx(width / 2, abs=1)
    page.click("#menu")
    assert card.evaluate(shift) == inherited
    assert doc.bounding_box() != book_closed
    assert search.bounding_box() != search_closed
    page.click("#menu")
    assert doc.bounding_box() == book_closed
    assert search.bounding_box() == search_closed


@pytest.fixture
def open_sidebar(index_page):
    index_page.add_init_script("localStorage.setItem('htlb-side', 'open')")


@pytest.mark.usefixtures("open_sidebar")
def test_glass_lighting_stays_fixed_when_mouse_moves_over_text(index_page, graphics):
    page = index_page
    page.goto("http://localhost/ru/")
    for host in ("#menu", "#sidebar"):
        page.wait_for_selector(f"{host}[data-glass-ready][data-glass-tone={graphics}] > canvas")
    page.wait_for_selector("#skel", state="detached")
    # Compare the actual lens images, not the page (text and links can have their own hover).
    page.evaluate("""() => {
        const lenses = [...document.querySelectorAll('#menu > canvas, #sidebar > canvas')];
        window.lensImages = () => lenses.map(canvas => canvas.toDataURL());
    }""")
    # WebGL can still be finishing the initial reflection after the skeleton has faded.
    page.wait_for_function(
        """() => {
            const images = lensImages();
            if (images.every((image, i) => image === window.initialLight?.[i]))
                return performance.now() - window.stableSince >= 750;
            window.initialLight = images;
            window.stableSince = performance.now();
            return false;
        }""",
        polling=100,
    )
    box = page.locator(".doc-head p").first.bounding_box()
    page.mouse.move(box["x"] + 10, box["y"] + 10)
    page.mouse.move(box["x"] + box["width"] - 10, box["y"] + 10, steps=12)
    assert page.evaluate("lensImages().every((image, i) => image === initialLight[i])")


def test_glint_follows_only_the_hovered_button_and_fades_on_exit(index_page, graphics):
    page = index_page
    page.goto("http://localhost/ru/")
    page.wait_for_selector(f".nav-r[data-glass-ready][data-glass-tone={graphics}]")
    page.wait_for_selector("#theme-btn[data-glass-ready]")
    page.wait_for_selector("#skel", state="detached")
    button = page.locator("#theme-btn")
    box = button.bounding_box()
    y = box["y"] + box["height"] / 2
    page.mouse.move(box["x"] + 10, y)
    page.wait_for_function(
        "+getComputedStyle(document.querySelector('#theme-btn'), '::after').opacity > 0"
    )
    gradient = "el => getComputedStyle(el, '::after').backgroundImage"
    left = button.evaluate(gradient)
    page.mouse.move(box["x"] + box["width"] - 10, y, steps=5)
    assert button.evaluate(gradient) != left
    assert page.locator("[data-glint]").evaluate_all("els => els.map(el => el.id)") == ["theme-btn"]
    page.locator("#compact").hover()
    assert page.locator("[data-glint]").evaluate_all("els => els.map(el => el.id)") == ["compact"]
    page.locator(".doc-head p").first.hover()
    assert not page.locator("[data-glint]").count()
    page.wait_for_function("""['theme-btn', 'compact'].every(id =>
        getComputedStyle(document.getElementById(id), '::after').opacity === '0')""")
    button.click()
    page.wait_for_selector("#theme-menu[data-open]")


def test_glint_recovers_without_crossing_the_button_edge(index_page, graphics):
    page = index_page
    pending = hold_request(page, "**/ui-v8/glass-layer.js")
    with page.expect_request("**/ui-v8/glass-layer.js"):
        page.goto("http://localhost/ru/", wait_until="domcontentloaded")
    page.wait_for_selector("#skel", state="detached")
    button = page.locator("#account-btn")
    box = button.bounding_box()
    # Stay in the padding: crossing the icon would send another pointerover.
    x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] - 8
    page.mouse.move(x, y)
    assert button.evaluate("el => el.matches(':hover')")
    pending.pop().fulfill(path=ROOT / "site/assets/ui-v8/glass-layer.js")
    page.wait_for_selector(f"#account-btn[data-glass-ready][data-glass-tone={graphics}]")
    lit = """() => {
        const el = document.querySelector('#account-btn[data-glint]');
        return el && +getComputedStyle(el, '::after').opacity > 0;
    }"""
    page.wait_for_function(lit)
    position = "el => el.style.getPropertyValue('--glint-at')"
    initial = button.evaluate(position)
    assert initial
    page.evaluate("window.dispatchEvent(new Event('blur'))")
    assert not page.locator("[data-glint]").count()
    page.evaluate("window.dispatchEvent(new Event('focus'))")
    page.wait_for_function(lit)
    page.mouse.move(x + 1, y)
    assert button.evaluate(position) != initial
    page.mouse.move(x, y + 32)
    page.mouse.down()
    page.mouse.move(x, y)
    assert not page.locator("[data-glint]").count()
    page.mouse.up()
    page.wait_for_function(lit)
    button.click()
    page.wait_for_selector("#account-menu[data-open]")


@pytest.mark.usefixtures("open_sidebar")
def test_sidebar_glass_stays_put_while_scrolling_and_releases_on_close(index_page, graphics):
    page = index_page
    page.set_viewport_size({"width": 1280, "height": 540})
    page.goto("http://localhost/ru/")
    lens = page.locator(
        f"#sidebar[data-glass-ready][data-glass-tone={graphics}] > canvas:first-child"
    )
    lens.wait_for()
    page.wait_for_selector("#sec-1")
    box = lens.bounding_box()
    page.locator("#reset").scroll_into_view_if_needed()
    assert page.locator(".side-scroll").evaluate("el => el.scrollTop > 0 && !scrollY")
    assert lens.bounding_box() == box
    page.click("#menu")
    page.wait_for_selector("#sidebar > canvas", state="detached")
    page.set_viewport_size({"width": 375, "height": 540})
    page.click("#menu")
    lens.wait_for()
    assert page.locator("#sidebar > canvas").count() == 1
    page.keyboard.press("Escape")
    page.wait_for_selector("#sidebar > canvas", state="detached")
    assert page.evaluate("document.activeElement.id") == "menu"


def test_only_open_menu_has_a_stationary_glass_layer(index_page, graphics):
    page = index_page
    page.set_viewport_size({"width": 667, "height": 270})
    page.goto("http://localhost/ru/")
    page.wait_for_selector(".nav-r[data-glass-ready]")
    assert not page.locator(".toolbar-popup canvas").count()
    # The temporary offset of the rising rows must not expose a scrollbar.
    page.evaluate("""() => {
        window.arrivingOverflow = {};
        new MutationObserver(records => {
            for (const {target} of records) {
                if (!target.matches('.toolbar-popup[data-glass-arriving]')) continue;
                const rows = target.querySelector('.editions, .choices, .account-actions');
                arrivingOverflow[target.id] = getComputedStyle(rows).overflowY;
            }
        }).observe(document.body, {subtree: true, attributeFilter: ['data-glass-arriving']});
    }""")
    for menu in ("account", "theme", "lang"):
        trigger = page.locator(f"#{menu}-btn[data-glass-anchor][data-glass-ready]")
        trigger.wait_for()
        assert trigger.get_attribute("aria-expanded") == "false"
        assert trigger.locator("canvas").is_hidden()
        trigger.click()
        page.mouse.move(0, 0)
        trigger.locator("canvas").wait_for()
        panel = f"#{menu}-menu[data-glass-popup][data-open][data-glass-tone={graphics}]"
        # A native popover border outlines the final box before the lens grows into it.
        assert page.locator(panel).evaluate("el => getComputedStyle(el).borderWidth === '0px'")
        lens = page.locator(f"{panel} > canvas:first-child")
        lens.wait_for()
        page.wait_for_function(
            """selector => {
                const el = document.querySelector(selector);
                return el && !el.hasAttribute('data-glass-arriving') &&
                    getComputedStyle(el.lastElementChild.lastElementChild).opacity === '1';
            }""",
            arg=panel,
        )
        assert page.evaluate("id => arrivingOverflow[id]", f"{menu}-menu") == "hidden"
        assert page.locator(".toolbar-popup[data-open]").count() == 1
        # Each trigger has its own animation; let the previous popup finish exiting.
        page.wait_for_selector(".toolbar-popup[data-ending-style]", state="detached")
        assert page.locator(".toolbar-popup canvas").count() == 1
        assert lens.evaluate("el => getComputedStyle(el.parentElement).backdropFilter == 'none'")
        if menu == "account":
            assert page.locator(".account-note").evaluate(
                "el => getComputedStyle(el).borderBottomWidth === '0px'"
            )
    # Morphing the trigger into the panel hides the label via a parent filter,
    # even though the text still has a layout box and is_visible() returns true.
    assert page.locator("#lang-label").evaluate("""label => {
        const button = label.closest('button');
        return label.textContent === 'РУ' && getComputedStyle(label.parentElement).filter === 'none'
            && getComputedStyle(button.querySelector('svg')).opacity === '1';
    }""")
    page.locator("#lang-menu a").first.scroll_into_view_if_needed()
    top = lens.bounding_box()["y"]
    page.locator("#lang-menu a").last.scroll_into_view_if_needed()
    assert page.locator(".editions").evaluate("el => el.scrollTop > 0")
    assert lens.bounding_box()["y"] == top
    # A second press reverses the exit without replacing the canvas or losing focus.
    trigger = page.locator("#lang-btn")
    canvas = lens.element_handle()
    trigger.click()
    page.wait_for_selector("#lang-menu[data-ending-style] [data-glass-hold]", state="attached")
    assert trigger.get_attribute("aria-expanded") == "false"
    page.mouse.down()
    page.mouse.up()
    lens.wait_for()
    assert canvas.evaluate("el => el.isConnected")
    page.locator("#lang-menu a").last.focus()
    page.keyboard.press("Escape")
    page.wait_for_selector(".toolbar-popup canvas", state="detached")
    assert trigger.evaluate("el => el === document.activeElement")


@pytest.mark.usefixtures("open_sidebar")
def test_open_menu_and_checkbox_survive_renderer_changes(index_page, graphics):
    page = index_page
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    pending = hold_request(page, "**/ui-v8/glass-layer.js")
    with page.expect_request("**/ui-v8/glass-layer.js"):
        page.goto("http://localhost/ru/", wait_until="domcontentloaded")
    checkbox = page.locator("#f-todo").get_by_role("checkbox")
    checkbox.press("Space")
    page.wait_for_url("**/?todo=1")
    page.click("#lang-btn")
    page.wait_for_selector("#lang-menu[data-glass-off]")
    link = page.locator("#lang-menu a").first.element_handle()
    link.focus()
    pending.pop().fulfill(path=ROOT / "site/assets/ui-v8/glass-layer.js")
    for motion in ("no-preference", "reduce", "no-preference"):
        page.emulate_media(reduced_motion=motion)
        if motion == "reduce":
            page.wait_for_selector("#lang-menu[data-glass-off]")
            checkbox.locator("canvas").wait_for(state="hidden")
            assert checkbox.locator("svg").is_visible()
        else:
            page.wait_for_selector(f"#lang-menu[data-glass-tone={graphics}]:not([data-glass-off])")
            for menu in ("lang", "theme", "account"):
                page.wait_for_selector(f"#{menu}-btn[data-glass-ready][data-glass-tone={graphics}]")
            checkbox.locator("canvas").wait_for()
            page.wait_for_function("""() => {
                const c = document.querySelector('#f-todo canvas');
                return c.getContext('2d').getImageData(0,0,c.width,c.height).data.some(v => v);
            }""")
        page.wait_for_function("""() => getComputedStyle(
            document.querySelector('#lang-menu [data-glass-list]')).opacity === '1'""")
        assert link.evaluate("el => el === document.activeElement")
        assert checkbox.is_checked()
        assert page.locator('#f-todo input[name="f-todo"]').is_checked()
    page.keyboard.press("Escape")
    page.wait_for_selector("#lang-menu", state="detached")
    assert not errors


def test_mobile_search_glass_follows_focus(index_page, graphics):
    page = index_page
    page.goto("http://localhost/ru/")
    lens = page.locator(
        f".search-lens[data-glass-host][data-glass-ready][data-glass-tone={graphics}]"
    )
    field = page.locator("#q")
    for width, direction in [(390, "ltr"), (320, "rtl")]:
        page.set_viewport_size({"width": width, "height": 720})
        page.evaluate("dir => document.documentElement.dir = dir", direction)
        lens.locator("canvas:first-child").wait_for()
        start = lens.bounding_box()["width"]
        assert field.bounding_box()["width"] == pytest.approx(
            lens.evaluate("el => el.clientWidth"), abs=0.5
        )
        assert lens.evaluate("el => getComputedStyle(el).backdropFilter === 'none'")
        field.click()
        page.wait_for_selector(".nav-r", state="hidden")
        page.wait_for_function(
            "document.querySelector('.search-lens').offsetWidth === innerWidth - 68"
        )
        # The kit reserves space inside the lens for its icon and clear button.
        box, text = lens.bounding_box(), field.bounding_box()
        assert 0 <= box["x"] <= width - box["width"]
        assert text["height"] == lens.evaluate("el => el.clientHeight")
        assert text["x"] > box["x"]
        assert text["width"] > start
        assert text["x"] + text["width"] < box["x"] + box["width"]
        page.keyboard.press("Escape")
        page.wait_for_function(
            "w => document.querySelector('.search-lens').getBoundingClientRect().width === w",
            arg=start,
        )
        assert page.locator(".nav-r").is_visible()
        assert lens.locator("canvas").count() == 1


@pytest.mark.usefixtures("open_sidebar")
def test_glass_tooltips_release_canvas_and_description(index_page, graphics):
    page = index_page
    readme = "[1](book/01.md)\n## Как читать цифры\n| HR | Hazard ratio |\n## End"
    chapter = "# 1. Chapter\nSummary\n### 1. HR"
    page.route("**/book/01.md", lambda route: route.fulfill(body=chapter))
    page.route("**/README.ru.md", lambda route: route.fulfill(body=readme))
    page.goto("http://localhost/ru/")
    page.wait_for_selector(".card.in-range")
    link = page.locator('#f-sec a[data-v="1"]')
    term = page.locator("abbr.term")
    for anchor, text in [(link, "Summary"), (term, "Hazard ratio")]:
        if anchor is link:
            anchor.hover()
        else:
            anchor.press("Enter")
        page.wait_for_selector(
            f"#pop[data-glass-ready][data-glass-tone={graphics}] > canvas:first-child"
        )
        assert page.locator("#pop .pop-text span").text_content() == text
        assert anchor.get_attribute("aria-describedby") == "pop"
        page.keyboard.press("Escape")
        page.wait_for_selector("#pop", state="detached")
        assert anchor.get_attribute("aria-describedby") is None


@pytest.mark.parametrize(
    "graphics", ["reduced", "opaque", "forced", "save-data", "software", "missing"]
)
def test_graphics_fallback_keeps_search_usable(index_page, graphics):
    page = index_page
    page.set_viewport_size({"width": 375, "height": 760})
    if graphics == "reduced":
        page.emulate_media(reduced_motion="reduce")
    if graphics == "opaque":
        page.context.new_cdp_session(page).send(
            "Emulation.setEmulatedMedia",
            {"features": [{"name": "prefers-reduced-transparency", "value": "reduce"}]},
        )
    if graphics == "forced":
        page.emulate_media(forced_colors="active")
    if graphics == "save-data":
        page.add_init_script(
            "Object.defineProperty(navigator, 'connection', {value:{saveData:true}})"
        )
    page.add_init_script("""{
        window.WebGL2RenderingContext = class {};
        window.probes = [];
        const context = HTMLCanvasElement.prototype.getContext;
        HTMLCanvasElement.prototype.getContext = function(kind, opts) {
            if (kind !== 'webgl2') return context.call(this, kind, opts);
            probes.push(opts?.failIfMajorPerformanceCaveat);
            return window.accelerated ? {getExtension: () => null} : null;
        };
    }""")
    if graphics == "missing":
        page.add_init_script("window.accelerated = true")
    requests = []
    page.on("request", lambda req: requests.append(req.url))
    page.route("**/ui-v8/glass-layer.js", lambda route: route.abort())
    page.goto("http://localhost/ru/")
    page.fill("#q", "no_result_htlb")
    page.wait_for_selector(".nav-r", state="hidden")
    assert page.locator(".search-lens").evaluate(
        "el => getComputedStyle(el).backgroundColor !== 'rgba(0, 0, 0, 0)'"
    )
    page.click("#reset2")
    # The introduction can push all cards below the mobile observer's range.
    page.set_viewport_size({"width": 1280, "height": 760})
    page.wait_for_selector(".card.in-range")
    assert page.locator("#q").input_value() == ""
    for menu in ("account", "lang"):
        page.click(f"#{menu}-btn")
        panel = page.locator(f"#{menu}-menu[data-open]")
        panel.wait_for()
        assert panel.evaluate("el => getComputedStyle(el).backgroundColor != 'rgba(0, 0, 0, 0)'")
        assert not page.locator("canvas:visible, [data-glass-ready]").count()
    assert page.evaluate("probes") == ([True] if graphics in {"software", "missing"} else [])
    assert sum(url.endswith("glass-layer.js") for url in requests) == int(graphics == "missing")


@pytest.mark.parametrize("theme", ["light", "dark"])
def test_shared_actions_keep_native_controls_and_contrast_without_glass(account_page, theme):
    page = account_page
    page.emulate_media(color_scheme=theme, reduced_motion="reduce")

    def action_colors(name, min_height, primary=False):
        control = page.locator(f"button.ui-action[type=button][data-glass-host]#{name}")
        assert control.get_attribute("data-primary") == ("" if primary else None)
        assert control.evaluate("el => el.offsetHeight") >= min_height
        assert control.evaluate("el => !el.querySelector('canvas') && !el.closest('[inert]')")
        ink, background = control.evaluate("""el => {
            const style = getComputedStyle(el);
            return [style.color, style.backgroundColor];
        }""")
        assert ink != background
        return ink, background

    page.goto("http://localhost/ru/")
    page.click("#menu")
    page.click("#selfcheck-btn")
    _, yes_background = action_colors("sc-yes", 44, primary=True)
    no_ink, _ = action_colors("sc-no", 44)
    assert yes_background == no_ink
    assert page.locator("#sc-back").is_disabled()
    assert page.locator("#theme-btn").get_attribute("aria-label") == "Тема"
    assert page.locator('#theme-btn svg[aria-hidden="true"]').count() == 1

    page.goto("http://localhost/login/?lang=ru")
    assert action_colors("login-github", 52) == action_colors("login-google", 52)


def test_theme_menu_follows_system_and_remembers_choice(index_page):
    page = index_page
    page.emulate_media(color_scheme="dark", reduced_motion="reduce")
    page.goto("http://localhost/ru/")
    trigger = page.get_by_role("button", name="Тема", exact=True)
    menu = page.get_by_role("menu", name="Тема")
    items = menu.get_by_role("menuitem")
    assert trigger.get_attribute("title") == "Тема: Системная"
    page.wait_for_selector("html.dark[data-preference=system]")
    page.emulate_media(color_scheme="light")
    page.wait_for_selector("html:not(.dark)[data-preference=system]")

    trigger.press("Enter")
    menu.wait_for()
    assert menu.evaluate("el => el.hasAttribute('data-glass-popup')")
    assert items.all_text_contents() == ["Светлая", "Тёмная", "Системная"]
    assert menu.locator('[aria-current="true"]').inner_text() == "Системная"
    assert menu.locator(".choice-check:visible").count() == 1
    page.keyboard.press("Home")
    page.keyboard.press("ArrowDown")
    page.keyboard.press("Enter")
    menu.wait_for(state="detached")
    assert page.evaluate("document.activeElement.id") == "theme-btn"
    assert page.evaluate("localStorage.theme") == "dark"
    page.reload()
    assert trigger.get_attribute("title") == "Тема: Тёмная"
    page.wait_for_selector("html.dark[data-preference=dark]")
    trigger.click()
    assert menu.locator('[aria-current="true"]').inner_text() == "Тёмная"
    items.first.click()
    page.emulate_media(color_scheme="dark")
    page.wait_for_selector("html:not(.dark)[data-preference=light]")
    assert page.evaluate("localStorage.theme") == "light"
    trigger.click()
    items.last.click()
    page.wait_for_selector("html.dark[data-preference=system]")
    assert page.evaluate("localStorage.theme") == "system"


@pytest.mark.parametrize(("saved", "mode"), [("light", "light"), ("invalid", "system")])
def test_theme_before_app_load(index_page, saved, mode):
    page = index_page
    page.emulate_media(color_scheme="dark")
    page.add_init_script(f"localStorage.theme = '{saved}'")
    page.route("**/assets/app.min.js*", lambda route: route.abort())
    page.goto("http://localhost/ru/")
    assert page.locator("#f-sec a:visible").count() == 35
    assert page.locator("html").get_attribute("data-preference") == mode
    assert page.evaluate("document.documentElement.classList.contains('dark')") == (
        mode == "system"
    )


def test_mobile_menu_shortcut_moves_focus_to_search(index_page):
    page = index_page
    page.set_viewport_size({"width": 320, "height": 640})
    page.goto("http://localhost/ru/")
    for menu in ("lang", "theme", "account"):
        page.locator(f"#{menu}-btn").press("Enter")
        panel = page.locator(f"#{menu}-menu")
        panel.wait_for()
        box = panel.bounding_box()
        assert 0 <= box["x"] <= 320 - box["width"]
        page.keyboard.press("/")
        panel.wait_for(state="detached")
        assert page.evaluate("document.activeElement.id") == "q"
        page.keyboard.press("Escape")


def test_switching_menus_preserves_selfcheck_and_restores_focus(index_page):
    page = index_page
    page.goto("http://localhost/ru/")
    page.wait_for_selector(".card")
    page.click("#menu")
    page.click("#selfcheck-btn")
    page.wait_for_selector("#sc-yes")
    page.click("#lang-btn")
    page.wait_for_selector("#lang-menu a")
    page.click("#account-btn")
    page.wait_for_selector("#account-menu[role=menu] [role=menuitem]")
    assert not page.locator("#lang-menu[data-open]").count()
    page.locator("#account-menu [role=menuitem]").first.focus()
    page.keyboard.press("Escape")
    page.wait_for_selector("#account-menu", state="detached")
    assert page.evaluate("document.activeElement.id") == "account-btn"
    assert page.locator("#sc-yes").is_visible()
    page.keyboard.press("Escape")
    page.wait_for_selector("#sc", state="detached")


def test_filter_checkboxes_toggle_independently_and_reset(index_page):
    page = index_page
    page.emulate_media(reduced_motion="reduce")
    page.goto("http://localhost/ru/")
    page.wait_for_selector(".card")
    page.click("#menu")
    dispute = page.locator("#f-dispute").get_by_role("checkbox")
    todo = page.locator("#f-todo").get_by_role("checkbox")
    page.locator("#f-dispute label").click()
    todo.press("Space")
    page.wait_for_url("**/?dispute=1&todo=1")
    dispute.press("Space")
    page.wait_for_url("**/?todo=1")
    assert todo.is_checked()
    assert not dispute.is_checked()
    page.click("#reset")
    assert not todo.is_checked()
    assert page.url == "http://localhost/ru/"


def test_selfcheck_result_opens_advice_outside_search(index_page):
    page = index_page
    page.emulate_media(reduced_motion="reduce")
    chapter = "# 1. Test\n### 1. First\n### 2. Second"
    page.route("**/book/01.md", lambda r: r.fulfill(body=chapter))
    page.goto("http://localhost/ru/")
    page.fill("#q", "second")
    page.wait_for_url("**/?q=second")
    page.click("#menu")
    page.click("#selfcheck-btn")
    page.click("#sc-yes")
    page.click("#sc-back")
    page.click("#sc-no")
    page.click("#sc-yes")
    page.locator(".sc-top").click()
    page.wait_for_selector("#e-1-1")
    assert page.locator("#q").input_value() == ""
    assert page.url == "http://localhost/ru/"
    assert page.evaluate("JSON.parse(localStorage['htlb-sc'])") == {"1-1": 0, "1-2": 1}


def test_theme_only_animates_cards_near_the_viewport(index_page):
    page = index_page
    page.goto("http://localhost/ru/")
    page.add_style_tag(content=".card{content-visibility:visible}")
    page.wait_for_selector(".card .htlb-vote", state="attached")
    for near, far in ((0, -1), (-1, 0)):
        page.evaluate("i => [...document.querySelectorAll('.card')].at(i).scrollIntoView()", near)
        page.wait_for_function(
            """([a,b]) => {
                const cards = [...document.querySelectorAll('.card')];
                return cards.at(a).matches('.in-range') && !cards.at(b).matches('.in-range');
            }""",
            arg=[near, far],
        )
        page.click("#theme-btn")
        page.get_by_role("menuitem", name="Тёмная" if near == 0 else "Светлая").click()
        visible, distant = page.evaluate(
            """indices => {
                return indices.map(i => [...document.querySelectorAll('.card')].at(i).getAnimations({subtree:true})
                    .filter(a => a.transitionProperty === 'color')
                    .map(a => a.effect.getTiming().duration));
            }""",
            [near, far],
        )
        assert 220 in visible
        assert not distant
        page.evaluate("Promise.allSettled(document.getAnimations().map(a => a.finished))")


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_catalog_starts_once_in_head_and_chapters_keep_file_order(index_page):
    page = index_page
    page.add_init_script("""{
        const original = window.fetch;
        window.catalog = [];
        window.fetch = (url, options) => {
            if (String(url).endsWith('/README.ru.md')) catalog.push([!document.body, options.cache]);
            return original(url, options);
        };
    }""")
    readme = "[2](book/02.md) [1](book/01.md) [2 again](book/02.md)"
    page.route("**/README.ru.md", lambda route: route.fulfill(body=readme))
    pending = hold_request(page, "**/book/01.md")
    page.route("**/book/02.md", lambda route: route.fulfill(body="# 2. Two\n### 1. Second"))
    for visit in (lambda: page.goto("http://localhost/ru/"), page.reload):
        with page.expect_request_finished(lambda r: r.url.endswith("/book/02.md")):
            visit()
        pending.pop().fulfill(body="# 1. One\n### 1. First")
        page.wait_for_selector("#e-2-1")
        assert page.evaluate("catalog") == [[True, "no-cache"]]
        assert page.locator("#list .card").evaluate_all("els => els.map(e => e.id)") == [
            "e-1-1",
            "e-2-1",
        ]


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
@pytest.mark.parametrize("failure", ["transient", "persistent", "http"])
def test_only_retry_a_disconnected_chapter_once(index_page, failure):
    page = index_page
    requests = []
    page.on("request", lambda req: requests.append(req.url))
    page.route("**/README.ru.md", lambda r: r.fulfill(body="[1](book/01.md) [2](book/02.md)"))

    def second(route):
        if failure == "http":
            route.fulfill(status=503)
        elif failure == "persistent" or requests.count(route.request.url) == 1:
            route.abort("connectionreset")
        else:
            route.fulfill(body="# 2. Two\n### 1. Second")

    page.route("**/book/02.md", second)
    page.goto("http://localhost/ru/")
    if failure == "transient":
        page.wait_for_selector("#e-2-1", state="attached")
        assert page.locator("#e-1-1").count() == 1
    else:
        page.wait_for_selector("#status[role=alert]")
        assert not page.locator("#list .card, [aria-busy=true],.skel-bar").count()
    assert requests.count("http://localhost/README.ru.md") == 1
    assert requests.count("http://localhost/book/01.md") == 1
    assert requests.count("http://localhost/book/02.md") == (1 if failure == "http" else 2)


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
@pytest.mark.parametrize("missing", ["one", "all"])
def test_chapter_404_preserves_available_chapters_and_reload_recovers(index_page, missing):
    page = index_page
    catalog = "[3](book/03.md) [1](book/01.md) [2](book/02.md)"
    page.route("**/README.ru.md", lambda r: r.fulfill(body=catalog))
    attempts = []

    def chapter(route):
        number = int(route.request.url[-5:-3])
        attempts.append(number)
        if attempts.count(number) == 1 and (missing == "all" or number == 2):
            route.fulfill(status=404)
        else:
            route.fulfill(body=f"# {number}. Section\n### 1. Advice")

    page.route("**/book/*.md", chapter)
    page.goto("http://localhost/ru/")
    alert = page.locator("#status[role=alert]")
    alert.wait_for()
    page.wait_for_selector("#skel", state="detached")
    assert sorted(attempts) == [1, 2, 3]
    assert not page.locator("[aria-busy=true]").count()
    cards = page.locator("#list .card")
    if missing == "one":
        assert "Не удалось загрузить некоторые главы" in alert.inner_text()
        assert cards.evaluate_all("els => els.map(e => e.id)") == ["e-1-1", "e-3-1"]
        assert page.locator("#f-sec a").evaluate_all("els => els.map(e => e.dataset.v)") == [
            "1",
            "3",
        ]
        assert page.locator("#cnt, #tot").all_text_contents() == ["2", "2"]
        assert "2 файла" in page.locator(".hint").text_content()
    else:
        assert "HTTP 404" in alert.inner_text()
        assert cards.count() == 0
        assert page.locator("#f-sec a").count() == 35
    page.reload()
    page.wait_for_selector("#e-2-1")
    assert cards.count() == 3
    assert not alert.count()
    assert sorted(attempts) == [1, 1, 2, 2, 3, 3]


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_missing_bookmark_shows_warning_instead_of_saved_card(index_page):
    page = index_page
    page.add_init_script("sessionStorage.setItem('htlb-pos:ru', 'e-1-20')")
    page.route("**/README.ru.md", lambda r: r.fulfill(body="[1](book/01.md) [2](book/02.md)"))
    page.route("**/book/02.md", lambda r: r.fulfill(status=404))
    page.goto("http://localhost/ru/#e-2-1")
    page.wait_for_selector("#status[role=alert]")
    page.wait_for_selector("#skel", state="detached")
    assert page.locator("#status").bounding_box()["y"] == pytest.approx(76, abs=1)
    assert page.url.endswith("#e-2-1")
    page.evaluate("location.hash = 'e-1-20'")
    page.wait_for_function("document.querySelector('#status').getBoundingClientRect().bottom < 0")
    page.evaluate("location.hash = 'sec-2'")
    page.wait_for_function(
        "Math.abs(document.querySelector('#status').getBoundingClientRect().top - 76) <= 1"
    )
    assert page.url.endswith("#sec-2")


def test_non_markdown_chapter_is_not_a_successful_download(index_page):
    page = index_page
    page.route("**/README.ru.md", lambda r: r.fulfill(body="[1](book/01.md) [2](book/02.md)"))
    page.route("**/book/02.md", lambda r: r.fulfill(body="<html>Unavailable</html>"))
    page.goto("http://localhost/ru/")
    page.wait_for_selector("#status[role=alert]")
    assert "empty: book/02.md" in page.locator("#status").inner_text()
    assert not page.locator("#list .card").count()


@pytest.mark.parametrize("failure", ["http", "network"])
def test_early_catalog_failure_shows_error_and_reload_recovers(index_page, failure):
    page = index_page
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    pending = hold_request(page, "**/assets/app.min.js*", times=1)

    def fail(route):
        if failure == "http":
            route.fulfill(status=503, body="[1](book/01.md)")
        else:
            route.abort()

    page.route("**/README.ru.md", fail, times=1)
    event = "requestfailed" if failure == "network" else "requestfinished"
    with page.expect_event(event, lambda r: r.url.endswith("/README.ru.md")):
        page.goto("http://localhost/ru/", wait_until="commit")
    page.wait_for_function("document.readyState === 'interactive'")
    pending.pop().fulfill(path=ROOT / "site/assets/app.min.js")
    page.wait_for_selector("#status[role=alert]")
    if failure == "http":
        assert "HTTP 503: README.ru.md" in page.locator("#status").inner_text()
    assert not page.locator("[aria-busy=true],.skel-bar").count()
    page.reload()
    page.wait_for_selector(".card.in-range")
    assert not errors


def test_catalog_timeout_ends_loading(index_page):
    page = index_page
    page.clock.install()
    hold_request(page, "**/README.ru.md")
    page.goto("http://localhost/ru/")
    page.wait_for_selector("#skel .skel-bar")
    page.clock.fast_forward(30000)
    page.wait_for_selector("#status[role=alert]")
    assert not page.locator("[aria-busy=true],.skel-bar").count()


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


def test_late_updates_add_badges_without_blocking_or_replacing_the_book(index_page):
    page = index_page
    pending = hold_request(page, "**/updates.json")
    with page.expect_request("**/updates.json"):
        page.goto("http://localhost/ru/#e-1-20")
    page.wait_for_selector("#e-1-20.in-range")
    page.wait_for_selector("#skel", state="detached")
    assert not page.locator("[aria-busy=true], .updb").count()
    page.evaluate("window.targetCard = document.getElementById('e-1-20')")
    pending.pop().fulfill(json={"items": {"01-20": {"changed": "2026-10-25"}}})
    page.wait_for_selector("#e-1-20 .updb")
    assert page.evaluate("targetCard.isConnected")
    assert page.locator("#e-1-20").bounding_box()["y"] == pytest.approx(76, abs=1)


@pytest.mark.parametrize("timeout", [False, True])
def test_freshness_waits_only_for_filtered_results_and_can_reset(index_page, timeout):
    page = index_page
    page.clock.install()
    page.add_init_script("Date.now = () => Date.parse('2026-10-26')")
    page.route("**/ru/?upd=changed", lambda r: r.fulfill(path=ROOT / "site/ru/index.html"))
    pending = hold_request(page, "**/updates.json")
    with page.expect_request("**/updates.json"):
        page.goto("http://localhost/ru/?upd=changed#e-1-2")
    page.wait_for_selector("#list[aria-busy=true] #pending-updates")
    assert not page.locator("#empty, #cnt:visible").count()
    if timeout:
        page.clock.fast_forward(10000)
        page.wait_for_selector("#empty")
        page.click("#reset2")
        page.wait_for_selector("#e-1-1")
    else:
        items = {f"01-{n}": {"changed": "2026-10-25"} for n in (2, 3, 4)}
        pending.pop().fulfill(json={"items": items})
        page.wait_for_selector("#e-1-2.in-range")
        assert page.locator("#cnt").inner_text() == "3"
        assert page.locator("#e-1-2").bounding_box()["y"] == pytest.approx(76, abs=1)
    assert not page.locator("#status, #pending-updates, [aria-busy=true]").count()


def on_book_render(page, script):
    # Observe the first React commit that contains the parsed book, before paint.
    page.add_init_script(
        """{
        const observer = new MutationObserver(() => {
            if (!document.querySelector('#list .card')) return;
            observer.disconnect();
    """
        + script
        + """
        });
        observer.observe(document, {subtree: true, childList: true});
    }"""
    )


def hold_request(page, pattern, *, times=None):
    pending = []

    def hold(route):
        pending.append(route)

    page.route(pattern, hold, times=times)
    return pending


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
def test_delayed_votes_do_not_move_restored_advice(index_page):
    page = index_page
    pending = hold_request(page, "**/guest/challenge")
    page.add_init_script("sessionStorage.setItem('htlb-pos:ru', 'e-1-20')")
    with page.expect_request("**/guest/challenge"):
        page.goto("http://localhost/ru/")
    target = page.locator("#e-1-20")
    page.wait_for_selector(".card.in-range")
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


@pytest.mark.usefixtures("open_sidebar")
def test_filter_reversal_resumes_fade_on_original_card(index_page):
    page = index_page
    page.set_viewport_size({"width": 1280, "height": 1200})
    chapter = "# 1. Test\n### 1. First\n- Evidence grade: B\n### 2. Second\n- Evidence grade: A"
    page.route("**/book/01.md", lambda route: route.fulfill(body=chapter))
    page.goto("http://localhost/ru/")
    card = page.wait_for_selector("#e-1-1.in-range")
    result = card.evaluate("""async el => {
        const toggle = document.querySelector('#f-grade-A [role=checkbox]');
        toggle.click();
        await new Promise(requestAnimationFrame);
        const exit = el.getAnimations().find(a => a.effect.getKeyframes()[0].height);
        exit.pause();
        exit.currentTime = 45;
        const opacity = +getComputedStyle(el).opacity;
        const leaving = el.inert && el.hidden;
        toggle.click();
        await new Promise(requestAnimationFrame);
        const entry = el.getAnimations().find(a => a.effect.getKeyframes()[0].height);
        const start = +entry.effect.getKeyframes()[0].opacity;
        await entry.finished;
        return {leaving, opacity, start};
    }""")
    assert result["leaving"]
    assert 0 < result["opacity"] < 1
    assert result["start"] == pytest.approx(result["opacity"], abs=0.001)
    page.wait_for_selector(".filter-row, #list.filtering", state="detached")
    assert card.evaluate("el => el.isConnected && !el.hidden && !el.inert")


def test_offscreen_cards_pick_up_latest_search_when_returning(index_page):
    page = index_page
    page.emulate_media(reduced_motion="reduce")
    chapter = "# 1. Test\n" + "".join(f"### {i}. Alpha Beta\n" for i in range(1, 61))
    page.route("**/book/01.md", lambda route: route.fulfill(body=chapter))
    page.goto("http://localhost/ru/")
    first, last = "#e-1-1", "#e-1-60"
    page.wait_for_selector(f"{first}.in-range")
    page.fill("#q", "alpha")
    page.wait_for_selector(f"{first} .t mark")
    assert not page.locator(f"{last} mark").count()
    page.locator(last).evaluate("el => el.scrollIntoView()")
    page.wait_for_selector(f"{last} .t mark")
    page.wait_for_selector(f"{first}:not(.in-range)", state="attached")
    page.fill("#q", "beta")
    page.wait_for_function("document.querySelector('#e-1-60 .t mark')?.textContent === 'Beta'")
    assert page.locator(f"{first} .t mark").text_content() == "Alpha"
    page.evaluate("scrollTo(0, 0)")
    page.wait_for_function("document.querySelector('#e-1-1 .t mark')?.textContent === 'Beta'")
    page.fill("#q", "")
    page.wait_for_selector(f"{first} mark", state="detached")
    page.locator(last).evaluate("el => el.scrollIntoView()")
    page.wait_for_selector(f"{last}.in-range")
    assert not page.locator(f"{last} mark").count()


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
    page.click("#account[data-signed-in='1'] #account-btn")
    page.wait_for_selector("#account-menu .account-note")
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
    on_book_render(
        page,
        """
        scrollBy(0, 160);
        window.readerTop = document.getElementById('e-1-20').getBoundingClientRect().top;
    """,
    )
    page.goto("http://localhost/ru/#e-1-20")
    page.wait_for_selector(".card.in-range")
    page.evaluate("new Promise(done => requestAnimationFrame(() => requestAnimationFrame(done)))")
    top = page.evaluate("readerTop")
    assert top == pytest.approx(76 - 160, abs=1)
    assert page.locator("#e-1-20").bounding_box()["y"] == pytest.approx(top, abs=1)


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
@pytest.mark.usefixtures("open_sidebar")
def test_loading_crossfades_book_and_contents_without_moving_counts(index_page):
    page = index_page
    pending = hold_request(page, "**/README.ru.md")
    on_book_render(
        page,
        """
        window.fades = ['list','f-sec','skel','skel-nav'].map(id => {
            const animation = document.getElementById(id)?.getAnimations().find(a =>
                a.effect.getKeyframes().some(frame => frame.opacity != null));
            if (!animation) return null;
            const frames = animation.effect.getKeyframes();
            return [animation.effect.getTiming().duration, +frames[0].opacity, +frames.at(-1).opacity,
                frames.some(f => f.transform || f.translate || f.filter)];
        });
    """,
    )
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


def test_first_render_shows_skeletons_and_reduced_motion_skips_fades(index_page):
    page = index_page
    page.emulate_media(reduced_motion="reduce")
    page.add_init_script("""new MutationObserver((_, observer) => {
        if (!document.querySelector('#list[aria-busy=true]')) return;
        observer.disconnect();
        window.bars = ['#skel', '#skel-nav'].map(id => !!document.querySelector(id + ' .skel-bar'));
    }).observe(document, {childList: true, subtree: true});""")
    on_book_render(page, "window.effects = document.getAnimations().length;")
    page.goto("http://localhost/ru/")
    page.wait_for_selector(".card.in-range")
    assert page.evaluate("bars") == [True, True]
    assert page.evaluate("effects") == 0
    assert not page.locator(".skel-bar").count()


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
@pytest.mark.parametrize(("width", "destination"), [(375, ""), (1280, "#e-1-20")])
def test_resume_keeps_the_page_and_loading_bars_in_place(index_page, width, destination):
    page = index_page
    page.set_viewport_size({"width": width, "height": 844})
    if not destination:
        page.add_init_script("sessionStorage.setItem('htlb-pos:ru', 'e-1-20')")
    on_book_render(
        page,
        """
        window.barTop = document.querySelector('#skel .skel-bar').getBoundingClientRect().top;
    """,
    )
    pending = hold_request(page, "**/README.ru.md")
    module = hold_request(page, "**/assets/app.min.js*")
    with page.expect_request("**/assets/app.min.js*"):
        page.goto("http://localhost/ru/" + destination, wait_until="commit")
    page.wait_for_function("document.readyState === 'interactive'")
    first_bar = page.locator(".doc > .skel .skel-bar").first
    assert first_bar.is_visible()
    assert not page.locator(".doc-head:visible, #sidebar:visible").count()
    before = first_bar.bounding_box()
    module.pop().fulfill(path=ROOT / "site/assets/app.min.js")
    page.wait_for_load_state()
    assert page.locator("#skel .skel-bar").first.bounding_box() == pytest.approx(before, abs=1)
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
    # Compare at CSS pixel precision: Chromium can settle at 69.03125px for 68px padding.
    top = page.locator("#e-1-20").bounding_box()["y"]
    assert round(top) == pytest.approx(68 if width == 375 else 76, abs=1)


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
    page.wait_for_function(
        "Math.abs(document.querySelector('#e-1-41').getBoundingClientRect().top - 76) <= 1"
    )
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


@pytest.mark.parametrize(
    ("route", "query", "lang", "back"),
    [
        ("login", "lang=ar&next=/ru/%3Fq%3Dtest%23e-1-2", "ru", "/ru/?q=test#e-1-2"),
        ("login", "lang=ru&next=/useful/%3Flang%3Dar", "ar", "/ar/"),
        ("login", "next=https://example.org/ar/", "ru", "/ru/"),
        ("useful", "lang=ar", "ar", "/ar/"),
        ("privacy", "lang=ru", "ru", "/ru/"),
    ],
)
def test_account_keeps_a_book_link_when_the_app_fails(account_page, route, query, lang, back):
    page = account_page
    page.route(
        "http://localhost/privacy/**", lambda r: r.fulfill(path=ROOT / "site/privacy/index.html")
    )
    page.add_init_script("localStorage.setItem('htlb-lang', 'ru')")
    if route == "useful":
        page.add_init_script("localStorage.setItem('htlb_auth_token','reader')")
        page.route("**/useful/mine", lambda r: r.fulfill(json={"items": []}))
    pending = hold_request(page, "**/assets/app.min.js*", times=1)
    with page.expect_request("**/assets/app.min.js*"):
        page.goto(f"http://localhost/{route}/?{query}", wait_until="commit")
    page.wait_for_function("document.readyState === 'interactive'")
    link = page.locator(".account-header a")

    def check_link():
        assert link.is_visible()
        assert link.inner_text() == ("К книге" if lang == "ru" else "العودة إلى الكتاب")
        assert link.get_attribute("lang") == lang
        assert link.get_attribute("dir") == ("rtl" if lang == "ar" else "ltr")
        assert link.evaluate("a => a.href") == "http://localhost" + back

    check_link()
    before = link.bounding_box()
    pending.pop().abort()
    page.wait_for_load_state()
    check_link()
    page.reload()
    page.wait_for_selector(f"#{route}-back[data-glass-host]")
    check_link()
    assert link.bounding_box() == pytest.approx(before, abs=1)


def test_login_back_keeps_focus_through_app_and_renderer_startup(account_page, graphics):
    page = account_page
    app = hold_request(page, "**/assets/app.min.js*")
    renderer = hold_request(page, "**/ui-v8/glass-layer.js")
    with page.expect_request("**/assets/app.min.js*"):
        page.goto("http://localhost/login/?lang=ar", wait_until="commit")
    link = page.locator(".login-back")
    link.focus()
    before = link.bounding_box()
    with page.expect_request("**/ui-v8/glass-layer.js"):
        app.pop().fulfill(path=ROOT / "site/assets/app.min.js")
    page.wait_for_selector("#login-back:focus")
    assert link.bounding_box() == pytest.approx(before, abs=1)
    renderer.pop().fulfill(path=ROOT / "site/assets/ui-v8/glass-layer.js")
    page.wait_for_selector(f"#login-back:focus[data-glass-ready][data-glass-tone={graphics}]")
    assert link.bounding_box() == pytest.approx(before, abs=1)


def test_ratings_back_restores_only_the_previous_visits_filter(account_page):
    page = account_page
    page.add_init_script("localStorage.setItem('htlb_auth_token','reader')")
    items = [{"entryId": f"1-{n}", "vote": "dislike" if n % 2 else "like"} for n in range(1, 7)]
    page.route("**/useful/mine", lambda r: r.fulfill(json={"items": items}))
    url = "http://localhost/useful/?lang=ru"
    page.goto(url)
    page.click("[data-filter=dislike]")
    links = page.locator(".useful-list a")
    before = links.all_inner_texts()
    assert len(before) == 3
    links.first.click()
    page.wait_for_selector("#e-1-1.in-range")
    page.go_back()
    page.wait_for_selector("[data-filter=dislike][aria-pressed=true]")
    assert links.all_inner_texts() == before
    page.goto("http://localhost/ru/")
    page.goto(url)
    page.wait_for_selector("[data-filter=all][aria-pressed=true]")
    assert links.count() == 6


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
    page.wait_for_selector("#account-menu [role=menuitem]")
    page.keyboard.press("Escape")
    page.wait_for_selector("#account-menu", state="detached")
    assert page.evaluate("document.activeElement.id") == "account-btn"
    page.click("#account-btn")
    page.locator(".doc-head h1").click(position={"x": 2, "y": 2})
    page.wait_for_selector("#account-menu", state="detached")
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
    page.locator("#account-menu [role=menuitem]").last.click()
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


@pytest.mark.parametrize("index_page", ["webkit", "chromium"], indirect=True)
@pytest.mark.parametrize("signed_in", [False, True], ids=["guest", "long-name"])
def test_account_menu_wraps_without_scrollbars(account_page, signed_in):
    page = account_page
    page.emulate_media(reduced_motion="reduce")
    page.set_viewport_size({"width": 390, "height": 844})
    if signed_in:
        name = "Reader" * 18
        page.add_init_script(
            "window.delayProfile = true; localStorage.setItem('htlb_auth_token', 'reader')"
        )
        page.route("**/auth-refresh", lambda r: r.fulfill(json={"record": {"name": name}}))
    page.goto("http://localhost/ru/")
    page.click("#account-btn")
    menu = page.locator("#account-menu[data-open]")
    if signed_in:
        menu.get_by_text(name, exact=True).wait_for()
    else:
        menu.locator(".account-note").wait_for()
    for width in (390, 280):
        page.set_viewport_size({"width": width, "height": 844})
        page.wait_for_function("""() => {
            const {left, right} = document.querySelector('#account-menu').getBoundingClientRect();
            return left >= 0 && right <= innerWidth;
        }""")
        assert menu.locator(".account-actions").evaluate("""rows => {
            const note = rows.querySelector('.account-note');
            return rows.scrollHeight <= rows.clientHeight &&
                [rows, note].every(e => e.scrollWidth <= e.clientWidth);
        }""")


def test_account_menu_logout_and_ratings_language(account_page):
    page = account_page
    page.add_init_script("localStorage.setItem('htlb_auth_token','reader')")
    page.goto("http://localhost/ru/")
    page.locator("#account-btn").press("Enter")
    page.wait_for_selector("#htlb-account-who")
    assert page.locator("#htlb-account-who").text_content() == "Lee Kim"
    items = page.locator("#account-menu [role=menuitem]")
    assert items.first.inner_text() == "Мои оценки"
    assert page.evaluate("HTLBInteractive.usefulHref().endsWith('useful/?lang=ru')")
    assert items.first.evaluate("el => el === document.activeElement")
    page.keyboard.press("ArrowDown")
    assert items.last.evaluate("el => el === document.activeElement")
    page.keyboard.press("Enter")
    page.wait_for_selector("#account[data-signed-in='0']")
    page.wait_for_selector("#account-menu", state="detached")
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


@pytest.mark.parametrize(
    ("lang", "direction", "theme"), [("ru", "ArrowRight", "dark"), ("ar", "ArrowLeft", "light")]
)
def test_ratings_glass_toolbar_on_small_screens(account_page, lang, direction, theme):
    page = account_page
    page.set_viewport_size({"width": 320, "height": 720})
    page.emulate_media(color_scheme=theme, reduced_motion="reduce")
    page.add_init_script("localStorage.setItem('htlb_auth_token','reader')")
    items = [{"entryId": f"1-{n}", "vote": "like"} for n in range(1, 7)]
    page.route("**/useful/mine", lambda r: r.fulfill(json={"items": items}))
    page.goto(f"http://localhost/useful/?lang={lang}")
    toolbar = page.locator('.useful-filters[role="toolbar"][data-glass-host]')
    toolbar.wait_for()
    assert toolbar.locator("button span").all_text_contents() == ["6", "6", "0"]
    assert toolbar.locator("button").evaluate_all("""buttons => buttons.every(b =>
        b.clientWidth >= b.scrollWidth && b.clientHeight >= 44 &&
        b.getBoundingClientRect().left >= 0 && b.getBoundingClientRect().right <= innerWidth)""")
    assert page.locator(
        ".useful-mark"
    ).first.evaluate("""el =>
        getComputedStyle(el).color === getComputedStyle(document.querySelector('#useful-status')).color""")
    toolbar.locator('[data-filter="all"]').press(direction)
    page.keyboard.press("Enter")
    assert (
        toolbar.locator('[aria-pressed="true"]:focus-visible').get_attribute("data-filter")
        == "like"
    )
    assert page.locator(".useful-list li").count() == 6
    page.keyboard.press(direction)
    page.keyboard.press("Space")
    assert page.locator("#useful-empty").is_visible()
    assert not page.locator("#useful-list").is_visible()
