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


def run(p, kind="year", y1="2027", doms=DOMS5, date="1984-06-15", lunar=False, leap=False, gender="male"):
    """분석을 돌려 홈 화면까지 기다린다(연도 풀이로 들어가지 않는다). doms=None 이면 모든 분야를 고른다."""
    fill(p, date=date)
    p.select_option("#gender", gender)
    if lunar:
        p.select_option("#cal", "lunar")
        p.select_option("#leap", "true" if leap else "false")
    p.fill("#y1", y1)
    p.select_option("#pk", kind)
    for cb in p.query_selector_all("#doms input"):
        want = True if doms is None else cb.get_attribute("value") in doms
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


def open_flow(p):
    """홈에서는 '분석한 다른 해 살펴보기'가 접혀 있다. 연도 노드를 누르는 점검은 먼저 펼친다."""
    if not p.evaluate("document.querySelector('.dash-flowfold').open"):
        p.click(".dash-flowfold > summary")


def test_result_lands_on_home_with_the_answer_and_only_the_overview(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "r5")
    assert view(p) == "home" and h(p) == "#/home/2027"
    assert p.is_visible("#verdict .dash-conclusion .concl-text") and p.is_visible("#dash-open-year") and p.is_visible("#dash-open-life")   # 주행동 + 보조 행동(인생 전체 시기 보기)
    for hidden in (".dash-changes", ".dash-domains", ".dash-sheet", ".ps-controls", "#dash-evidence", ".hero-more", ".hero-sub"):
        assert not p.is_visible(f"#dash {hidden}"), hidden                     # 홈에는 답·행동·시기별 흐름만(자세한 것은 연도 풀이)
    assert not p.evaluate("document.querySelector('.dash-flowfold').open") and not p.is_visible(".dash-flow .timeline")   # v12: 다른 해 탐색은 접혀 있다
    p.click(".dash-flowfold > summary")
    assert p.is_visible(".dash-flow .timeline")                                  # 펼치면 그대로 있다
    ctxline = p.inner_text(".dash-ctx .ctx-line")
    assert "2027" not in ctxline and "만 42~43세" in ctxline                      # 연도는 제목("2027년의 흐름")이 말하므로 되풀이하지 않는다. 1984-06-15생: 2027년 만 42→43세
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
    p.select_option("#dash-dom-select", "career")
    assert h(p) == "#/year/2027/career" and p.evaluate("history.length") == n   # 분야 전환은 기록을 덮어쓴다
    p.go_back()                                                                  # 한 번 뒤로 = 홈(분야 전환마다 되돌아가지 않는다)
    p.wait_for_function("document.getElementById('dash').dataset.view==='home'")
    p.go_forward()
    p.wait_for_function("document.getElementById('dash').dataset.view==='year'")
    assert p.input_value("#dash-dom-select") == "career"   # 되돌아와도 분야가 유지됨
    ctx.close()


def test_range_year_pick_opens_year_page_and_back_returns_to_the_previous_year(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "r5")
    open_flow(p)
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
    open_flow(p)
    p.locator("#verdict .tl-node[data-year='2030']").click()
    p.select_option("#dash-dom-select", "wealth")
    assert h(p) == "#/year/2030/wealth"
    p.reload()                                                                   # 결과는 저장하지 않으므로 입력 화면이 나온다
    p.wait_for_selector("#date")
    assert p.is_visible("#f") and p.input_value("#y1") == "2030" and p.input_value("#date") == ""   # 연도는 주소에서, 출생 정보는 다시 입력
    assert h(p) == "#/year/2030/wealth"
    fill(p)
    p.click("#f button[type=submit]")
    p.wait_for_selector("#dash[data-view]", state="attached", timeout=60000)
    assert view(p) == "year" and p.inner_text("#h-concl") == "2030년 재물운의 흐름"
    assert p.input_value("#dash-dom-select") == "wealth"
    ctx.close()


