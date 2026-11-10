"""v12 접근성·정리 보완(비평 P1): 실제 측정으로 확인한다.
- 클릭·터치 영역 44px(입력은 연결된 label 과 함께), 글자 14px 이상, 실제 배경(빗금·그라디언트 포함) 위 대비, 보이는 1수준 제목과 수준 순서
- 시기·대운 화면: 연도 이동 바·연도 질문 칩을 숨김 / 내 리포트 저장(로그인) 접힘 / 계산 상태·해석의 한계 찾기 쉬움
- 대운 상세 행: '대운 교체 해'와 '분석 여부'를 따로 표시, 경과·남은 기간은 실제 날짜와 기기의 오늘로 계산하고 기준일을 적는다
입력은 모두 가상 값(1984-06-15 10:00 남, 서울)."""
import json
import re
from datetime import date, datetime, timedelta

import pytest

from tests.browser.a11y_probe import heading_problems, probe
from tests.browser.test_oneshot_ui import fill, one, open_page  # noqa: F401  (fixture 재사용)
from tests.browser.test_v12_life import dot, expected, goto, open_life
from tests.browser.test_v12_screens import h, run, view

pytestmark = pytest.mark.browser
VIEWS = ["#/home/2027", "#/life", "#/daeun/4", "#/daeun/2", "#/daeun/0", "#/year/2027", "#/basis/2027"]


def show(p, v):
    if v.startswith("#/life") or v.startswith("#/daeun"):
        goto(p, v, "life" if v == "#/life" else "daeun")
    else:
        p.evaluate(f"location.hash={v!r}")
        want = v.split("/")[1]
        p.wait_for_function(f"(document.getElementById('dash')||{{dataset:{{}}}}).dataset.view==={want!r}", timeout=60000)
    p.wait_for_timeout(500)


def months_between(a, b):
    m = (b.year - a.year) * 12 + (b.month - a.month)
    return m - 1 if b.day < a.day else m


def span_text(m):
    if m < 1:
        return "1개월 미만"
    y, r = divmod(m, 12)
    return (f"{y}년" if y else "") + (" " if y and r else "") + (f"{r}개월" if r else "")


# ------------------------------------------------------------------ 실제 측정
def test_the_probe_catches_real_violations(browser, one):
    """대조군: 측정 도구가 실제 위반(작은 버튼·작은 글자·낮은 대비·건너뛴 제목·가려진 버튼)을 잡는지 확인한다(안 잡으면 '위반 없음'이 무의미)."""
    ctx, p, reqs, console = open_page(browser, one, "1440")
    p.evaluate("""()=>{const d=document.createElement('div');d.id='canary';d.style.cssText='position:fixed;left:20px;top:20px;z-index:9999;background:#ddd6c8;padding:4px';
      d.innerHTML='<button id=cb style="width:30px;height:20px">x</button><p id=cs style="font-size:10px;color:#9a9a9a;margin:0">작은 글자</p><h4>건너뜀</h4>';document.body.append(d);
      const o=document.createElement('button');o.id='cover';o.textContent='가려짐';o.style.cssText='position:absolute;left:200px;top:200px;width:120px;height:50px';document.body.append(o);
      const c=document.createElement('div');c.style.cssText='position:absolute;left:190px;top:190px;width:140px;height:70px;z-index:99999;background:#fff';document.body.append(c)}""")
    r = probe(p)
    assert any("cb" in t[0] or t[1] == "x" for t in r["touch"])
    assert any(t[1].startswith("작은 글자") and t[2] < 14 for t in r["small"])
    assert any(t[1].startswith("작은 글자") and t[2] < 4.5 for t in r["contrast"])
    assert any("cover" in c[0] for c in r["covered"])
    assert heading_problems([[4, "건너뜀"]])
    ctx.close()


@pytest.mark.parametrize("size", [(1440, 900), (360, 800)])
def test_every_screen_meets_touch_text_size_contrast_and_heading_rules_as_measured(browser, one, size):
    w, hh = size
    ctx = browser.new_context(viewport={"width": w, "height": hh})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    run(p, "r5", "2027", doms=None)
    problems = []
    for v in VIEWS:
        show(p, v)
        for opened in (False, True):                                  # 접힘 안의 내용도(열어서) 측정
            p.evaluate(f"document.querySelectorAll('details').forEach(d=>d.open={str(opened).lower()})")
            p.wait_for_timeout(250)
            r = probe(p)
            tag = f"{v}@{w}{'(열림)' if opened else ''}"
            for k in ("touch", "covered", "label", "small", "contrast"):
                for it in r[k]:
                    problems.append((k, tag, it))
            for x in heading_problems(r["headings"]):
                problems.append(("headings", tag, x))
            if r["overflow"]:
                problems.append(("overflow", tag, ""))
    assert problems == [], problems[:12]
    ctx.close()


