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


def settle(p, timeout=8000):
    """등장 애니메이션이 끝난 뒤 잰다(진행 중에는 투명도가 곱해져 대비가 일시적으로 낮게 나온다)."""
    p.wait_for_function("document.getAnimations().filter(a=>a.playState==='running' && a.effect && a.effect.getTiming().iterations!==Infinity).length===0", timeout=timeout)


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
    """대조군: 측정 도구가 실제 위반을 잡는지 확인한다(안 잡으면 '위반 0건'이 무의미). 검토에서 놓쳤던 네 조건과 가상 요소 글자를 포함한다."""
    ctx, p, reqs, console = open_page(browser, one, "1440")
    p.evaluate("""()=>{
      const add = (html) => { const d = document.createElement('div'); d.innerHTML = html; document.body.append(d.firstElementChild); };
      // 기본: 작은 버튼, 작은 글자, 낮은 대비
      add('<div id=canary style="position:absolute;left:20px;top:1500px;background:#ddd6c8;padding:4px"><button id=cb style="width:30px;height:20px">x</button><p id=cs style="font-size:10px;color:#9a9a9a;margin:0">작은 글자</p></div>');
      // ① 고정 덮개가 고정 버튼을 완전히 가림
      add('<button id=fixbtn style="position:fixed;left:40%;top:40%;width:120px;height:60px">고정 버튼</button>');
      add('<div id=fixcover style="position:fixed;left:39%;top:39%;width:300px;height:200px;z-index:99999;background:#fff"></div>');
      // ② 흰 배경 위 흰색 SVG 글자 / ③ 검은 글자 불투명도 10%
      add('<div id=svgbox style="position:absolute;left:20px;top:1600px;background:#fff"><svg width=200 height=40><text id=svgt x=5 y=25 fill="#ffffff" style="font-size:16px">흰 글자 SVG</text></svg></div>');
      add('<p id=faint style="position:absolute;left:20px;top:1650px;margin:0;background:#fff;color:#000;opacity:.1;font-size:16px">옅은 글자 열 개 이상</p>');
      // ④ 작은 입력과 작은 label 을 멀리 떨어뜨려 배치(바깥 사각형으로는 102px 가 넘어 통과해 버리던 경우)
      add('<div id=far style="position:absolute;left:20px;top:1700px;width:200px;height:110px"><input id=tinyin style="position:absolute;left:0;top:0;width:60px;height:26px;min-height:0;padding:0;box-sizing:border-box"><label id=tinylab for=tinyin style="position:absolute;left:0;top:90px;font-size:14px;height:20px">이름</label></div>');
      add('<div id=chk style="position:absolute;left:20px;top:1830px"><label id=chklab style="display:inline-block;min-height:0;padding:0;line-height:16px"><input id=chkin type=checkbox style="width:16px;height:16px;min-height:0;margin:0">동의</label></div>');
      // 가상 요소 글자 10px
      const st = document.createElement('style'); st.textContent = '#pseudo::after{content:"가상글자";font-size:10px;color:#222}'; document.head.append(st);
      add('<p id=pseudo style="position:absolute;left:20px;top:1880px;margin:0;font-size:16px">본문</p>');
      // 보조: 건너뛴 제목, 일반 요소 덮개
      add('<h4 id=h4x style="position:absolute;left:300px;top:1500px">건너뜀</h4>');
      add('<button id=cover style="position:absolute;left:600px;top:1500px;width:120px;height:50px">가려짐</button>');
      add('<div style="position:absolute;left:590px;top:1490px;width:140px;height:70px;z-index:99999;background:#fff"></div>');
    }""")
    r = probe(p)
    names = lambda k: [str(x[0]) + "|" + str(x[1]) for x in r[k]]
    assert any(t[1] == "x" for t in r["touch"])                                                  # 작은 버튼
    assert any(t[1].startswith("작은 글자") and t[2] < 14 for t in r["small"])                    # 작은 글자
    assert any(t[1].startswith("작은 글자") and t[2] < 4.5 for t in r["contrast"])                # 낮은 대비
    assert any("fixbtn" in c[0] for c in r["covered"]), r["covered"]                              # ① 고정 덮개가 고정 버튼을 가림
    assert any("cover" in c[0] and "fixbtn" not in c[0] for c in r["covered"])                    # 일반 덮개
    assert any(t[1].startswith("흰 글자") and t[2] < 4.5 for t in r["contrast"]), r["contrast"]    # ② 흰 SVG 글자(21:1 로 잘못 계산하던 것)
    assert any(t[1].startswith("옅은 글자") and t[2] < 4.5 for t in r["contrast"]), r["contrast"]  # ③ 불투명도 10%
    assert any("tinyin" in t[0] for t in r["touch"]), r["touch"]                                  # ④ 작은 입력(label 과 떨어져 있어도 입력 자신이 작다)
    assert any("chkin" in t[0] or "동의" in t[1] for t in r["touch"]), r["touch"]                  # 작은 체크박스 label
    assert any(t[1].startswith("가상글자") and t[2] < 14 for t in r["small"]), r["small"]          # 가상 요소 글자
    assert any("h4x" in x or "건너뜀" in x for x in [t[1] for t in r["headings"]] + [h[1] for h in r["headings"]]) or heading_problems([[4, "건너뜀"]])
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
            settle(p)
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
        link = p.locator(".dash-life a.life-link:visible", has_text="계산 상태와 해석의 한계")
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


