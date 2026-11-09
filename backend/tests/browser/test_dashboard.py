"""v10.1 대시보드형 결과 화면 브라우저 테스트(합성 입력). 레이아웃(5개 폭)·선택 상태 동기화·키보드·후속 질문 맥락·구간 표시."""
import json

import pytest

from tests.browser.conftest import open_year
from tests.browser.test_oneshot_ui import _login_ui, fill, one, open_page  # noqa: F401  (fixture 재사용)

pytestmark = pytest.mark.browser
DOMS5 = ("overall", "wealth", "career", "love_marriage", "family")


def analyze(p, kind="r5", doms=DOMS5, y1="2027"):
    fill(p)
    p.fill("#y1", y1)
    p.select_option("#pk", kind)
    for cb in p.query_selector_all("#doms input"):
        want = cb.get_attribute("value") in doms
        if cb.is_checked() != want:
            cb.set_checked(want)
    p.click("#f button[type=submit]")
    p.wait_for_selector("#verdict .dash-conclusion .concl-text", timeout=60000)
    p.wait_for_function("document.querySelectorAll('#dash-dom-panel .dp-head').length===1")
    open_year(p)


def box(p, sel):
    return p.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect();return {x:r.x,y:r.y+scrollY,w:r.width,h:r.height,b:r.bottom+scrollY}}", sel)


@pytest.mark.parametrize("size", ["360", "768", "1024", "1440", "1920"])
def test_layout_at_five_widths(browser, one, size):
    ctx, p, reqs, console = open_page(browser, one, size)
    analyze(p)
    vw, vh = p.evaluate("[document.documentElement.clientWidth, innerHeight]")
    assert not p.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")           # 가로 넘침 없음
    d = box(p, "#dash")
    assert d["w"] <= 1520                                                                                           # 최대 콘텐츠 폭
    if vw >= 1440:
        assert 960 <= d["w"] <= 1080                                                                                # v11.4: 콘텐츠 폭 1040px 안팎(읽기 편한 폭, 넓은 화면에서도 퍼지지 않음)
    c = box(p, "#verdict .concl-text")                                                                              # 핵심 결론이 첫 화면 안에 온전히 보인다
    assert c["y"] >= 0 and c["b"] <= vh, (c, vh)
    assert p.evaluate("document.getElementById('dash-evidence').open") is False                                       # v11.2: 해석의 근거는 기본 접힘
    gap = p.evaluate("(()=>{const f=document.querySelector('.dash-flow').getBoundingClientRect(),e=document.getElementById('dash-evidence').getBoundingClientRect();return e.top-f.bottom})()")
    assert 0 <= gap <= 80                                                                                           # 시기별 흐름 바로 아래에 근거가 이어진다(빈 공간 없음)
    order = p.evaluate("['.dash-bar','.dash-conclusion','.dash-changes','.dash-domains','.dash-flow','#dash-evidence'].map(s=>document.querySelector(s).getBoundingClientRect().top+scrollY)")
    assert order == sorted(order)                                                                                   # 컨트롤 바 → 핵심 해석 → 주요 변화 → 분야별 해석 → 시기별 흐름 → 해석의 근거
    assert not [x for x in console if "PAGEERROR" in x or "Content Security" in x]
    ctx.close()