# ------------------------------------------------------------------ 시기·대운 화면 정리
@pytest.mark.parametrize("hash_", ["#/life", "#/daeun/4"])
@pytest.mark.parametrize("size", [(1440, 900), (360, 800)])
def test_life_screens_hide_year_navigation_and_year_question_chips(browser, one, hash_, size):
    w, hh = size
    ctx = browser.new_context(viewport={"width": w, "height": hh})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    run(p, "year", "2027")
    p.wait_for_selector("#chips .chipq", state="attached")
    assert p.is_visible("#chips")                                                                # 연도 풀이 쪽에서는 질문 칩이 보인다
    show(p, hash_)
    for sel in ("#dash-prev", "#dash-today", "#dash-next", "#dash-span", "#chips", "#ctxline"):
        assert not p.is_visible(sel), sel                                                        # 연도 이동 바·연도 질문 칩은 이 화면의 일이 아니다
    strip = p.evaluate("getComputedStyle(document.querySelector('.dash-bar'),'::after').display")
    assert strip == "none"                                                                       # 모바일 하단 고정 띠도 없다
    assert p.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    p.click("#dash .dash-views a[data-view=year]")                                               # 연도 풀이로 돌아오면 다시 나타난다
    p.wait_for_function("(document.getElementById('dash')||{dataset:{}}).dataset.view==='year'", timeout=60000)
    assert p.is_visible("#dash-next") and p.is_visible("#chips")
    ctx.close()


@pytest.mark.parametrize("size", [(1440, 900), (360, 800)])
def test_login_is_folded_and_calc_status_and_limits_stay_easy_to_find(browser, one, size):
    w, hh = size
    ctx = browser.new_context(viewport={"width": w, "height": hh})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    run(p, "year", "2027")
    assert p.locator("#acct-out details.acct-fold").count() == 1
    assert not p.evaluate("document.querySelector('#acct-out details').open")                    # 접혀 있다
    assert not p.is_visible("#acct-pw") and p.is_visible("#acct-out summary")
    assert p.evaluate("document.querySelector('#acct-out summary').getBoundingClientRect().height") >= 44
    assert p.is_visible("#status summary") and p.evaluate("document.querySelector('#status summary').getBoundingClientRect().height") >= 44   # 계산 상태는 바로 보인다
    assert "계산 상태" in p.inner_text("#status summary")
    order = p.evaluate("(()=>{const s=document.getElementById('status'),a=document.getElementById('acct');return a&&s?(s.compareDocumentPosition(a)&Node.DOCUMENT_POSITION_FOLLOWING?'status-first':'acct-first'):'n/a'})()")
    assert order in ("status-first", "n/a"), order                                               # 계산 상태가 저장(로그인)보다 먼저
    p.click("#acct-out summary")                                                                  # 펼치면 입력이 나온다
    assert p.is_visible("#acct-mail") and p.is_visible("#acct-pw")
    # 해석의 한계: 시기·대운 화면에서도 한 번에 찾을 수 있다
    for hash_ in ("#/life", "#/daeun/4"):
        show(p, hash_)
        link = p.locator(".dash-life a.life-link:visible")
        assert link.count() == 1 and "계산 상태와 해석의 한계" in link.inner_text()
        assert link.evaluate("e=>e.getBoundingClientRect().height") >= 44
        link.click()
        p.wait_for_function("(document.getElementById('dash')||{dataset:{}}).dataset.view==='basis'")
        assert h(p) == "#/basis/2027" and p.evaluate("document.getElementById('dash-evidence').open")
        assert "예측하거나 보장" in p.inner_text("#dash-evidence") or "보장하지" in p.inner_text("#dash-evidence")   # 한계 문구
        assert p.evaluate("document.activeElement.classList.contains('basis-h1')")               # 화면 이동 시 제목으로 포커스
    ctx.close()


