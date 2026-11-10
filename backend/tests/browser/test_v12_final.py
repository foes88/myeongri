"""v12 최종 구현 검증: 홈 축약, 내 사주·근거(원국·계산 상태), PC 비례 대운 띠, 화면 간 흐름·반응형 경계·강제 색상·확대 모사·호출 수.
기대값은 화면 코드가 아니라 응답 데이터(analysis/periods·분석 응답)와 독립 계산, 사용자 행동에서 잡는다. 입력은 모두 가상 값."""
import json
import re
from datetime import date, datetime, timedelta

import pytest

from tests.browser.a11y_probe import probe
from tests.browser.test_oneshot_ui import fill, one, open_page  # noqa: F401  (fixture 재사용)
from tests.browser.test_v12_a11y import settle, show
from tests.browser.test_v12_life import BODY, dot, expected, goto, open_life
from tests.browser.test_v12_screens import h, nz, run, view

pytestmark = pytest.mark.browser
STEM_KO = dict(zip("甲乙丙丁戊己庚辛壬癸", ["갑", "을", "병", "정", "무", "기", "경", "신", "임", "계"]))
STEM_EL = dict(zip("甲乙丙丁戊己庚辛壬癸", ["나무", "나무", "불", "불", "흙", "흙", "쇠", "쇠", "물", "물"]))
BR_KO = dict(zip("子丑寅卯辰巳午未申酉戌亥", ["자", "축", "인", "묘", "진", "사", "오", "미", "신", "유", "술", "해"]))
BR_EL = dict(zip("子丑寅卯辰巳午未申酉戌亥", ["물", "흙", "나무", "나무", "흙", "불", "불", "쇠", "쇠", "물", "흙", "물"]))


def counter(p):
    """periods·analyze 호출 수를 센다(페이지 요청 기준)."""
    c = {"periods": 0, "analyze": 0}

    def on(r):
        if "/analysis/periods" in r.url:
            c["periods"] += 1
        elif "/oneshot/analyze" in r.url and r.method == "POST":
            c["analyze"] += 1
    p.on("request", on)
    return c


# ------------------------------------------------------------------ 홈
def test_home_has_no_life_prefetch_and_shows_the_period_only_when_data_is_already_there(browser, one):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    p = ctx.new_page()
    p.clock.install(time=datetime(2026, 11, 10, 12, 0))
    p.goto(one["base"] + "/consult.html")
    c = counter(p)
    run(p, "r5", "2027")
    p.wait_for_timeout(1500)
    assert c["periods"] == 0                                                                      # 홈을 위해 인생 전체를 선조회하지 않는다
    assert "갑술 대운" not in p.inner_text(".dash-ctx")                                            # 받아 둔 데이터가 없으면 대운을 말하지 않는다
    open_life(p)                                                                                  # 시기 화면을 처음 열 때 한 번 조회(출생 해~2049를 10개 연도씩 7회)
    p.wait_for_selector(".dash-life .life-aside .v12-list")
    assert c["periods"] == 7, c
    p.click("#dash .dash-views a[data-view=home]")
    p.wait_for_function("(document.getElementById('dash')||{dataset:{}}).dataset.view==='home'")
    ctxline = p.inner_text(".dash-ctx .ctx-line")                                                # 이제 받아 둔 데이터가 있으므로 이 해가 속한 대운을 보인다
    assert "이 해는 갑술 대운 안에 있습니다(2021.10.02 ~ 2031.10.01)" in ctxline, ctxline
    assert c["periods"] == 7                                                                      # 홈 복귀로 다시 조회하지 않는다
    ctx.close()