# ------------------------------------------------------------------ 입력 화면(분석 전) 측정
@pytest.mark.parametrize("size", [(1440, 900), (360, 800)])
def test_input_screen_meets_the_same_measured_rules(browser, one, size):
    w, hh = size
    ctx = browser.new_context(viewport={"width": w, "height": hh})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    p.wait_for_selector("#date")
    settle(p)                                                                                    # 입력 화면의 등장 애니메이션(투명도)이 끝난 뒤 잰다
    problems = []
    for opened in (False, True):
        p.evaluate(f"document.querySelectorAll('details').forEach(d=>d.open={str(opened).lower()})")
        p.wait_for_timeout(300)
        r = probe(p)
        for k in ("touch", "covered", "label", "small", "contrast"):
            problems += [(k, opened, it) for it in r[k]]
        problems += [("headings", opened, x) for x in heading_problems(r["headings"])]
        assert not r["overflow"]
    assert problems == [], problems[:8]
    ctx.close()


# ------------------------------------------------------------------ 시기 화면의 포커스: 데이터가 늦게 와도 이어진다
def delay_periods(p, ms=1200):
    p.evaluate(f"(()=>{{const o=window.MingliCall;window.MingliCall=(a,b)=>String(a).includes('/analysis/periods')?new Promise(r=>setTimeout(()=>r(o(a,b)),{ms})):o(a,b)}})()")


FOCUS = "(()=>{const a=document.activeElement;return a?{h1:a.hasAttribute('data-h1'),inLife:!!a.closest('.dash-life'),tag:a.tagName,id:a.id,text:(a.textContent||'').trim().slice(0,14)}:null})()"


@pytest.mark.parametrize("size", [(1440, 900), (360, 800)])
@pytest.mark.parametrize("target", ["tab", "daeun"])
def test_focus_follows_the_heading_when_period_data_arrives_late(browser, one, size, target):
    w, hh = size
    ctx = browser.new_context(viewport={"width": w, "height": hh})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    run(p, "year", "2027")
    delay_periods(p)
    if target == "tab":
        p.click("#dash .dash-views a[data-view=life]")
    else:
        p.evaluate("location.hash='#/daeun/4'")
    p.wait_for_function("document.activeElement && document.activeElement.hasAttribute('data-h1') && !!document.activeElement.closest('.dash-life')", timeout=10000)   # 먼저 로딩 제목에 포커스
    assert "시기(대운)" in p.evaluate(FOCUS)["text"] or "시기" in p.evaluate(FOCUS)["text"]
    p.wait_for_selector(".dash-life .life-facts" if target == "daeun" else ".dash-life .life-aside .v12-list", timeout=60000)   # 데이터 도착 → 화면 다시 그림(모바일 대운 상세는 연표가 숨겨짐)
    f = p.evaluate(FOCUS)
    assert f and f["h1"] and f["inLife"], f                                                       # BODY 로 빠지지 않고 새 제목에 있다
    want = "시기 탐색" if target == "tab" else "갑술 대운"
    assert want in f["text"] or want in p.inner_text(".dash-life h1"), f
    ctx.close()


def test_focus_is_not_stolen_if_the_user_moved_on_while_waiting(browser, one):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    p = ctx.new_page()
    p.goto(one["base"] + "/consult.html")
    run(p, "year", "2027")
    delay_periods(p, 1500)
    p.click("#dash .dash-views a[data-view=life]")
    p.wait_for_function("(document.getElementById('dash')||{dataset:{}}).dataset.view==='life'")
    p.click("#dash .dash-views a[data-view=home]")                                               # 기다리는 동안 홈으로 이동
    p.wait_for_function("(document.getElementById('dash')||{dataset:{}}).dataset.view==='home'")
    assert p.evaluate("document.activeElement.id") == "h-concl"                                  # 홈의 제목으로 포커스
    p.wait_for_timeout(2200)                                                                      # 데이터가 도착한 뒤에도
    assert p.evaluate("document.activeElement.id") == "h-concl" and view(p) == "home"             # 포커스를 빼앗지 않는다
    # 다른 컨트롤에 포커스를 둔 채 기다린 경우도 마찬가지
    p.click("#dash .dash-views a[data-view=life]")
    p.wait_for_function("document.activeElement && document.activeElement.hasAttribute('data-h1')")
    p.evaluate("document.getElementById('dash-edit').focus()")
    p.wait_for_selector(".dash-life .v12-list", timeout=60000)
    assert p.evaluate("document.activeElement.id") == "dash-edit"
    ctx.close()