def test_today_button_and_not_now_banner_use_the_clock(browser, one):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    p = ctx.new_page()
    p.clock.install(time=datetime(2027, 6, 1, 12, 0, 0))
    p.goto(one["base"] + "/consult.html")
    run(p, "r5", y1="2027")
    assert not p.is_visible(".dash-ctx .ctx-banner") and p.is_disabled("#dash-today") and p.inner_text("#dash-today") == "올해"   # 지금 보는 해가 올해
    open_flow(p)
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
        p.select_option("#dash-dom-select", b['domain'])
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
    p.select_option("#dash-dom-select", "career")
    assert p.locator("#dash-dom-panel .dp-head .chip").count() == 0 and p.locator("#dash .hero-tone:visible").count() == 1   # v12: 다른 분야의 판정도 위 큰 결론에 한 번만(패널에서 되풀이하지 않는다)
    assert "직업·승진운" in p.inner_text("#h-concl")
    ctx.close()


def test_basis_view_opens_the_evidence_and_keyboard_enter_on_links_moves_focus(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p)
    p.locator("#dash-open-basis").focus()
    p.keyboard.press("Enter")
    p.wait_for_function("document.getElementById('dash').dataset.view==='basis'")
    assert h(p) == "#/basis/2027" and p.evaluate("document.getElementById('dash-evidence').open") and p.is_visible("#dash-evidence")
    assert not p.is_visible("#dash .dash-domains")
    assert p.evaluate("document.activeElement.classList.contains('basis-h1')")    # 화면을 옮기면 그 화면의 보이는 1수준 제목으로 포커스
    p.go_back()
    p.wait_for_function("document.getElementById('dash').dataset.view==='home'")
    p.locator("#dash-open-year").focus()
    p.keyboard.press("Enter")
    p.wait_for_function("document.getElementById('dash').dataset.view==='year'")
    assert p.evaluate("document.activeElement.id==='h-concl'")                      # 연도 풀이: 화면의 1수준 제목으로 포커스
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


# ---------------------------------------------------------------- 2단계 검토 반영(음력 나이·2049 경로·긴 신호 목록)
AGE_CASES = [
    # (생일, 달력, 윤달, 보는 해, 기대 문구 또는 None=나이 표시 없음) — 엔진의 한 해(양력 1~12월) 기준 만 나이
    ("1984-06-15", False, False, "2027", "만 42~43세"),     # 생일이 해 중간
    ("1985-01-10", False, False, "2027", "만 41~42세"),     # 1월 생일
    ("1985-02-04", False, False, "2027", "만 41~42세"),     # 입춘 날 생일(입춘이 아니라 양력 해 기준으로 일관)
    ("1985-01-01", False, False, "2027", "만 42세"),        # 1월 1일 생일: 한 해 내내 같은 나이
    ("1984-12-20", True, False, "2027", None),             # 음력: 실제 양력 생일(1985-02-09)을 응답에서 얻을 수 없어 나이를 보이지 않는다
    ("1984-10-15", True, True, "2027", None),              # 음력 윤달 입력도 마찬가지
]


@pytest.mark.parametrize("date,lunar,leap,year,want", AGE_CASES)
def test_age_text_uses_the_calendar_year_and_never_guesses_for_lunar_input(browser, one, date, lunar, leap, year, want):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "year", year, date=date, lunar=lunar, leap=leap)
    line = p.inner_text(".dash-ctx .ctx-line")
    if want is None:
        assert "만 " not in line and "세" not in line, line
    else:
        assert want in line and "양력 1~12월 기준" in line, line                 # 기준을 화면에 밝힌다
    assert "1985" not in h(p) and "1984" not in h(p) and "12-20" not in h(p)    # 출생 정보는 주소에 없다
    ctx.close()


@pytest.mark.parametrize("date,lunar,year,want", [
    ("1984-06-15", "solar", 1984, "출생~만 0세"),     # 출생 연도(출생 전 부분은 '출생~')
    ("1985-12-31", "solar", 1985, "출생~만 0세"),     # 출생 연도, 연말 생일
    ("1985-01-01", "solar", 1985, "만 0세"),          # 1월 1일 생일은 출생 전 부분이 없다
    ("1984-06-15", "solar", 1983, ""),               # 출생 전 해는 나이를 쓰지 않는다
    ("2030-06-15", "solar", 2027, ""),
    ("1984-06-15", "solar", 1985, "만 0~1세"),
    ("1984-12-20", "lunar", 1985, ""),               # 음력은 생략
    ("1984-12-20", "lunar", 2027, ""),
])
def test_age_text_function_edges_including_the_birth_year(browser, one, date, lunar, year, want):
    """출생 연도·출생 전은 서버가 첫 대운 이전 해를 분석하지 못해(백엔드 한계) 화면으로는 만들 수 없으므로 함수를 직접 점검한다."""
    ctx, p, reqs, console = open_page(browser, one, "1440")
    p.evaluate("([d,c])=>{document.getElementById('date').value=d;document.getElementById('cal').value=c}", [date, lunar])
    assert p.evaluate("(y)=>window.MingliDash.ageText(y)", year) == want
    ctx.close()