def test_home_names_both_periods_in_a_turn_year_and_never_invents_a_period(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    c = counter(p)
    run(p, "r5", "2027")
    open_life(p)
    p.wait_for_selector(".dash-life .life-aside .v12-list")
    p.evaluate("location.hash='#/home/2031'")                                                     # 2031년: 갑술 → 을해 교체 해(분석 범위 안)
    p.wait_for_function("(document.getElementById('dash')||{dataset:{}}).dataset.view==='home' && /2031/.test(document.getElementById('h-concl').textContent)")
    assert "이 해에 갑술 대운에서 을해 대운으로 바뀝니다" in p.inner_text(".dash-ctx .ctx-line")
    assert c["periods"] == 7
    ctx.close()


@pytest.mark.parametrize("w,hh", [(320, 700), (360, 800), (768, 1024), (1440, 900)])
def test_home_first_screen_has_title_sentence_and_both_actions_without_shrinking_text(browser, one, w, hh):
    ctx = browser.new_context(viewport={"width": w, "height": hh})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    run(p, "r5", "2027", doms=None, date="1968-04-02")                                            # 신호가 길게 나오는 합성 명식(전체 분야)
    r = p.evaluate("""()=>{const q=s=>document.querySelector(s).getBoundingClientRect();const bar=document.querySelector('#dash-prev');
        const fs=parseFloat(getComputedStyle(document.querySelector('.concl-text')).fontSize);
        return {sent:q('.concl-text').bottom,a1:q('#dash-open-year'),a2:q('#dash-open-life'),barTop:bar&&getComputedStyle(bar).position==='fixed'?bar.getBoundingClientRect().top:innerHeight,vh:innerHeight,fs:fs}}""")
    assert r["sent"] <= r["barTop"] and r["a1"]["bottom"] <= r["barTop"], r                       # 핵심 문장과 주요 행동이 고정 바에 가리지 않고 한 화면 안
    assert r["a2"]["bottom"] <= r["barTop"] + 60 or w >= 768, r                                    # 보조 행동도 곧바로 닿는다(모바일은 스크롤 한 번 이내)
    assert r["fs"] >= 22, r                                                                       # 글자를 줄여 맞추지 않았다(핵심 문장 22px 이상)
    assert p.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    t = p.inner_text(".dash-ctx") + " " + p.inner_text("#h-concl")
    assert t.count("2027") == 1, t                                                                # 연도 표기를 되풀이하지 않는다(제목에 한 번)
    ctx.close()


def test_home_shows_the_sentence_before_notices_and_keeps_notices_findable(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "360")
    run(p, "year", "2027")
    top = p.evaluate("""()=>{const t=s=>{const e=document.querySelector(s);return e?e.getBoundingClientRect().top+scrollY:null};return {sent:t('.concl-text'),once:t('#cover'),status:t('#status'),acct:t('#acct')}}""")
    assert top["sent"] < top["once"] and top["sent"] < top["status"] < top["acct"], top           # 일회성 안내·계산 상태·저장은 핵심 문장 아래
    assert "저장되지 않는 일회성 분석" in p.inner_text("#cover") and "계산 상태" in p.inner_text("#status summary")   # 필요한 안내는 그대로 있다
    ctx.close()


# ------------------------------------------------------------------ 내 사주·근거
def pillars_from(p, kind, **kw):
    box = {}
    p.on("response", lambda r: box.setdefault("j", r.json()) if "/oneshot/analyze" in r.url and r.request.method == "POST" else None)
    run(p, kind, "2027", **kw)
    return box["j"]["precommit"]["pillars"]


@pytest.mark.parametrize("with_time", [True, False])
@pytest.mark.parametrize("w,hh", [(1440, 900), (360, 800)])
def test_basis_screen_shows_the_four_pillars_with_readings_and_states_missing_time_honestly(browser, one, with_time, w, hh):
    ctx = browser.new_context(viewport={"width": w, "height": hh})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    box = {}
    p.on("response", lambda r: box.setdefault("j", r.json()) if "/oneshot/analyze" in r.url and r.request.method == "POST" else None)
    fill(p, date="1984-06-15", time_="10:00" if with_time else "")
    p.fill("#y1", "2027")
    p.select_option("#pk", "year")
    p.click("#f button[type=submit]")
    p.wait_for_selector("#dash[data-view]", state="attached", timeout=60000)
    P = box["j"]["precommit"]["pillars"]
    assert ("hour" in P) == with_time                                                             # 응답의 사실: 시각을 모르면 시주가 없다
    show(p, "#/basis/2027")
    sec = p.locator(".basis-saju")
    assert sec.is_visible() and sec.locator("table.pillars").count() == 1
    cells = sec.locator("table.pillars tbody td").all_inner_texts()
    for key in ("year", "month", "day"):
        stem, branch = P[key][0], P[key][1]
        txt = nz(sec.inner_text())
        assert P[key] in txt.replace("—", "") or (stem in txt and branch in txt)
        assert any(stem in c and STEM_KO[stem] in c and STEM_EL[stem] + "기운" in nz(c) for c in cells), (key, cells)   # 한자 + 한글 독음 + 오행 이름
        assert any(branch in c and BR_KO[branch] in c and BR_EL[branch] + "기운" in nz(c) for c in cells), (key, cells)
        assert f"{P[key]} — {STEM_KO[stem]}{BR_KO[branch]}." in sec.locator("dl.saju-read").inner_text().replace("\n", " ") or f"{STEM_KO[stem]}{BR_KO[branch]}" in sec.locator("dl.saju-read").inner_text()
    if with_time:
        assert "hour" in P and "출생 시각을 입력하지 않아" not in sec.inner_text()
        assert not [c for c in cells if c.strip() == "미상"]
    else:
        assert "출생 시각을 입력하지 않아 태어난 시각의 기둥은 계산하지 않았습니다" in sec.inner_text()
        assert len([c for c in cells if c.strip() == "미상"]) == 2                                  # 시주 칸(하늘·땅)이 '미상'으로 정직하게 표시
    me = sec.locator(".me-tag")                                                                   # '나의 중심'은 색이 아니라 글자로 구분
    assert me.count() == 1 and "나의 중심" in me.inner_text()
    assert "나의 중심은 태어난 날의 하늘 글자" in sec.inner_text() and "사람의 우열을 가리는 뜻이 아닙니다" in sec.inner_text()
    ctx.close()


def test_basis_roles_are_separated_and_calc_status_is_not_repeated(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "year", "2027")
    assert p.is_visible("#status summary")                                                        # 다른 화면에서는 계산 상태 한 줄이 아래에 있다
    show(p, "#/basis/2027")
    heads = p.eval_on_selector_all(".basis-saju h2", "els=>els.map(e=>e.textContent)")
    assert heads == ["내 사주(네 기둥)", "계산 상태", "해석의 근거와 한계"], heads            # 원국 · 계산 상태 · 근거와 한계의 역할을 구분
    assert not p.is_visible("#status")                                                            # 같은 내용을 근거 화면에서 두 번 보이지 않는다
    visible = p.inner_text("#dash")
    assert visible.count("계산 상태: 참고할 수 있습니다") == 1
    txt = p.inner_text(".basis-saju")
    for bad in ("강한 사주", "약한 사주", "길한", "흉한", "점수", "좋은 사주", "나쁜 사주"):         # 오행·원국을 강약·길흉으로 말하지 않는다
        assert bad not in txt, bad
    assert "숫자는 글자 수일 뿐" in p.evaluate("document.getElementById('dash-evidence').textContent")   # 오행 개수의 한계 문구는 그대로
    ctx.close()


def test_old_results_without_new_fields_still_render_the_basis_screen(browser, one):
    """구버전 저장 결과 모사: 응답의 precommit 에서 네 기둥·계산 상태가 빠져 있어도 근거 화면이 깨지지 않고 기존 내용을 읽을 수 있다."""
    ctx, p, reqs, console = open_page(browser, one, "1440")

    def strip(route):
        r = route.fetch()
        j = r.json()
        j["precommit"].pop("pillars", None)
        j["precommit"].pop("calc", None)
        route.fulfill(response=r, json=j)
    p.route("**/api/v1/oneshot/analyze", strip)
    run(p, "year", "2027")
    show(p, "#/basis/2027")
    assert p.evaluate("document.getElementById('dash-evidence').open") and p.is_visible("#dash-evidence")   # 근거 내용은 그대로 읽힌다
    assert not p.is_visible(".basis-saju")                                                       # 없는 정보로 표를 꾸미지 않는다
    assert "예측하거나 보장" in p.inner_text("#dash-evidence")
    assert not [c for c in console if "PAGEERROR" in c]
    ctx.close()


# ------------------------------------------------------------------ PC 비례 대운 띠
def band(p):
    return p.evaluate("""()=>[...document.querySelectorAll('.life-band .band-seg')].map(e=>{const r=e.getBoundingClientRect();return {order:+e.dataset.order,w:r.width,h:r.height,cls:e.className,text:e.innerText.replace(/\\s+/g,' '),
        borderRight:getComputedStyle(e,'::after').borderRightStyle}})""")


def test_band_widths_follow_real_dates_and_flags_mark_now_selection_and_cut_end(browser, one):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    p = ctx.new_page()
    p.clock.install(time=datetime(2026, 11, 10, 12, 0))
    p.goto(one["base"] + "/consult.html")
    run(p, "year", "2027")
    exp = expected(one["base"])
    open_life(p)
    p.wait_for_selector(".life-band .band-seg")
    segs = band(p)
    total = sum(s["w"] for s in segs)
    d0 = date(1984, 1, 1)
    d1 = date.fromisoformat(exp["last_date"]) + timedelta(days=1)
    days = [((exp["periods"][0]["start"]) - d0).days]
    for e in exp["periods"]:
        end = (e["end"] + timedelta(days=1)) if e["end"] else d1                                  # 마지막 구간은 조회 끝에서 잘린다(시작+10년이 아님)
        days.append((end - e["start"]).days)
    span = (d1 - d0).days
    assert len(segs) == len(days) == len(exp["periods"]) + 1
    for s, dd in zip(segs, days):
        assert abs(s["w"] / total - dd / span) < 0.0015, (s, dd / span)                           # 폭 = 실제 일수 비례(최소 폭 보정 없음)
    assert len({round(s["h"]) for s in segs}) == 1                                               # 높이는 모두 같다(높낮이·점수 그래프가 아니다)
    assert "pre" in segs[0]["cls"] and "계산 안 함" in segs[0]["text"]                            # 초년 미계산 구간
    cur = next(e for e in exp["periods"] if e["start"] <= date(2026, 11, 10) and (e["end"] is None or date(2026, 11, 10) <= e["end"]))
    cur_seg = next(s for s in segs if s["order"] == cur["order"])
    assert "지금" in cur_seg["text"] and "선택" in cur_seg["text"] and "cur" in cur_seg["cls"] and "sel" in cur_seg["cls"]   # 지금·선택은 글자로도
    last = segs[-1]
    assert "clip" in last["cls"] and "조회 끝에서 잘림" in last["text"] and last["borderRight"] == "dashed"   # 잘린 구간은 완전한 대운처럼 보이지 않는다
    now_x = p.evaluate("(()=>{const m=document.querySelector('.band-now'),b=document.querySelector('.life-band');const r=m.getBoundingClientRect(),q=b.getBoundingClientRect();return (r.left-q.left)/q.width})()")
    want = (date(2026, 11, 10) - d0).days / span
    assert abs(now_x - want) < 0.01, (now_x, want)                                                # 오늘(기기 날짜) 위치
    assert "지금 2026.11.10" in p.inner_text(".band-now")
    assert "조회 끝 2049.12.31" in p.inner_text(".band-axis") and "좋고 나쁨이나 운의 높낮이를 나타내지 않습니다" in p.inner_text(".band-note")
    ctx.close()


def test_band_selection_matches_list_url_and_detail_and_click_navigates(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "year", "2027")
    open_life(p)
    p.wait_for_selector(".life-band .band-seg")
    p.click(".life-band .band-seg[data-order='2']")                                               # 마우스로 임신 대운 띠 선택
    p.wait_for_function("location.hash==='#/daeun/2'")
    p.wait_for_function("/임신 대운/.test((document.querySelector('.dash-life .life-detail h1')||{}).textContent||'')")
    assert p.get_attribute(".dash-life .life-aside .v12-row[aria-current=true]", "href") == "#/daeun/2"   # 목록의 선택
    segs = band(p)
    sel = [s["order"] for s in segs if "sel" in s["cls"].split()]
    assert sel == [2], sel                                                                        # 띠의 선택 = URL = 목록 = 상세
    p.click(".life-band .band-seg[data-order='0']")                                                # 소운 전도 같은 규칙
    p.wait_for_function("location.hash==='#/daeun/0'")
    p.wait_for_function("/첫 대운 시작 전/.test((document.querySelector('.dash-life .life-detail h1')||{}).textContent||'')")
    assert [s["order"] for s in band(p) if "sel" in s["cls"].split()] == [0]
    p.go_back()
    p.wait_for_function("location.hash==='#/daeun/2'")
    assert [s["order"] for s in band(p) if "sel" in s["cls"].split()] == [2]
    ctx.close()


def test_band_is_visual_only_for_assistive_tech_and_adds_no_tab_stops(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "year", "2027")
    open_life(p)
    p.wait_for_selector(".life-band .band-seg")
    assert p.get_attribute(".life-bandwrap", "aria-hidden") == "true"
    assert p.evaluate("document.querySelectorAll('.life-bandwrap a,.life-bandwrap button,.life-bandwrap [tabindex],.life-bandwrap input,.life-bandwrap summary').length") == 0   # 키보드로 닿는 요소 없음
    stops = p.evaluate("[...document.querySelectorAll('.dash-life a[href],.dash-life button')].filter(e=>e.offsetParent!==null).map(e=>e.getAttribute('href')||e.textContent.trim())")
    assert [s for s in stops if s.startswith("#/daeun/")].count("#/daeun/2") == 1                  # 같은 선택지가 목록에 한 번만(띠에 중복 없음)
    ctx.close()


@pytest.mark.parametrize("w,visible", [(1440, True), (1000, True), (999, False), (561, False), (360, False)])
def test_band_appears_only_on_wide_screens_and_the_vertical_list_stays_the_mobile_navigation(browser, one, w, visible):
    ctx = browser.new_context(viewport={"width": w, "height": 900})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    run(p, "year", "2027")
    open_life(p)
    p.wait_for_selector(".dash-life .life-aside .v12-list")
    assert p.is_visible(".life-bandwrap") == visible
    assert p.is_visible(".dash-life .life-aside .v12-list")                                       # 세로 연표는 항상 쓸 수 있다
    ctx.close()


def test_band_survives_forced_colors_and_a_200_percent_zoom_simulation(browser, one):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900}, forced_colors="active")
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    run(p, "year", "2027")
    open_life(p)
    p.wait_for_selector(".life-band .band-seg")
    assert p.evaluate("matchMedia('(forced-colors: active)').matches")
    st = p.evaluate("(()=>{const s=document.querySelector('.band-seg.sel'),c=document.querySelector('.band-seg.clip');return {out:getComputedStyle(s).outlineStyle,ow:parseFloat(getComputedStyle(s).outlineWidth),clip:getComputedStyle(c,'::after').borderRightStyle,bw:parseFloat(getComputedStyle(document.querySelectorAll('.band-seg')[1],'::before').borderLeftWidth)}})()")
    assert st["out"] != "none" and st["ow"] >= 2 and st["clip"] == "dashed" and st["bw"] >= 1, st      # 배경이 사라져도 선·글자로 구분된다
    assert "지금" in p.inner_text(".band-seg.cur") and "선택" in p.inner_text(".band-seg.sel")
    ctx.close()
    # 200% 확대 모사(CSS zoom — 실제 브라우저 확대와 같지 않다): 레이아웃이 가로로 넘치지 않고 연표가 쓸 수 있다
    ctx2 = browser.new_context(viewport={"width": 1440, "height": 900})
    q = ctx2.new_page()
    q.goto(one["base"] + "/consult.html")
    run(q, "year", "2027")
    open_life(q)
    q.evaluate("document.documentElement.style.zoom='2'")
    q.wait_for_timeout(400)
    assert q.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1")
    assert q.is_visible(".dash-life .life-aside .v12-list")
    ctx2.close()