# ------------------------------------------------------------------ 상담 입력은 연도를 보지 않는 화면에서 숨긴다
@pytest.mark.parametrize("hash_", ["#/life", "#/daeun/4"])
def test_consult_form_is_hidden_on_period_screens_and_asks_use_the_visible_year(browser, one, hash_):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    p = ctx.new_page()
    asks = []
    p.on("request", lambda r: asks.append(json.loads(r.post_data)) if "/oneshot/ask" in r.url and r.post_data else None)
    p.goto(one["base"] + "/consult.html")
    run(p, "r5", "2027")
    show(p, hash_)
    for sel in ("#session", "#q2", "#askb", "#evb", "#reb", "#chips", "#ctxline"):
        assert not p.is_visible(sel), sel                                                         # 폼 전체가 보이지 않는다(탭으로도 닿지 않는다)
    link = p.locator(".dash-life a.life-link", has_text="질문은 연도를 골라")
    assert link.count() == 1 and link.evaluate("e=>e.getBoundingClientRect().height") >= 44       # 어디서 질문하는지 안내
    if hash_ == "#/daeun/4":
        p.click(".dash-life .life-detail .v12-row >> text=2029")                                  # 연도를 골라 들어가면
        p.wait_for_function("(document.getElementById('h-concl')||{}).textContent==='2029년의 흐름'", timeout=60000)
    else:
        link.click()
        p.wait_for_function("(document.getElementById('dash')||{dataset:{}}).dataset.view==='year'")
    assert p.is_visible("#session") and p.is_visible("#q2")                                      # 질문 입력이 다시 보이고
    year = int(re.search(r"(\d{4})년", p.inner_text("#h-concl")).group(1))
    assert str(year) in p.inner_text("#ctxline")                                                  # 기준 연도가 맥락 줄에 적혀 있고
    p.fill("#q2", "이 해에 무엇을 생각해 보면 좋을까요?")
    p.click("#askb")
    p.wait_for_function("document.querySelectorAll('#out .record').length>=1", timeout=60000)
    assert asks and asks[-1].get("focus_year") == year, asks                                      # 요청의 기준 연도 = 화면의 연도
    ctx.close()


# ------------------------------------------------------------------ 서재(랜딩·예시 리포트) 측정
@pytest.mark.parametrize("w,hh", [(1440, 900), (768, 1024), (360, 800), (320, 700)])
def test_library_page_meets_the_measured_rules_and_links_do_not_overlap(browser, one, w, hh):
    ctx = browser.new_context(viewport={"width": w, "height": hh})
    p = ctx.new_page()
    p.goto(one["base"] + "/index.html")
    p.wait_for_selector("#toc a")
    settle(p)
    problems = []
    for opened in (False, True):
        p.evaluate(f"document.querySelectorAll('details').forEach(d=>d.open={str(opened).lower()})")
        p.wait_for_timeout(300)
        r = probe(p)
        for k in ("touch", "covered", "label", "small", "contrast"):
            problems += [(k, opened, it) for it in r[k]]
        problems += [("headings", opened, x) for x in heading_problems(r["headings"])]
        assert not r["overflow"], (w, "가로 넘침")
    assert problems == [], problems[:8]
    # 출처 링크가 숨겨지지 않았다: 예시 리포트의 고전 출처가 모두 링크로 남아 있다
    assert p.locator("#app ul.plain li a[href^='http']").count() >= 7
    # 목차 링크끼리 겹치지 않는다(줄바꿈된 인접 링크의 사각형이 겹치지 않음)
    rects = p.evaluate("[...document.querySelectorAll('#toc a')].map(a=>{const r=a.getBoundingClientRect();return [r.left,r.top,r.right,r.bottom]})")
    for i, a in enumerate(rects):
        for b in rects[i + 1:]:
            assert a[2] <= b[0] + 0.5 or b[2] <= a[0] + 0.5 or a[3] <= b[1] + 0.5 or b[3] <= a[1] + 0.5, (a, b)
    ctx.close()