def test_timeline_selection_syncs_every_region(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    analyze(p)
    nodes = p.locator("#verdict .tl-node")
    assert nodes.count() == 5 and nodes.first.get_attribute("aria-pressed") == "true"                              # 처음에는 첫 해
    nodes.nth(3).click()                                                                                            # 2030
    pressed = p.locator("#verdict .tl-node[aria-pressed=true]")
    assert pressed.count() == 1 and pressed.get_attribute("data-year") == "2030"
    assert p.inner_text("#h-concl") == "2030년의 흐름"
    assert p.inner_text("#dash-dom-sub").startswith("2030년 기준")
    assert p.locator("#verdict .dgrid th.selcol").inner_text() == "2030"
    assert p.locator("#verdict .dgrid td.selcell").get_attribute("data-year") == "2030"
    assert p.inner_text("#ctxline") == "지금 보고 있는 것: 2030년 · 종합운"
    assert p.evaluate("window.MingliSel.year") == 2030 and p.evaluate("window.MingliSel.domain") == "overall"
    ctx.close()


def test_grid_cell_click_selects_year_and_domain_everywhere(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    analyze(p)
    p.locator("#verdict .dgrid .cell[data-year='2029'][data-domain='wealth']").click()
    assert p.locator("#verdict .dtab[aria-selected=true]").get_attribute("data-domain") == "wealth"
    assert p.inner_text("#dash-dom-panel .dp-head h3") == "재물운" and p.inner_text("#h-concl") == "2029년의 흐름"
    assert p.locator("#verdict .tl-node[aria-pressed=true]").get_attribute("data-year") == "2029"
    assert p.locator("#verdict .dgrid .cell[aria-pressed=true]").count() == 1
    assert p.inner_text("#ctxline") == "지금 보고 있는 것: 2029년 · 재물운"
    cell_label = p.inner_text("#verdict .dgrid .cell[data-year='2029'][data-domain='wealth'] .lab")             # 표 셀과 상세의 상태 표시가 같다
    assert cell_label in p.inner_text("#dash-dom-panel .dp-head .chip")
    ctx.close()


def test_domain_tabs_follow_arrow_keys_and_roles(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    analyze(p)
    assert p.get_attribute("#verdict .dtabs", "role") == "tablist" and p.locator("#verdict .dtab[role=tab]").count() == 5
    assert p.locator("#dash-dom-panel[role=tabpanel]").count() == 1
    p.locator("#verdict .dtab").first.focus()
    p.keyboard.press("ArrowRight")
    assert p.locator("#verdict .dtab[aria-selected=true]").get_attribute("data-domain") == "wealth"
    p.keyboard.press("End")
    assert p.locator("#verdict .dtab[aria-selected=true]").get_attribute("data-domain") == "family"
    p.keyboard.press("Home")
    assert p.locator("#verdict .dtab[aria-selected=true]").get_attribute("data-domain") == "overall"
    ctx.close()


def test_ten_year_timeline_fits_one_row_on_desktop_and_numbers_never_break(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    analyze(p, kind="r10")
    p.wait_for_function("document.getAnimations().filter(a=>a.playState==='running' && a.effect && a.effect.getTiming().iterations!==Infinity).length===0", timeout=6000)   # 등장 애니메이션이 끝난 뒤 위치를 잰다(진행 중에는 노드마다 몇 px 다르다)
    tops = p.evaluate("[...document.querySelectorAll('#verdict .tl-node')].map(e=>Math.round(e.getBoundingClientRect().top))")
    assert len(tops) == 10 and len(set(tops)) == 1                                                                   # 한 줄
    heights = p.evaluate("[...document.querySelectorAll('#verdict .tl-year')].map(e=>e.getBoundingClientRect().height)")
    assert max(heights) < 30                                                                                         # 연도 숫자가 두 줄로 깨지지 않는다
    assert all(p.locator("#verdict .tl-node").nth(i).get_attribute("aria-label") for i in range(10))                  # 접근성 이름에는 상태 글자가 있다
    ctx.close()


def test_every_status_is_symbol_plus_text_not_color_only(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    analyze(p)
    for sel in ("#verdict .tl-node .tl-sym", "#verdict .dgrid .cell"):
        n = p.locator(sel).count()
        assert n >= 5
        for i in range(n):
            e = p.locator(sel).nth(i)
            assert e.locator(".sym").inner_text().strip() and e.locator(".lab").inner_text().strip()
    p.evaluate("document.querySelector('.legend-fold').open=true")                                                  # 기호 설명은 접혀 있다(v11.2b)
    assert p.locator("#verdict .dlegend span").count() == 6 and "확률이나 점수도 아닙니다" in p.inner_text("#verdict .dgrid-wrap")
    ctx.close()


def test_one_year_and_five_year_views_agree_on_the_same_year(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    analyze(p)                                                                                                       # 5년: 2027~2031
    p.locator("#verdict .dgrid .cell[data-year='2028'][data-domain='wealth']").click()
    five = {"chip": p.inner_text("#dash-dom-panel .dp-head .chip"), "head": p.inner_text("#dash-dom-panel .dp-headline"), "hero": p.inner_text(".concl-text")}
    p.click("#dash-to1")                                                                                             # v11.1: 모드를 바꿔도 선택한 연도(2028)·분야(재물)가 유지된다
    p.wait_for_function("document.querySelectorAll('#verdict .tl-node').length===0 && (document.getElementById('dash-span')||{}).textContent==='2028년'", timeout=60000)
    assert p.locator("#verdict .dtab[aria-selected=true]").get_attribute("data-domain") == "wealth"
    one_y = {"chip": p.inner_text("#dash-dom-panel .dp-head .chip"), "head": p.inner_text("#dash-dom-panel .dp-headline"), "hero": p.inner_text(".concl-text")}
    assert one_y == five                                                                                             # 같은 해의 결론이 보기 범위와 무관하게 같다
    ctx.close()


def test_period_buttons_reflect_current_range_and_year_move(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    analyze(p)
    assert p.get_attribute("#dash-to5", "aria-pressed") == "true" and p.get_attribute("#dash-to1", "aria-pressed") == "false"
    assert p.inner_text("#dash-span") == "2027–2031년"
    p.click("#dash-next")
    p.wait_for_function("(document.getElementById('dash-span')||{}).textContent==='2028–2032년'", timeout=60000)
    p.click("#dash-prev")
    p.wait_for_function("(document.getElementById('dash-span')||{}).textContent==='2027–2031년'", timeout=60000)
    p.click("#dash-to10")
    p.wait_for_function("(document.getElementById('dash-span')||{}).textContent==='2027–2036년'", timeout=60000)
    assert p.get_attribute("#dash-to10", "aria-pressed") == "true" and p.locator("#verdict .tl-node").count() == 10
    p.click("#dash-edit")                                                                                            # 입력 수정: 폼이 다시 열린다
    p.wait_for_selector("#f", state="visible")
    ctx.close()


def test_followup_uses_the_year_and_domain_being_viewed(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    analyze(p)
    p.locator("#verdict .dgrid .cell[data-year='2029'][data-domain='wealth']").click()
    assert "재물운" in " ".join(p.locator("#chips .chipq").all_inner_texts())                                       # 추천 질문에 선택한 분야가 반영
    p.fill("#q2", "이 시기에 고려할 점은?")
    p.click("#askb")
    p.wait_for_selector("#out .record")
    ask = [pd for m, u, pd in reqs if m == "POST" and u.endswith("/oneshot/ask")][-1]
    b = json.loads(ask)
    assert b["focus_year"] == 2029 and b["focus_domain"] == "wealth"
    rec = p.locator("#out .record").last.inner_text()
    assert "2029" in rec and "재물" in rec
    ctx.close()


def test_split_year_shows_real_segments_with_boundaries(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    analyze(p)
    p.locator("#verdict .tl-node[data-year='2027']").click()
    p.evaluate("document.querySelector('.hero-more').open=true")                                                    # 자세한 해석 보기(해 패널)
    panel = p.inner_text("#dash-year-panel")
    assert "이 해의 구간" in panel and "1월 1일~2월 3일" in panel and "입춘 전" in panel and "2월 4일~12월 31일" in panel
    assert "한 해 전체의 특징으로 읽지 않습니다" in panel
    assert p.locator("#verdict .tl-node[data-year='2027'] .tl-seg .segpart").count() == 2                            # 노드의 구간 막대
    grows = p.evaluate("[...document.querySelectorAll(\"#verdict .tl-node[data-year='2027'] .segpart\")].map(e=>+e.style.flexGrow)")
    assert abs(grows[0] - 0.093) < 0.01 and abs(grows[1] - 0.907) < 0.01                                             # 엔진의 일수 비율(34일 : 331일)
    ctx.close()


def test_keyboard_focus_is_visible_on_every_kind_of_control(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    analyze(p)
    for sel in ("#dash-to5", "#verdict .tl-node", "#verdict .dgrid .cell", "#verdict .dtab", "#verdict .fold summary"):
        p.locator(sel).first.focus()
        p.keyboard.press("Shift+Tab")
        p.keyboard.press("Tab")
        style = p.evaluate("(()=>{const s=getComputedStyle(document.activeElement);return [s.outlineStyle,parseFloat(s.outlineWidth)]})()")
        assert style[0] != "none" and style[1] >= 2, (sel, style)
    ctx.close()


def test_mobile_timeline_scrolls_inside_and_page_never_overflows(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "360")
    analyze(p, kind="r10")
    assert p.locator("#verdict .tl-node").count() == 10 and p.locator("#verdict .timeline.compact").count() == 1
    assert p.evaluate("(()=>{const t=document.querySelector('#verdict .timeline');return t.scrollWidth>t.clientWidth})()")           # 타임라인 자체가 가로 스크롤
    assert p.evaluate("(()=>{const t=document.querySelector('#verdict .dgrid-scroll');return t.scrollWidth>t.clientWidth})()")        # 표도 자체 스크롤
    assert not p.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
    for sel in ("#dash-to5", "#dash-next", "#verdict .tl-node", "#verdict .dtab", "#verdict .dgrid .cell"):                         # 터치 영역 44px 이상
        assert p.locator(sel).first.bounding_box()["height"] >= 44, sel
    ctx.close()


def test_new_analysis_starts_from_first_year_and_overall(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    analyze(p)
    p.locator("#verdict .dgrid .cell[data-year='2030'][data-domain='career']").click()
    p.click("#dash-next")
    p.wait_for_function("(document.getElementById('dash-span')||{}).textContent==='2028–2032년'", timeout=60000)
    assert p.locator("#verdict .tl-node[aria-pressed=true]").get_attribute("data-year") == "2031"                    # v11.1: 다음 해로 옮기면 선택한 해도 함께 한 해 뒤(2030→2031)
    assert p.locator("#verdict .dtab[aria-selected=true]").get_attribute("data-domain") == "career"                  # 선택한 분야는 유지
    ctx.close()