# ------------------------------------------------------------------ 반응형 경계에서 가림·넘침
@pytest.mark.parametrize("w", [320, 560, 561, 768, 999, 1000])
def test_layout_boundaries_have_no_overflow_cover_or_small_targets(browser, one, w):
    ctx = browser.new_context(viewport={"width": w, "height": 900})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    run(p, "r5", "2027")
    problems = []
    for v in ["#/home/2027", "#/life", "#/daeun/4", "#/year/2027", "#/basis/2027"]:
        show(p, v)
        settle(p)
        r = probe(p)
        for k in ("touch", "covered", "label", "small", "contrast"):
            problems += [(v, k, it) for it in r[k]]
        if r["overflow"]:
            problems.append((v, "overflow", ""))
    assert problems == [], problems[:6]
    ctx.close()


# ------------------------------------------------------------------ 화면 간 전체 흐름
def test_full_flow_library_to_basis_and_back_through_history(browser, one):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    p = ctx.new_page()
    p.goto(one["base"] + "/index.html")
    p.click("a.btn:not(.ghost)")                                                                  # 서재 → 입력
    p.wait_for_url("**/consult.html")
    run(p, "year", "2027")                                                                        # 입력 → 홈
    assert view(p) == "home" and h(p) == "#/home/2027"
    p.click("#dash-open-life")                                                                    # 홈 → 시기
    p.wait_for_function("(document.getElementById('dash')||{dataset:{}}).dataset.view==='life'", timeout=60000)
    p.wait_for_selector(".dash-life .life-aside .v12-list")
    p.click(".dash-life .life-aside .v12-row >> text=갑술 대운")                                    # 시기 → 대운 상세
    p.wait_for_function("location.hash==='#/daeun/4'")
    p.wait_for_selector(".dash-life .life-facts")
    p.click(".dash-life .life-detail .v12-row[href^='#/year/2027']")                              # 대운 상세 → 연도 풀이(진입 대운 유지)
    p.wait_for_function("(document.getElementById('dash')||{dataset:{}}).dataset.view==='year' && (document.getElementById('h-concl')||{}).textContent==='2027년의 흐름'", timeout=60000)
    assert h(p) == "#/year/2027/d4"
    p.click("#dash .dash-views a[data-view=basis]")                                              # 연도 풀이 → 내 사주·근거
    p.wait_for_function("(document.getElementById('dash')||{dataset:{}}).dataset.view==='basis'")
    assert h(p) == "#/basis/2027" and p.is_visible(".basis-saju table.pillars")
    for want_hash, want_view in (("#/year/2027/d4", "year"), ("#/daeun/4", "daeun"), ("#/life", "life"), ("#/home/2027", "home")):   # 이전 화면으로 차례로 되돌아간다
        p.go_back()
        p.wait_for_function(f"location.hash==={want_hash!r}")
        p.wait_for_function(f"(document.getElementById('dash')||{{dataset:{{}}}}).dataset.view==={want_view!r}")
    p.go_forward()
    p.wait_for_function("location.hash==='#/life'")
    ctx.close()