# ------------------------------------------------------------------ 대운 상세 행·기간 계산
def test_period_rows_show_turn_year_and_analysis_separately(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "r5", "2027")                                                                          # 분석한 해: 2027~2031
    exp = expected(one["base"])
    turn_years = sorted({y for y, segs in exp["years"].items() if len({g["luck"].get("order") or 0 for g in segs}) > 1})
    assert 2021 in turn_years and 2031 in turn_years
    goto(p, "#/daeun/4", "daeun")
    rows = p.evaluate("""()=>Object.fromEntries([...document.querySelectorAll('.dash-life .life-detail .v12-list > li')].map(li=>{const e=li.firstElementChild;
        return [parseInt(e.innerText),{tag:e.tagName,tags:[...e.querySelectorAll('.life-tag')].map(t=>t.textContent),label:e.getAttribute('aria-label'),href:e.getAttribute('href')}]}))""")
    rows = {int(k): v for k, v in rows.items()}
    assert sorted(rows) == list(range(2021, 2032))
    for y, r in rows.items():
        analyzed = 2027 <= y <= 2031
        assert ("대운 교체 해" in r["tags"]) == (y in turn_years), (y, r)                       # 교체 여부(날짜 사실)
        assert (any(t.startswith("분석됨") for t in r["tags"])) == analyzed, (y, r)               # 분석 여부(별개)
        assert (("눌러서 분석" in r["tags"])) == (not analyzed), (y, r)
        assert r["tag"] == "A" and r["href"].startswith(f"#/year/{y}")
        assert ("대운 교체 해" in r["label"]) == (y in turn_years)
        assert ("분석됨" in r["label"]) == analyzed
    assert rows[2031]["tags"][0] == "대운 교체 해" and rows[2031]["tags"][1].startswith("분석됨")     # 교체 해이면서 이미 분석한 해: 둘 다 보인다
    assert rows[2021]["tags"] == ["대운 교체 해", "눌러서 분석"]                                       # 교체 해이지만 아직 분석 전
    assert rows[2027]["tags"][0].startswith("분석됨") and "대운 교체 해" not in rows[2027]["tags"]    # 분석했지만 교체 해는 아님
    ctx.close()


CLOCKS = [
    (datetime(2026, 11, 10, 12, 0), 4),     # 현재 시기 중간
    (datetime(2021, 10, 2, 9, 0), 4),       # 시작 당일(경과 1개월 미만)
    (datetime(2031, 10, 1, 9, 0), 4),       # 마지막 날(남은 기간 1개월 미만)
    (datetime(2031, 10, 2, 9, 0), 4),       # 다음 날: 이미 끝남
    (datetime(2012, 3, 15, 9, 0), 4),       # 시작 전
    (datetime(2045, 5, 20, 9, 0), 6),       # 마지막(조회 끝에서 잘리는) 대운 안
]


@pytest.mark.parametrize("now,order", CLOCKS)
def test_elapsed_and_remaining_use_real_dates_and_the_device_today(browser, one, now, order):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    p = ctx.new_page()
    p.clock.install(time=now)
    p.goto(one["base"] + "/consult.html")
    run(p, "year", "2027")
    exp = expected(one["base"])
    e = next(x for x in exp["periods"] if x["order"] == order)
    goto(p, f"#/daeun/{order}", "daeun")
    facts = p.inner_text(".dash-life .life-facts").replace("\n", " ")
    today = now.date()
    base = f"(이 기기의 오늘 {dot(today)} 기준)"
    assert base in facts                                                                          # 기준일을 적는다
    end_excl = (e["end"] + timedelta(days=1)) if e["end"] else date.fromisoformat(exp["last_date"]) + timedelta(days=1)
    if today < e["start"]:
        want = f"시작까지 {span_text(months_between(today, e['start']))} 남음 {base}"
    elif today >= end_excl:
        want = f"끝난 지 {span_text(months_between(end_excl, today))} 지남 {base}"
    else:
        endlabel = (f"조회 가능 끝({dot(date.fromisoformat(exp['last_date']))})" if e["end"] is None else f"끝({dot(e['end'])})")
        want = f"지금 위치 시작 후 {span_text(months_between(e['start'], today))} 경과 · {endlabel}까지 {span_text(months_between(today, end_excl))} 남음 {base}"
    assert re.sub(r"\s+", " ", want) in re.sub(r"\s+", " ", facts), (want, facts)
    ctx.close()


def test_keyboard_reaches_the_life_screen_and_every_focus_is_visible(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "year", "2027")
    show(p, "#/life")
    p.locator("body").click(position={"x": 5, "y": 5})
    p.evaluate("document.activeElement && document.activeElement.blur(); window.scrollTo(0,0)")
    seen = []
    for _ in range(22):
        p.keyboard.press("Tab")
        info = p.evaluate("""()=>{const e=document.activeElement;if(!e||e===document.body)return null;const s=getComputedStyle(e);const r=e.getBoundingClientRect();
            return {name:(e.id||e.className||e.tagName).toString().slice(0,24),text:(e.textContent||'').trim().slice(0,12),outline:s.outlineStyle!=='none'&&parseFloat(s.outlineWidth)>=2,shadow:s.boxShadow!=='none',vis:r.width>0&&r.height>0}}""")
        assert info and info["vis"], info
        assert info["outline"] or info["shadow"], info                                            # 포커스 표시가 보인다
        seen.append(info["text"])
    assert any("갑술 대운" in t for t in seen) or any(t.startswith("시기") for t in seen)         # 시기 화면의 연표·탭까지 키보드로 닿는다
    assert "다음 해" not in seen and "이전 해" not in seen                                          # 숨긴 연도 이동은 탭 정지점이 아니다
    ctx.close()
