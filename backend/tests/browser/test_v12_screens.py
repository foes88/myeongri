"""v12 2단계: 결과 화면 = 홈 / 연도 풀이 / 내 사주·근거. URL 경로(뒤로 가기·새로고침·범위 밖 연도), 엔진 출력 보존, 중복 정리, 키보드 접근.
입력은 모두 가상 값(1984-06-15 10:00). 출생 정보는 URL 에 담기지 않아야 한다."""
import re
import json
from datetime import datetime

import pytest

from tests.browser.conftest import open_year
from tests.browser.test_dashboard import DOMS5
from tests.browser.test_oneshot_ui import fill, one, open_page  # noqa: F401  (fixture 재사용)

pytestmark = pytest.mark.browser


def run(p, kind="year", y1="2027", doms=DOMS5):
    """분석을 돌려 홈 화면까지 기다린다(연도 풀이로 들어가지 않는다)."""
    fill(p)
    p.fill("#y1", y1)
    p.select_option("#pk", kind)
    for cb in p.query_selector_all("#doms input"):
        want = cb.get_attribute("value") in doms
        if cb.is_checked() != want:
            cb.set_checked(want)
    p.click("#f button[type=submit]")
    p.wait_for_selector("#dash[data-view]", state="attached", timeout=60000)
    p.wait_for_function("document.querySelectorAll('#dash-dom-panel .dp-head').length===1")


def view(p):
    return p.evaluate("(document.getElementById('dash')||{dataset:{}}).dataset.view")


def h(p):
    return p.evaluate("location.hash")


def nz(t):
    return re.sub(r"\s+", "", str(t))


def test_result_lands_on_home_with_the_answer_and_only_the_overview(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "r5")
    assert view(p) == "home" and h(p) == "#/home/2027"
    assert p.is_visible("#verdict .dash-conclusion .concl-text") and p.is_visible("#dash-open-year") and p.is_visible("#dash-other-years")
    for hidden in (".dash-changes", ".dash-domains", ".dash-months", "#dash-evidence", ".hero-more", ".hero-sub"):
        assert not p.is_visible(f"#dash {hidden}"), hidden                     # 홈에는 답·행동·시기별 흐름만(자세한 것은 연도 풀이)
    assert p.is_visible(".dash-flow .timeline")
    ctxline = p.inner_text(".dash-ctx .ctx-line")
    assert "선택한 해 · 2027년" in ctxline and "만 42~43세" in ctxline          # 1984-06-15생: 2027년 입춘~다음 입춘 동안 만 42→43세
    assert "1984" not in h(p) and "06-15" not in h(p)                           # 출생 정보는 URL 에 없다
    ctx.close()