def test_navigation_among_screens_does_not_repeat_requests_or_retry_forever(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "r5", "2027")
    c = counter(p)
    for v in ["#/life", "#/daeun/4", "#/daeun/2", "#/life", "#/home/2027", "#/year/2029", "#/basis/2029", "#/life", "#/daeun/0"]:
        p.evaluate(f"location.hash={v!r}")
        p.wait_for_timeout(500)
    p.wait_for_selector(".dash-life .life-facts, .dash-life .v12-list")
    assert c["periods"] == 7 and c["analyze"] == 0, c                                             # 범위 안 화면 왕복에서는 같은 요청을 반복하지 않는다
    ctx.close()
    # 실패 뒤 자동 재시도는 없다: 재시도 버튼을 눌러야만 다시 요청한다
    ctx2 = browser.new_context(viewport={"width": 1440, "height": 900})
    q = ctx2.new_page()
    q.goto(one["base"] + "/consult.html")
    run(q, "year", "2027")
    n = {"v": 0}
    q.route("**/api/v1/analysis/periods", lambda route: (n.__setitem__("v", n["v"] + 1), route.fulfill(status=500, content_type="application/json", body=json.dumps({"detail": "x"}))))
    q.click("#dash .dash-views a[data-view=life]")
    q.wait_for_selector("#dash-life-retry", timeout=60000)
    first = n["v"]
    q.wait_for_timeout(2500)
    assert n["v"] == first == 7, (first, n["v"])                                                  # 실패 뒤 무한 재시도 없음(첫 시도 7회로 끝)
    q.unroute("**/api/v1/analysis/periods")
    q.click("#dash-life-retry")
    q.wait_for_selector(".dash-life .life-aside .v12-list", timeout=60000)
    ctx2.close()