@pytest.mark.parametrize("kind,span,start", [("r5", "2045–2049년", 2045), ("r10", "2040–2049년", 2040), ("year", "2049년", 2049)])
def test_year_route_2049_is_analyzed_with_a_range_that_stays_in_support_and_says_so(browser, one, kind, span, start):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, kind, "2027")
    p.evaluate("location.hash='#/year/2049'")
    p.wait_for_function(f"(document.getElementById('dash-span')||{{}}).textContent==={span!r}", timeout=60000)
    assert view(p) == "year" and p.inner_text("#h-concl") == "2049년의 흐름" and p.locator("#dash").count() == 1
    assert "오류" not in p.inner_text("#out") and "1901~2049 범위" not in p.inner_text("#out")
    if kind == "year":
        assert not p.is_visible(".dash-ctx .ctx-note")
    else:
        note = p.inner_text(".dash-ctx .ctx-note")                                # 기간을 바꾸면 화면에 알린다
        assert "2049년을 넘지 않도록" in note and f"{start}~2049년" in note
    ctx.close()


def test_range_end_prev_next_and_period_switch_stay_inside_support(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "r5", "2045")                                                          # 2045–2049(끝 경계)
    open_year(p)
    calls = []
    p.on("request", lambda r: calls.append(r.url) if "/oneshot/analyze" in r.url else None)
    p.click("#dash-next")                                                         # 더 갈 곳이 없으면 요청하지 않고 알린다
    p.wait_for_timeout(400)
    assert not calls and p.inner_text("#dash-span") == "2045–2049년" and p.locator("#dash").count() == 1
    assert "시작이 끝" in p.inner_text("#formsum")
    p.click("#dash-to10")                                                         # 10년으로 바꾸면 2040–2049 로 맞추고 알린다
    p.wait_for_function("(document.getElementById('dash-span')||{}).textContent==='2040–2049년'", timeout=60000)
    assert "2049년을 넘지 않도록" in p.inner_text(".dash-ctx .ctx-note")
    run_prev = p.locator("#dash-prev")
    run_prev.click()                                                              # 이전 해(2039–2048)는 범위 안
    p.wait_for_function("(document.getElementById('dash-span')||{}).textContent==='2039–2048년'", timeout=60000)
    ctx.close()


def test_failed_reanalysis_keeps_the_existing_result(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "year", "2027")
    open_year(p)
    before = p.inner_text("#h-concl")
    p.route("**/api/v1/oneshot/analyze", lambda route: route.fulfill(status=500, content_type="application/json", body=json.dumps({"detail": "서버 오류"})))
    p.click("#dash-next")
    p.wait_for_function("document.getElementById('busy') && /기존 결과는 그대로/.test(document.getElementById('busy').textContent)", timeout=30000)
    assert p.locator("#dash").count() == 1 and p.inner_text("#h-concl") == before   # 오류 화면으로 바뀌지 않는다
    assert p.is_visible("#dash .dash-conclusion") and p.is_visible("#dash-prev")
    ctx.close()


HOME_INPUTS = [
    # (생일, 음력, 기간, 성별, 설명) — 합성 명식 37개에서 신호(좋은 흐름/조심할 점) 개수가 극단인 것을 골랐다(2027년·전체 분야 기준)
    ("1984-12-20", True, "r5", "male", "검토에서 재현한 음력 입력(좋은 흐름이 길게)"),
    ("1984-12-20", True, "r10", "male", "같은 입력 10년 범위"),
    ("1968-04-02", False, "r5", "male", "좋은 흐름 4개 + 조심 1개(최대)"),
    ("2002-01-19", False, "r5", "female", "좋은 흐름 3개 + 조심 2개(조심할 점 최대)"),
    ("1972-08-02", False, "r5", "male", "신호 없음(변화 없음)"),
    ("1967-02-14", False, "r5", "female", "조심할 점만"),
    ("1968-10-04", False, "r10", "male", "조심할 점만·근거 부족"),
    ("1992-09-12", False, "year", "male", "단일 연도"),
]