def test_home_answer_is_the_first_sentence_and_year_page_keeps_the_rest(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    box = {}
    p.on("response", lambda r: box.setdefault("j", r.json()) if "/oneshot/analyze" in r.url and r.request.method == "POST" else None)
    run(p, "year")
    headline = next(b for b in box["j"]["answer"]["verdict"]["blocks"] if b["domain"] == "overall")["headline"]
    first = re.match(r"^.*?[.!?](\s|$)", headline).group(0).strip()
    assert nz(p.inner_text(".concl-text")) == nz(first)
    rest = headline[len(first):].strip()
    open_year(p)
    if rest:
        assert nz(rest) in nz(p.inner_text(".dash-conclusion"))                  # 머리 문장의 나머지는 연도 풀이에 그대로 있다
    ctx.close()


def test_open_year_then_back_and_forward_follow_the_url(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p)
    p.click("#dash-open-year")
    p.wait_for_function("document.getElementById('dash').dataset.view==='year'")   # 해시 변경 이벤트는 비동기
    assert view(p) == "year" and h(p) == "#/year/2027" and p.is_visible("#dash .dash-domains")
    p.go_back()
    p.wait_for_function("document.getElementById('dash').dataset.view==='home'")
    assert h(p) == "#/home/2027"
    p.go_forward()
    p.wait_for_function("document.getElementById('dash').dataset.view==='year'")
    assert h(p) == "#/year/2027"
    ctx.close()


def test_domain_tab_changes_url_without_adding_history_and_back_restores_context(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p)
    p.click("#dash-open-year")
    n = p.evaluate("history.length")
    p.locator("#verdict .dtab[data-domain=career]").click()
    assert h(p) == "#/year/2027/career" and p.evaluate("history.length") == n   # 분야 전환은 기록을 덮어쓴다
    p.go_back()                                                                  # 한 번 뒤로 = 홈(분야 전환마다 되돌아가지 않는다)
    p.wait_for_function("document.getElementById('dash').dataset.view==='home'")
    p.go_forward()
    p.wait_for_function("document.getElementById('dash').dataset.view==='year'")
    assert p.locator("#verdict .dtab[aria-selected=true]").get_attribute("data-domain") == "career"   # 되돌아와도 분야가 유지됨
    ctx.close()


def test_range_year_pick_opens_year_page_and_back_returns_to_the_previous_year(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "r5")
    p.locator("#verdict .tl-node[data-year='2029']").click()
    assert view(p) == "year" and h(p) == "#/year/2029" and p.inner_text("#h-concl") == "2029년의 흐름"
    p.go_back()
    p.wait_for_function("document.getElementById('dash').dataset.view==='home'")
    assert h(p) == "#/home/2027" and p.inner_text("#h-concl") == "2027년의 흐름"
    ctx.close()


def test_single_year_next_and_back_reanalyze_with_matching_url(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "year")
    p.click("#dash-open-year")
    p.click("#dash-next")
    p.wait_for_function("(document.getElementById('dash-span')||{}).textContent==='2028년'", timeout=60000)
    assert h(p) == "#/year/2028" and view(p) == "year"
    p.go_back()                                                                  # 이전 해는 다시 분석해서 돌아온다
    p.wait_for_function("(document.getElementById('dash-span')||{}).textContent==='2027년'", timeout=60000)
    assert h(p) == "#/year/2027" and view(p) == "year"
    ctx.close()


def test_hash_year_outside_the_range_reanalyzes_that_year(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "r5")
    p.evaluate("location.hash='#/year/2040'")
    p.wait_for_function("(document.getElementById('dash-span')||{}).textContent==='2040–2044년'", timeout=60000)
    assert view(p) == "year" and p.inner_text("#h-concl") == "2040년의 흐름"
    ctx.close()


def test_reload_shows_the_form_with_the_url_year_and_resubmit_returns_to_the_same_page(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "r5")
    p.locator("#verdict .tl-node[data-year='2030']").click()
    p.locator("#verdict .dtab[data-domain=wealth]").click()
    assert h(p) == "#/year/2030/wealth"
    p.reload()                                                                   # 결과는 저장하지 않으므로 입력 화면이 나온다
    p.wait_for_selector("#date")
    assert p.is_visible("#f") and p.input_value("#y1") == "2030" and p.input_value("#date") == ""   # 연도는 주소에서, 출생 정보는 다시 입력
    assert h(p) == "#/year/2030/wealth"
    fill(p)
    p.click("#f button[type=submit]")
    p.wait_for_selector("#dash[data-view]", state="attached", timeout=60000)
    assert view(p) == "year" and p.inner_text("#h-concl") == "2030년의 흐름"
    assert p.locator("#verdict .dtab[aria-selected=true]").get_attribute("data-domain") == "wealth"
    ctx.close()


def test_today_button_and_not_now_banner_use_the_clock(browser, one):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    p = ctx.new_page()
    p.clock.install(time=datetime(2027, 6, 1, 12, 0, 0))
    p.goto(one["base"] + "/consult.html")
    run(p, "r5", y1="2027")
    assert not p.is_visible(".dash-ctx .ctx-banner") and p.is_disabled("#dash-today") and p.inner_text("#dash-today") == "올해"   # 지금 보는 해가 올해
    p.locator("#verdict .tl-node[data-year='2029']").click()
    assert p.is_visible(".dash-ctx .ctx-banner") and "올해(2027년)로" in p.inner_text(".dash-ctx .ctx-banner")
    assert p.inner_text("#dash-today") == "올해로" and p.is_enabled("#dash-today")
    p.click("#dash-today")
    p.wait_for_function("document.querySelector('#h-concl').textContent==='2027년의 흐름'")
    assert h(p).startswith("#/year/2027") and p.is_disabled("#dash-today")
    ctx.close()


@pytest.mark.parametrize("kind", ["year", "r5"])
def test_every_domain_text_from_the_engine_is_on_the_year_page(browser, one, kind):
    """엔진 출력(본문·생각해 볼 점·반대 근거·머리 문장)이 연도 풀이 화면에 빠짐없이 있다(접힘 안 포함)."""
    ctx, p, reqs, console = open_page(browser, one, "1440")
    box = {}
    p.on("response", lambda r: box.setdefault("j", r.json()) if "/oneshot/analyze" in r.url and r.request.method == "POST" else None)
    run(p, kind)
    open_year(p)
    v = box["j"]["answer"]["verdict"]
    blocks = v["blocks"] if v["mode"] == "single" else v["detail"]["2027"]["blocks"]
    assert len(blocks) >= 4
    for b in blocks:
        p.locator(f"#verdict .dtab[data-domain={b['domain']}]").click()
        page_text = nz(p.evaluate("document.getElementById('dash').textContent"))
        want = [b["headline"]] + list(b.get("story") or []) + list(b.get("think") or []) + [re.sub(r"^다만\s*", "", c) for c in (b.get("counter") or [])]
        missing = [t for t in want if t and nz(t) not in page_text]
        assert missing == [], (b["domain"], missing[:2])
    ctx.close()


def test_home_and_year_do_not_repeat_the_verdict_or_the_answer(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p)
    lead = nz(p.inner_text(".concl-text"))
    assert p.locator("#dash .hero-tone:visible").count() == 1                     # 판정 칩은 핵심 결론에 한 번
    open_year(p)
    assert p.locator("#dash-dom-panel .dp-head .chip").count() == 0               # 종합운 패널은 같은 칩을 되풀이하지 않는다
    visible = nz(p.inner_text("#dash"))
    assert visible.count(lead) == 1, "핵심 문장이 한 화면에 두 번 이상 보인다"
    p.locator("#verdict .dtab[data-domain=career]").click()
    assert p.locator("#dash-dom-panel .dp-head .chip").count() == 1               # 다른 분야는 그 분야의 판정을 보인다
    ctx.close()


def test_basis_view_opens_the_evidence_and_keyboard_enter_on_links_moves_focus(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p)
    p.locator("#dash-open-basis").focus()
    p.keyboard.press("Enter")
    p.wait_for_function("document.getElementById('dash').dataset.view==='basis'")
    assert h(p) == "#/basis/2027" and p.evaluate("document.getElementById('dash-evidence').open") and p.is_visible("#dash-evidence")
    assert not p.is_visible("#dash .dash-domains")
    assert p.evaluate("document.activeElement.tagName") == "SUMMARY"              # 화면을 옮기면 그 화면의 첫 제목으로 포커스
    p.go_back()
    p.wait_for_function("document.getElementById('dash').dataset.view==='home'")
    p.locator("#dash-open-year").focus()
    p.keyboard.press("Enter")
    p.wait_for_function("document.getElementById('dash').dataset.view==='year'")
    assert p.evaluate("document.activeElement.classList.contains('concl-text')")
    ctx.close()


def test_home_first_screen_on_a_phone_has_the_answer_and_the_next_action(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "360")
    run(p)
    box = lambda sel: p.evaluate("s=>{const r=document.querySelector(s).getBoundingClientRect();return [r.top,r.bottom,innerHeight]}", sel)
    t, b_, vh = box(".concl-text")
    assert b_ <= vh                                                               # 핵심 문장이 첫 화면 안
    t2, b2, _ = box("#dash-open-year")
    bar = p.evaluate("document.querySelector('#dash-prev').getBoundingClientRect().top")   # 하단 고정 이동 바의 위쪽 끝
    assert b2 <= bar, (b2, bar)                                                   # 다음 행동 버튼이 고정 바에 가려지지 않고 첫 화면 안에 있다
    assert p.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    ctx.close()


def test_fixed_bottom_bar_is_in_place_from_the_first_frame_while_results_animate(browser, one):
    """결과가 나타나는 애니메이션 중에도 하단 고정 버튼이 제자리에 있다(컨트롤 바에 transform·will-change 가 걸리면 고정 버튼이 어긋난다)."""
    ctx, p, reqs, console = open_page(browser, one, "360")
    fill(p)
    p.fill("#y1", "2027")
    p.select_option("#pk", "year")
    p.click("#f button[type=submit]")
    p.wait_for_selector("#dash-prev", state="attached", timeout=60000)
    pos = p.evaluate("""()=>{const e=document.querySelector('#dash-prev');const r=e.getBoundingClientRect();const bar=e.closest('.dash-bar');const cs=getComputedStyle(bar);
        return {top:r.top,vh:innerHeight,transform:cs.transform,will:cs.willChange}}""")
    assert pos["top"] > pos["vh"] * 0.5, pos                                      # 화면 아래쪽(고정 위치)
    assert pos["transform"] in ("none", "") and "transform" not in pos["will"], pos
    ctx.close()
