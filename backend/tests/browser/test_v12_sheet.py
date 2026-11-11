"""v12 시기별 펼침 해설: 분야·연도 선택 → 해의 전체 해석 → 1~12월(절기 구간별) → 연간 상세 본문.
기대값은 화면 코드가 아니라 분석 응답(verdict.months·blocks)에서 독립 계산한다. 입력은 모두 가상 값."""
import json
import re
from calendar import monthrange

import pytest

from tests.browser.a11y_probe import probe
from tests.browser.test_oneshot_ui import fill, one, open_page  # noqa: F401  (fixture 재사용)
from tests.browser.test_v12_a11y import settle
from tests.browser.test_v12_screens import h, nz, run, view

pytestmark = pytest.mark.browser


def analyze_with_response(p, **kw):
    """run() 과 같고, 분석 응답(JSON)도 돌려준다."""
    with p.expect_response(lambda r: "/oneshot/analyze" in r.url and r.request.method == "POST", timeout=60000) as ri:
        run(p, doms=None, **kw)
    return ri.value.json()["answer"]


def goto_year(p, hash_):
    p.evaluate(f"location.hash={hash_!r}")
    p.wait_for_function("(document.getElementById('dash')||{dataset:{}}).dataset.view==='year' && document.querySelectorAll('.ps-period').length>0", timeout=60000)
    settle(p)


def expected_rows(items, year):
    """응답의 절기 구간 → 1~12월 행(월, 실제 적용 시작, 끝, 구간 번호). 화면 코드와 별개로 계산한다."""
    out = []
    for m in range(1, 13):
        a, b = f"{year}-{m:02d}-01", f"{year}-{m:02d}-{monthrange(year, m)[1]:02d}"
        for i, it in enumerate(items):
            if it["to"] < a or it["from"] > b:
                continue
            out.append((m, max(it["from"], a), min(it["to"], b), i))
    return out


def dom_rows(p):
    return p.evaluate("[...document.querySelectorAll('.ps-month')].flatMap(a=>[...a.querySelectorAll('.ps-period')].map(r=>[+a.dataset.month,r.dataset.from,r.dataset.to,+r.dataset.item]))")


def md(t):
    return f"{int(t[5:7])}월 {int(t[8:10])}일"