@pytest.mark.parametrize("date,lunar,kind,gender,why", HOME_INPUTS)
def test_home_primary_action_is_above_the_fixed_bar_for_long_and_short_signal_lists(browser, one, date, lunar, kind, gender, why):
    ctx, p, reqs, console = open_page(browser, one, "360")
    run(p, kind, "2027", doms=None, date=date, lunar=lunar, gender=gender)                      # 모든 분야 → 신호가 가장 길게 나오는 조건
    assert view(p) == "home"
    r = p.evaluate("""()=>{const b=document.querySelector('#dash-open-year').getBoundingClientRect(),t=document.querySelector('.concl-text').getBoundingClientRect(),
        bar=document.querySelector('#dash-prev').getBoundingClientRect(),s=document.querySelector('.hero-signals');
        return {btnBottom:b.bottom,btnTop:b.top,textBottom:t.bottom,barTop:bar.top,sigs:s&&!s.hidden?s.querySelectorAll('dd').length:0,sigTop:s&&!s.hidden?s.getBoundingClientRect().top:null,w:document.documentElement.scrollWidth<=document.documentElement.clientWidth}}""")
    assert r["w"]
    assert r["textBottom"] <= r["btnTop"] and r["btnBottom"] <= r["barTop"], r  # 핵심 문장 → 주행동이 고정 바에 가리지 않고 보인다
    if r["sigTop"] is not None:
        assert r["btnBottom"] <= r["sigTop"], r                                  # 주행동이 신호 목록보다 앞(길어도 밀리지 않는다)
    p.click("#dash-open-year")
    p.wait_for_function("document.getElementById('dash').dataset.view==='year'")
    assert p.is_visible("#dash .hero-signals") or p.locator("#dash .hero-signals").count() == 1   # 연도 풀이에도 같은 신호가 있다(잘라내지 않는다)
    ctx.close()


# ---------------------------------------------------------------- 내용 보존 검사 확대(모든 분야 × 범위의 모든 연도)
def _blocks_of(v, year):
    return v["blocks"] if v["mode"] == "single" else v["detail"][str(year)]["blocks"]


def _wants(b):
    return [b["headline"]] + list(b.get("story") or []) + list(b.get("think") or []) + [re.sub(r"^다만\s*", "", c) for c in (b.get("counter") or [])]


@pytest.mark.parametrize("kind", ["year", "r5", "r10"])
def test_every_domain_and_every_year_of_the_range_keeps_the_engine_text(browser, one, kind):
    """선택 가능한 모든 분야(건강·사업·문서·부동산 등 포함) × 분석 범위의 모든 연도에서, 엔진이 준 머리 문장·본문·생각해 볼 점·반대 근거가
    연도 풀이 화면(접힘 포함)에 빠짐없이 있다. 한 번에 한 해·한 분야를 보이므로 해마다 분야 탭을 돌며 대조한다."""
    ctx, p, reqs, console = open_page(browser, one, "1440")
    box = {}
    p.on("response", lambda r: box.setdefault("j", r.json()) if "/oneshot/analyze" in r.url and r.request.method == "POST" else None)
    run(p, kind, "2027", doms=None)
    open_year(p)
    v = box["j"]["answer"]["verdict"]
    years = v["years"]
    n = {"year": 1, "r5": 5, "r10": 10}[kind]
    assert len(years) == n
    checked = 0
    domains_seen = set()
    for y in years:
        if kind != "year":
            p.locator(f"#verdict .tl-node[data-year='{y}']").click()
            p.wait_for_function(f"document.getElementById('h-concl').textContent.startsWith('{y}년')")   # v12: 분야를 골라 두었으면 제목에 분야 이름이 붙는다
        for b in _blocks_of(v, y):
            p.select_option("#dash-dom-select", b['domain'])
            page_text = nz(p.evaluate("document.getElementById('dash').textContent"))
            missing = [t for t in _wants(b) if t and nz(t) not in page_text]
            assert missing == [], (y, b["domain"], missing[:2])
            domains_seen.add(b["domain"])
            checked += 1
    assert len(domains_seen) >= 9 and "health_traditional" in domains_seen and "business" in domains_seen   # 건강·사업 등 나머지 분야가 실제로 포함됐다
    assert checked == n * len(domains_seen)
    ctx.close()