def test_direct_url_reload_and_invalid_urls_are_handled_with_a_way_back(browser, one):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html#/daeun/99")
    p.wait_for_selector("#date")
    assert p.is_visible("#f")                                                                    # 결과가 없으면 입력 화면(새로고침 뒤 재입력)
    run(p, "year", "2027")
    p.wait_for_function("/없는 시기입니다/.test((document.querySelector('.dash-life h1')||{}).textContent||'')", timeout=60000)
    assert p.is_visible(".dash-life a.dbtn")                                                     # 복귀 경로
    p.click(".dash-life a.dbtn")
    p.wait_for_selector(".dash-life .life-aside .v12-list")
    ctx.close()


def focus_until(p, js_pred, limit=60):
    """Tab 을 눌러 조건을 만족하는 요소에 포커스가 올 때까지(키보드만으로) 이동한다."""
    for _ in range(limit):
        p.keyboard.press("Tab")
        if p.evaluate(js_pred):
            return True
    return False


def test_main_navigation_works_with_the_keyboard_only(browser, one):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    run(p, "year", "2027")
    p.evaluate("document.activeElement && document.activeElement.blur(); window.scrollTo(0,0)")
    assert focus_until(p, "document.activeElement.matches('.dash-views a[data-view=life]')")      # 화면 이동 탭 '시기'
    p.keyboard.press("Enter")
    p.wait_for_selector(".dash-life .life-aside .v12-list", timeout=60000)
    assert p.evaluate("document.activeElement.hasAttribute('data-h1')")                           # 화면을 옮기면 제목으로 포커스
    assert focus_until(p, "document.activeElement.matches('.life-aside a.v12-row[href=\"#/daeun/4\"]')")   # 연표 목록의 갑술 대운(띠는 정지점이 아니다)
    p.keyboard.press("Enter")
    p.wait_for_function("location.hash==='#/daeun/4' && document.activeElement.hasAttribute('data-h1')")
    assert focus_until(p, "document.activeElement.matches('.life-detail a[href^=\"#/year/2027\"]')")
    p.keyboard.press("Enter")
    p.wait_for_function("location.hash==='#/year/2027/d4'", timeout=60000)
    p.wait_for_function("document.activeElement && document.activeElement.id==='h-concl'", timeout=60000)
    assert focus_until(p, "document.activeElement.matches('.dash-views a[data-view=basis]')")
    p.keyboard.press("Enter")
    p.wait_for_function("(document.getElementById('dash')||{dataset:{}}).dataset.view==='basis' && document.activeElement.classList.contains('basis-h1')")
    ctx.close()