# ------------------------------------------------------------------ 구조와 날짜 경계
def test_all_twelve_months_and_every_period_are_visible_without_clicking_and_match_the_response(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    a = analyze_with_response(p, kind="r5")
    goto_year(p, "#/year/2027")
    items = a["verdict"]["months"]["2027"]["items"]
    exp = expected_rows(items, 2027)
    got = [tuple(r) for r in dom_rows(p)]
    assert got == exp, (got, exp)                                                                       # 모든 구간이 빠짐없이, 같은 달 안의 순서대로, 실제 적용 날짜로
    assert p.locator(".ps-month").count() == 12
    assert p.locator(".ps-month:visible").count() == 12 and p.locator(".ps-period:visible").count() == len(exp)   # 추가 클릭 없이 모두 보인다
    assert p.locator(".dash-sheet details, #dash-dom-panel details").count() == 0                         # 상세 해설을 접힘 안에 넣지 않는다
    for m in range(1, 13):                                                                              # 한 달의 날짜 구간은 1일부터 말일까지 겹침·빈틈이 없다
        rs = [r for r in got if r[0] == m]
        assert rs[0][1] == f"2027-{m:02d}-01" and rs[-1][2] == f"2027-{m:02d}-{monthrange(2027, m)[1]:02d}"
        for x, y in zip(rs, rs[1:]):
            assert (int(y[1][8:]) - int(x[2][8:])) == 1, (x, y)
    # 날짜 글자와 해설이 같은 행에 묶여 있다: 각 행의 날짜 글자는 그 행의 구간 날짜, 해설은 그 구간의 값
    for (m, f, t, i) in exp:
        row = p.locator(f".ps-period[data-from='{f}'][data-item='{i}']")
        txt = row.locator(".ps-date strong").inner_text()
        assert txt == (md(f) if f == t else f"{md(f)} ~ {md(t)}"), txt
        it = items[i]
        assert it["pillar_ko"] + "월" in row.locator(".ps-rel").inner_text()
        cut = f != it["from"] or t != it["to"]
        sub = row.locator(".ps-date").inner_text()
        if f != it["from"] or cut:
            assert it["span"] in sub or "이 해에 속하는 부분" in sub or "이어지는 같은 구간" in sub, sub     # 잘라 보인 날짜와 원래 구간을 구분해 적는다
    assert "월별 행동 해설도 제공하지 않습니다" in p.inner_text(".dash-sheet")                                # 제공하지 않는 것을 말한다
    ctx.close()


def test_domain_and_year_selects_update_every_part_and_the_url_and_keep_focus(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    a = analyze_with_response(p, kind="r5")
    goto_year(p, "#/year/2027")
    doms = a["verdict"]["detail"]["2027"]["blocks"]
    names = {b["domain"]: b["name"] for b in doms}
    p.focus("#dash-dom-select")
    for d in [x for x in names if x != "overall"][:3]:
        p.select_option("#dash-dom-select", d)
        settle(p)
        assert p.evaluate("document.activeElement.id") == "dash-dom-select"                             # 갱신 뒤에도 포커스가 선택 상자에 남는다
        assert h(p) == f"#/year/2027/{d}"
        assert p.inner_text("#dash-dom-panel .dp-head h3") == names[d]
        assert names[d] in p.inner_text(".ps-grid-head")
        items = a["verdict"]["months"]["2027"]["items"]
        for (m, f, t, i) in expected_rows(items, 2027):                                                 # 모든 행: 선택 분야의 변화만(다른 분야 문장 없이)
            want = [c["text"] for c in (items[i].get("changes") or {}).get(d, [])]
            li = p.locator(f".ps-period[data-from='{f}'][data-item='{i}'] .ps-prose li").all_inner_texts()
            assert li == want, (d, f, li, want)
            if not want:
                assert "달라지는 구조가 확인되지 않았습니다" in p.locator(f".ps-period[data-from='{f}'][data-item='{i}'] .ps-prose").inner_text()
    p.focus("#dash-year-select")
    p.select_option("#dash-year-select", "2029")
    settle(p)
    assert h(p).startswith("#/year/2029") and p.inner_text(".sheet-h") == "2029년 시기별 상세 해설"
    assert p.evaluate("document.activeElement.id") == "dash-year-select"
    got = [tuple(r) for r in dom_rows(p)]
    assert got == expected_rows(a["verdict"]["months"]["2029"]["items"], 2029)
    ctx.close()


def test_overall_lists_every_domain_a_change_belongs_to_and_never_mixes_segments(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    a = analyze_with_response(p, kind="r5")
    goto_year(p, "#/year/2027")
    names = {b["domain"]: b["name"] for b in a["verdict"]["detail"]["2027"]["blocks"]}
    items = a["verdict"]["months"]["2027"]["items"]
    for (m, f, t, i) in expected_rows(items, 2027):
        by = {}
        for dk, lst in (items[i].get("changes") or {}).items():
            for c in lst:
                by.setdefault(c["text"], []).append(names.get(dk, dk))
        want = [f"{tx} — {'·'.join(ns)} 관련" for tx, ns in by.items()]
        assert p.locator(f".ps-period[data-from='{f}'][data-item='{i}'] .ps-prose li").all_inner_texts() == want
    ctx.close()


# ------------------------------------------------------------------ 본문 보존
def test_annual_detail_keeps_every_body_think_counter_and_why_text_visible(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    a = analyze_with_response(p, kind="r5")
    goto_year(p, "#/year/2027")
    blocks = a["verdict"]["detail"]["2027"]["blocks"]
    for b in blocks:
        p.select_option("#dash-dom-select", b["domain"])
        settle(p)
        shown = nz(p.inner_text("#dash-dom-panel") + p.inner_text("#dash-year-panel") + p.inner_text(".dash-conclusion"))   # 종합운의 머리 문장은 위 해 전체 해석(핵심 결론)에 이미 있다
        w = b.get("why") or {}
        texts = [b.get("headline", "")] + list(b.get("story") or []) + list(b.get("think") or []) + list(b.get("counter") or []) + list(w.get("against") or [])
        miss = [t for t in texts if t and nz(t)[:24] not in shown]
        assert not miss, (b["domain"], miss[:3])
        assert p.locator("#dash-dom-panel details:not([open])").count() == 0
    ctx.close()


# ------------------------------------------------------------------ 반응형 배치·글자 기준
def geometry(p):
    return p.evaluate("""(()=>{
      const r=e=>e.getBoundingClientRect(), q=s=>document.querySelector(s);
      const row=q('.ps-period'), d=row.querySelector('.ps-date'), pr=row.querySelector('.ps-prose'), rl=row.querySelector('.ps-rel'), mt=row.closest('.ps-month').querySelector('.ps-month-title');
      const hd=[...document.querySelectorAll('.ps-grid-head span')].map(e=>Math.round(r(e).left));
      const cs=e=>getComputedStyle(e);
      return {mt:[r(mt).left,r(mt).top], d:[r(d).left,r(d).top], pr:[r(pr).left,r(pr).top,r(pr).width], rl:[r(rl).left,r(rl).top,r(rl).width], hd,
        headShown: cs(q('.ps-grid-head')).display!=='none', fs:parseFloat(cs(pr.querySelector('li,p')).fontSize), lh:parseFloat(cs(pr.querySelector('li,p')).lineHeight),
        dateFs:parseFloat(cs(d.querySelector('strong')).fontSize), h2:parseFloat(cs(q('.sheet-h')).fontSize), over:document.documentElement.scrollWidth-document.documentElement.clientWidth}})()""")


@pytest.mark.parametrize("w", [1440, 1000])
def test_wide_layout_aligns_four_columns_with_the_header(browser, one, w):
    ctx = browser.new_context(viewport={"width": w, "height": 900})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    run(p, "r5", "2027", doms=None)
    goto_year(p, "#/year/2027")
    g = geometry(p)
    assert g["headShown"] and len(g["hd"]) == 4
    assert abs(g["mt"][0] - g["hd"][0]) <= 1 and abs(g["d"][0] - g["hd"][1]) <= 1 and abs(g["pr"][0] - g["hd"][2]) <= 1 and abs(g["rl"][0] - g["hd"][3]) <= 1, g   # 열 머리와 칸이 같은 x
    assert g["d"][1] == g["pr"][1] == g["rl"][1]                                                          # 같은 행은 위가 같다
    assert g["pr"][2] >= 280 and g["rl"][2] >= 240                                                        # 열이 지나치게 좁아지지 않는다
    assert g["fs"] >= 16 and g["lh"] / g["fs"] >= 1.8 and g["dateFs"] >= 14 and g["over"] <= 0
    assert abs(g["h2"] - 32) <= 1   # 시기별 상세 해설 제목
    ctx.close()


@pytest.mark.parametrize("w", [999, 768, 640])
def test_medium_layout_stacks_relations_under_the_change_and_hides_the_head(browser, one, w):
    ctx = browser.new_context(viewport={"width": w, "height": 900})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    run(p, "r5", "2027", doms=None)
    goto_year(p, "#/year/2027")
    g = geometry(p)
    assert not g["headShown"]                                                                             # 열 이름은 각 칸 위의 이름으로 대신한다
    assert g["pr"][0] > g["d"][0] and g["pr"][1] == g["d"][1] and g["rl"][1] > g["pr"][1] and g["rl"][0] == g["pr"][0]
    assert g["pr"][2] >= 300 and g["fs"] >= 16 and g["over"] <= 0
    assert p.locator(".ps-lab").first.is_visible()
    ctx.close()


@pytest.mark.parametrize("w", [639, 360, 320])
def test_narrow_layout_reads_in_period_order_in_one_column(browser, one, w):
    ctx = browser.new_context(viewport={"width": w, "height": 800})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    run(p, "r5", "2027", doms=None)
    goto_year(p, "#/year/2027")
    g = geometry(p)
    assert g["mt"][1] < g["d"][1] < g["pr"][1] < g["rl"][1]                                               # 월 → 날짜 → 변화 → 관계
    assert g["d"][0] == g["pr"][0] == g["rl"][0] and g["pr"][2] >= w - 40
    assert g["fs"] >= 16 and g["lh"] / g["fs"] >= 1.8 and g["dateFs"] >= 14 and g["over"] <= 0, g
    assert abs(g["h2"] - 26) <= 1
    ctx.close()


@pytest.mark.parametrize("w", [1440, 360, 320])
def test_year_screen_passes_the_measured_rules_at_every_width(browser, one, w):
    ctx = browser.new_context(viewport={"width": w, "height": 900})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    run(p, "r5", "2027", doms=None)
    goto_year(p, "#/year/2027")
    r = probe(p)
    problems = [(k, it) for k in ("touch", "covered", "label", "small", "contrast") for it in r[k]]
    assert problems == [] and not r["overflow"], problems[:8]
    ctx.close()


# ------------------------------------------------------------------ 맥락·상태
def test_period_question_button_sets_and_clears_the_consult_context(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    a = analyze_with_response(p, kind="r5")
    goto_year(p, "#/year/2027")
    items = a["verdict"]["months"]["2027"]["items"]
    f, i = expected_rows(items, 2027)[3][1], expected_rows(items, 2027)[3][3]
    btn = p.locator(f".ps-period[data-from='{f}'][data-item='{i}'] .ps-ask")
    assert btn.get_attribute("aria-pressed") == "false"
    btn.click()
    assert btn.get_attribute("aria-pressed") == "true" and p.evaluate("document.activeElement.className") == "ps-ask"
    assert p.evaluate("window.MingliSel.month") == items[i]["from"] and p.evaluate("window.MingliSel.year") == 2027
    assert items[i]["span"] in p.inner_text("#ctxline")
    p.select_option("#dash-year-select", "2028")                                                          # 해를 바꾸면 구간 선택은 풀린다(연도·분야 기준으로 돌아간다)
    settle(p)
    assert p.evaluate("window.MingliSel.month") is None and "2028" in p.inner_text("#ctxline")
    ctx.close()


def test_saved_result_without_months_explains_instead_of_showing_empty_rows(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")

    def strip(route):
        resp = route.fetch()
        body = resp.json()
        ((body.get("answer") or {}).get("verdict") or {}).pop("months", None)
        route.fulfill(response=resp, json=body)

    p.route("**/api/v1/oneshot/analyze", strip)
    run(p, "r5", "2027", doms=None)
    p.evaluate("location.hash='#/year/2027'")
    p.wait_for_function("document.querySelector('.dash-sheet')&&document.querySelector('.dash-sheet').dataset.state==='none'")
    assert "월별 흐름이 들어 있지 않습니다" in p.inner_text(".dash-sheet")
    assert p.locator(".ps-period").count() == 0 and "제공하지 않습니다" not in p.inner_text(".dash-sheet")      # 없는 데이터를 '제공 안 함'으로 흉내 내지 않는다
    assert p.inner_text("#dash-dom-panel").strip()                                                         # 연간 본문은 그대로 읽힌다
    ctx.close()


def test_sheet_is_not_on_home_basis_or_life(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "r5", "2027", doms=None)
    for hsh in ("#/home/2027", "#/basis/2027"):
        p.evaluate(f"location.hash={hsh!r}")
        p.wait_for_function(f"(document.getElementById('dash')||{{dataset:{{}}}}).dataset.view==={hsh.split('/')[1]!r}")
        assert not p.locator(".dash-sheet").is_visible() and not p.locator(".ps-controls").is_visible()
    ctx.close()


# ------------------------------------------------------------------ 키보드·강제 색상·확대(모사)
def test_keyboard_reaches_selects_then_period_buttons_in_order_with_a_visible_focus_indicator(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    analyze_with_response(p, kind="r5")
    goto_year(p, "#/year/2027")
    stops = p.evaluate("""[...document.querySelectorAll('.dash-sheet a[href],.dash-sheet button,.dash-sheet select,.dash-sheet input,.dash-sheet [tabindex]')].filter(e=>e.tabIndex>=0).map(e=>e.className||e.tagName)""")
    assert stops and set(stops) == {"ps-ask"}                                                              # 해설 영역의 정지점은 '이 구간으로 질문하기' 버튼뿐(날짜·본문은 읽기 전용, 숨은 정지점 없음)
    assert len(stops) == p.locator(".ps-period").count()
    p.focus("#dash-dom-select")
    p.keyboard.press("Tab")
    assert p.evaluate("document.activeElement.id") == "dash-year-select"                                    # 분야 → 연도 순서
    for i in range(p.locator(".ps-ask").count()):
        p.locator(".ps-ask").nth(i).focus()
        ring = p.evaluate("(()=>{const c=getComputedStyle(document.activeElement);return [c.outlineStyle,parseFloat(c.outlineWidth),c.boxShadow]})()")
        assert (ring[0] != "none" and ring[1] >= 2) or ring[2] != "none", (i, ring)                           # 포커스 윤곽이 보인다
    p.focus("#dash-dom-select")
    ring = p.evaluate("(()=>{const c=getComputedStyle(document.activeElement);return [c.outlineStyle,parseFloat(c.outlineWidth),c.boxShadow]})()")
    assert (ring[0] != "none" and ring[1] >= 2) or ring[2] != "none", ring
    ctx.close()


@pytest.mark.parametrize("w", [720, 320])
def test_sheet_in_forced_colors_and_zoom_simulation_has_no_overflow_and_keeps_the_selection_visible(browser, one, w):
    """200% 확대(1440px → 720px)·400% 재배치(1280px → 320px)는 같은 CSS 폭을 쓰는 모사다(실제 브라우저 확대 조작이 아니다)."""
    ctx = browser.new_context(viewport={"width": w, "height": 900}, forced_colors="active")
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    run(p, "r5", "2027", doms=None)
    goto_year(p, "#/year/2027")
    assert not p.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
    p.locator(".ps-ask").nth(2).click()
    ring = p.evaluate("(()=>{const c=getComputedStyle(document.querySelector('.ps-period.sel'));return [c.outlineStyle,parseFloat(c.outlineWidth)]})()")
    assert ring[0] != "none" and ring[1] >= 2, ring                                                        # 선택한 구간은 강제 색상에서도 윤곽으로 구분
    assert "선택됨" in p.locator(".ps-period.sel .ps-ask").first.inner_text()                                    # 글자로도 구분(색만으로 전달하지 않는다)
    ctx.close()


# ------------------------------------------------------------------ 선택 분야 일치·배치 순서·접근성 연결(검토 지적 3건)
LABELS = {"opportunity": "기회", "cautious": "주의", "mixed": "양면", "thin": "근거 부족", "quiet": "변화 없음", "steady": "안정", "balance": "균형"}
SYM = {"opportunity": "▲", "cautious": "▽", "mixed": "◆", "thin": "?", "quiet": "–", "steady": "●", "balance": "○"}


def test_big_conclusion_follows_the_selected_domain_and_home_stays_overall(browser, one):
    """가족운을 골랐는데 위에 종합운 결론('기회')이 나오던 문제: 큰 결론·판정·보조 설명이 선택 분야와 같아야 한다(홈의 종합운은 그대로)."""
    ctx, p, reqs, console = open_page(browser, one, "360")
    a = analyze_with_response(p, kind="r5")
    goto_year(p, "#/year/2027")
    for y in (2027, 2029):
        p.select_option("#dash-year-select", str(y))
        settle(p)
        for b in a["verdict"]["detail"][str(y)]["blocks"]:
            p.select_option("#dash-dom-select", b["domain"])
            settle(p)
            title = f"{y}년" + ("" if b["domain"] == "overall" else f" {b['name']}") + "의 흐름"
            assert p.inner_text("#h-concl") == title, (y, b["domain"])
            assert LABELS[b["tone"]] in p.inner_text(".hero-tone") and SYM[b["tone"]] in p.inner_text(".hero-tone"), (y, b["domain"], b["tone"], p.inner_text(".hero-tone"))
            assert nz(p.inner_text(".concl-text") + p.inner_text(".hero-sub")) == nz(b["headline"]), (y, b["domain"])   # 선택 분야의 머리 문장 그대로(새 문장 없음)
            assert p.locator("#dash-dom-panel .dp-head h3").inner_text() == b["name"]
            assert p.locator("#dash-dom-panel .dp-headline").count() == 0                                          # 같은 머리 문장을 아래에서 되풀이하지 않는다
    p.select_option("#dash-dom-select", "family")
    settle(p)
    p.evaluate("location.hash='#/home/2027'")
    p.wait_for_function("(document.getElementById('dash')||{dataset:{}}).dataset.view==='home'")
    settle(p)
    ov = next(b for b in a["verdict"]["detail"]["2027"]["blocks"] if b["domain"] == "overall")
    assert p.inner_text("#h-concl") == "2027년의 흐름" and nz(p.inner_text(".concl-text")) in nz(ov["headline"])   # 홈은 분야를 골라 둬도 종합운
    ctx.close()


@pytest.mark.parametrize("w", [1440, 360])
def test_reading_order_is_selected_domain_then_monthly_detail_then_general_reading_and_evidence(browser, one, w):
    ctx = browser.new_context(viewport={"width": w, "height": 900})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    run(p, "r5", "2027", doms=None)
    goto_year(p, "#/year/2027/family")
    tops = p.evaluate("['.ps-controls','.dash-conclusion','.dash-domains','.dash-sheet','.dash-yearall','.dash-changes','.dash-flow','#dash-evidence'].map(s=>document.querySelector(s).getBoundingClientRect().top+scrollY)")
    assert tops == sorted(tops), tops                                                                       # 선택 → 선택 분야 결론 → 연간 상세 → 월별 → 종합 해석·변화 → 다른 해 → 근거
    dom_top, sheet_top = tops[2], tops[3]
    assert dom_top < sheet_top
    ctx.close()


def test_monthly_rows_make_the_change_the_main_text_and_the_common_relation_secondary_with_one_shared_guide(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    a = analyze_with_response(p, kind="r5")
    goto_year(p, "#/year/2027")
    guide = p.locator(".dash-sheet .ps-guide")
    assert guide.is_visible() and "읽는 방법" in guide.inner_text() and "위 글자는 하늘 기운" in guide.inner_text()   # 반복되는 용어 설명은 한 번, 항상 보이게
    items = a["verdict"]["months"]["2027"]["items"]
    for r in p.locator(".ps-period").all():
        gi = r.locator(".ps-gi").inner_text()
        assert "위 글자는" not in gi and "으로 작용합니다" not in gi                                       # 행마다 같은 설명 문장을 되풀이하지 않는다
        i = int(r.get_attribute("data-item"))
        it = items[i]
        assert it["pillar_ko"] + "월" in gi and it["stem_el"] in gi and it["branch_el"] in gi and it["god"] in gi   # 사실(월 기운·성격)은 보존
    fs = p.evaluate("(()=>{const q=s=>parseFloat(getComputedStyle(document.querySelector(s)).fontSize);return [q('.ps-prose li, .ps-prose p'),q('.ps-rel .ps-gi'),q('.ps-rel li')]})()")
    assert fs[0] == 16 and 14 <= fs[1] < fs[0] and 14 <= fs[2] < fs[0], fs                                 # 변화(본문 16px) > 공통 관계(보조, 14px 이상)
    ctx.close()


def test_every_aria_reference_points_to_an_element_that_exists_for_every_domain(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    a = analyze_with_response(p, kind="r5")
    goto_year(p, "#/year/2027")
    for b in a["verdict"]["detail"]["2027"]["blocks"]:
        p.select_option("#dash-dom-select", b["domain"])
        settle(p)
        miss = p.evaluate(r"""[...document.querySelectorAll('#dash [aria-labelledby],#dash [aria-controls],#dash [aria-describedby]')].flatMap(e=>
          ['aria-labelledby','aria-controls','aria-describedby'].flatMap(k=>(e.getAttribute(k)||'').split(/\s+/).filter(Boolean).filter(id=>!document.getElementById(id)).map(id=>k+'→'+id)))""")
        assert miss == [], (b["domain"], miss)
        assert p.evaluate("document.getElementById(document.getElementById('dash-dom-panel').getAttribute('aria-labelledby')).textContent") == b["name"]   # 본문 영역의 이름 = 분야 제목
        assert p.evaluate("new Set([...document.querySelectorAll('#dash [id]')].map(e=>e.id)).size === document.querySelectorAll('#dash [id]').length")   # id 중복 없음
    ctx.close()
