"""v12 1단계: 디자인 토큰·공통 레이아웃 검증. 토큰이 단일 출처인지, 글자 대비, 스타일 가이드의 터치 크기·넘침, 머리글·모바일 이동 바 동작.
구조(화면 구성)는 바꾸지 않았음을 기존 테스트가 맡고, 여기서는 공통화한 것만 본다. 입력은 모두 가상 값."""
import re
from pathlib import Path

import pytest

from tests.browser.test_dashboard import analyze
from tests.browser.test_oneshot_ui import fill, one, open_page  # noqa: F401  (fixture 재사용)

pytestmark = pytest.mark.browser
ROOT = Path(__file__).resolve().parents[3]
WEB = ROOT / "web"
TOKENS_CSS = (WEB / "assets" / "tokens.css").read_text(encoding="utf-8")
LAYOUT_CSS = (WEB / "assets" / "layout.css").read_text(encoding="utf-8")
GUIDE = ROOT / "docs" / "v12_styleguide.html"


def token(name):
    m = re.search(rf"{re.escape(name)}:\s*(#[0-9A-Fa-f]{{6}})", TOKENS_CSS)
    assert m, name
    return m.group(1)


def lum(h):
    c = [int(h.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def ratio(a, b):
    x, y = sorted((lum(a), lum(b)), reverse=True)
    return (x + .05) / (y + .05)


PAIRS = [("--v12-ink", "--v12-bg"), ("--v12-ink", "--v12-surface"), ("--v12-mute", "--v12-bg"), ("--v12-mute", "--v12-surface"), ("--v12-mute", "--v12-subtle"),
         ("--v12-accent", "--v12-bg"), ("--v12-accent", "--v12-surface"), ("--v12-accent", "--v12-accent-soft"), ("--v12-accent-ink", "--v12-accent-soft"),
         ("--v12-now", "--v12-bg"), ("--v12-now", "--v12-now-soft"), ("--v12-opp", "--v12-surface"), ("--v12-mix", "--v12-surface"), ("--v12-cau", "--v12-surface"),
         ("--v12-opp", "--v12-opp-soft"), ("--v12-mix", "--v12-mix-soft"), ("--v12-cau", "--v12-cau-soft")]


@pytest.mark.parametrize("fg,bg", PAIRS)
def test_token_text_pairs_meet_wcag_aa(fg, bg):
    assert ratio(token(fg), token(bg)) >= 4.5, (fg, bg, ratio(token(fg), token(bg)))


def test_white_text_on_action_colors_and_element_colors_meet_aa():
    for bg in ("--v12-accent", "--v12-accent-hover", "--v12-ink"):
        assert ratio("#FFFFFF", token(bg)) >= 4.5, bg
    for h in re.findall(r"\.v12-el-\w+\{color:(#[0-9A-Fa-f]{6})\}", LAYOUT_CSS):   # 오행 글자색은 면(표면) 위에서 읽힌다
        assert ratio(h, token("--v12-surface")) >= 4.5, h


def test_tokens_are_the_single_source_of_palette():
    css = (WEB / "assets" / "mingli.css").read_text(encoding="utf-8")
    for old in ("#126662", "#187C79", "#DFEFEB", "#0C4C49"):   # 이전 옥색 하드코딩이 남지 않는다
        assert old.lower() not in css.lower(), old
    assert "rgba(24,124,121" not in css and "--col:760px" not in css
    for page in ("consult.html", "index.html"):               # 불러오는 순서: tokens → mingli → layout
        html = (WEB / page).read_text(encoding="utf-8")
        i, j, k = (html.index(f"assets/{n}.css") for n in ("tokens", "mingli", "layout"))
        assert i < j < k, page


@pytest.mark.parametrize("size", [(360, 800), (1440, 900)])
def test_styleguide_has_no_overflow_and_every_control_is_44px(browser, size):
    w, h = size
    ctx = browser.new_context(viewport={"width": w, "height": h})
    p = ctx.new_page()
    p.goto(GUIDE.as_uri())
    p.wait_for_timeout(300)
    assert p.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    small = p.evaluate("""()=>[...document.querySelectorAll('a,button,summary')].filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0&&r.right>0&&!e.classList.contains('skip')})
        .map(e=>{const r=e.getBoundingClientRect();return [e.textContent.trim().slice(0,12),Math.round(r.width),Math.round(r.height)]}).filter(x=>x[1]<44||x[2]<44)""")
    assert small == [], small
    assert p.evaluate("getComputedStyle(document.body).fontSize") == "17px"
    assert "Serif" in p.evaluate("getComputedStyle(document.querySelector('h1')).fontFamily")             # 제목은 세리프
    cols = p.evaluate("getComputedStyle(document.querySelector('.v12-two')).gridTemplateColumns.split(' ').length")
    assert cols == (2 if w >= 1000 else 1)                                                              # PC 두 열, 모바일 한 열
    sticky = p.evaluate("getComputedStyle(document.querySelector('.masthead')).position")
    assert sticky == ("sticky" if w >= 1000 else "static")                                              # PC 상단 고정, 모바일은 흐름
    ctx.close()


def test_real_ui_desktop_header_is_sticky_and_control_bar_sits_below_it(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    analyze(p)
    p.evaluate("window.scrollTo(0, 1400)")
    p.wait_for_timeout(300)
    assert p.evaluate("document.querySelector('.masthead').getBoundingClientRect().top") == 0
    bar = p.evaluate("document.querySelector('.dash-bar').getBoundingClientRect().top")
    assert 55 <= bar <= 58, bar                                                                          # 머리글(56px) 바로 아래에 붙는다
    assert p.evaluate("getComputedStyle(document.querySelector('#dash-prev')).position") != "fixed"      # 데스크톱은 기존 컨트롤 바 그대로
    ctx.close()


def _painted(page, sel):
    """요소 영역을 실제 화면 픽셀로 찍어, 글자·테두리처럼 어두운 픽셀이 있는지 본다(다른 층에 덮여 흰 바탕만 보이면 False).
    elementFromPoint 는 pointer-events:none 인 덮개를 건너뛰므로 '가려짐'을 판정하지 못한다."""
    import io
    from PIL import Image
    r = page.evaluate(f"(()=>{{const r=document.querySelector('{sel}').getBoundingClientRect();return [r.x,r.y,r.width,r.height]}})()")
    img = Image.open(io.BytesIO(page.screenshot(clip={"x": r[0], "y": r[1], "width": r[2], "height": r[3]}))).convert("L")
    dark = sum(img.histogram()[:150])
    return dark, img.size


@pytest.mark.parametrize("w", [360, 560, 561, 768, 999])
def test_real_ui_mobile_year_buttons_are_a_visible_fixed_bottom_bar_at_every_width(browser, one, w):
    ctx = browser.new_context(viewport={"width": w, "height": 900})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    analyze(p, kind="year", y1="2027")
    p.wait_for_selector("#dash-prev")
    for scroll in ("0", "document.body.scrollHeight"):
        p.evaluate(f"window.scrollTo(0, {scroll})")
        p.wait_for_timeout(250)
        for sel in ("#dash-prev", "#dash-today", "#dash-next"):
            c = p.evaluate(f"(()=>{{const e=document.querySelector('{sel}');const c=getComputedStyle(e),r=e.getBoundingClientRect();return [c.position,r.bottom,r.height,innerHeight]}})()")
            assert c[0] == "fixed" and c[2] >= 44 and c[1] <= c[3], (w, sel, c)
            dark, size = _painted(p, sel)
            assert dark >= 40, (w, sel, scroll, "버튼 글자·테두리가 화면에 그려지지 않음(가려짐)", dark, size)   # 가려지면 흰 바탕만 남아 0에 가깝다
    r = p.evaluate("['#dash-prev','#dash-today','#dash-next'].map(s=>{const b=document.querySelector(s).getBoundingClientRect();return [b.left,b.right]})")
    assert r[0][1] <= r[1][0] and r[1][1] <= r[2][0] and r[0][0] >= 0 and r[2][1] <= w, r                  # 세 버튼이 겹치거나 화면 밖으로 나가지 않는다
    assert p.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    assert float(p.evaluate("parseFloat(getComputedStyle(document.querySelector('main')).paddingBottom)")) >= 72
    before = p.inner_text("#dash-span")
    p.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    p.click("#dash-next")
    p.wait_for_function(f"(document.getElementById('dash-span')||{{}}).textContent!=={before!r}", timeout=60000)
    after = p.inner_text("#dash-span")
    assert after != before
    p.click("#dash-prev")                                                                                # 이전 해도 작동
    p.wait_for_function(f"(document.getElementById('dash-span')||{{}}).textContent==={before!r}", timeout=60000)
    ctx.close()


def test_real_ui_at_1000px_year_buttons_stay_in_the_control_bar(browser, one):
    ctx = browser.new_context(viewport={"width": 1000, "height": 900})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    analyze(p, kind="year", y1="2027")
    p.wait_for_selector("#dash-prev")
    assert p.evaluate("getComputedStyle(document.querySelector('#dash-prev')).position") != "fixed"
    dark, size = _painted(p, "#dash-next")
    assert dark >= 40, (dark, size)
    ctx.close()


@pytest.mark.parametrize("page_name", ["index.html", "consult.html"])
@pytest.mark.parametrize("w", [1440, 360])
def test_first_tab_shows_skip_link_above_the_header_and_enter_moves_to_main(browser, one, page_name, w):
    ctx = browser.new_context(viewport={"width": w, "height": 900})
    p = ctx.new_page()
    p.goto(one["base"] + "/" + page_name)
    p.wait_for_timeout(300)
    p.keyboard.press("Tab")
    assert p.evaluate("document.activeElement.classList.contains('skip')")
    top = p.evaluate("(()=>{const r=document.activeElement.getBoundingClientRect();const e=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2);return e===document.activeElement||document.activeElement.contains(e)})()")
    assert top                                                                                          # 링크 중심의 최상단 요소가 링크 자신(헤더에 가려지지 않음)
    dark, size = _painted(p, ".skip")
    assert dark >= 40, (page_name, w, dark, size)                                                       # 문구가 실제로 그려진다
    p.keyboard.press("Enter")
    assert p.evaluate("location.hash") == "#main"
    p.keyboard.press("Tab")
    assert p.evaluate("!!document.activeElement.closest('main')")                                       # 다음 포커스는 본문 안
    ctx.close()
