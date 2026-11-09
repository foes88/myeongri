"""v12 3단계: 인생 전체 시기(대운) 화면과 대운 상세. 화면의 날짜·간지·교체 경계가 실제 응답(analysis/periods)과 같은지,
초년(소운 전)·교체 연도·조회 끝·URL 맥락·실패·음력을 검증한다. 기대값은 화면 코드와 독립적으로 테스트가 같은 API 를 직접 불러 계산한다.
입력은 모두 가상 값(1984-06-15 10:00 남, 서울)."""
import json
import re
import urllib.request
from datetime import date, timedelta

import pytest

from tests.browser.test_oneshot_ui import fill, one, open_page  # noqa: F401  (fixture 재사용)
from tests.browser.test_v12_screens import h, run, view

pytestmark = pytest.mark.browser
STEM = dict(zip("甲乙丙丁戊己庚辛壬癸", "갑을병정무기경신임계"))
BRANCH = dict(zip("子丑寅卯辰巳午未申酉戌亥", "자축인묘진사오미신유술해"))
BODY = dict(calendar="solar", birth_date="1984-06-15", birth_time="10:00", birth_place="서울특별시", gender="male", is_leap_month=False)


def ko(p):
    return STEM[p[0]] + BRANCH[p[1]]


def periods_api(base, body, y0, y1):
    """analysis/periods 를 10개 연도씩 불러 {연도: [구간...]} 로 합친다(화면 코드와 별개의 구현)."""
    years = {}
    y = y0
    while y <= y1:
        ys = list(range(y, min(y + 10, y1 + 1)))
        req = urllib.request.Request(base + "/api/v1/analysis/periods", data=json.dumps(dict(body, years=ys)).encode(), headers={"Content-Type": "application/json"})
        j = json.load(urllib.request.urlopen(req))
        for k, v in j["periods"]["per_year"].items():
            years[int(k)] = v["segments"]
        y += 10
    return years


def expected(base, body=BODY):
    ys = periods_api(base, body, int(body["birth_date"][:4]), 2049)
    first = {}
    for y in sorted(ys):
        for g in ys[y]:
            o = g["luck"].get("order")
            if o and o not in first:
                first[o] = (g["from"], g["luck"]["pillar"], y)
    orders = sorted(first)
    out = []
    for i, o in enumerate(orders):
        start = date.fromisoformat(first[o][0])
        end = date.fromisoformat(first[orders[i + 1]][0]) - timedelta(days=1) if i + 1 < len(orders) else None
        out.append(dict(order=o, name=ko(first[o][1]) + " 대운", start=start, end=end))
    return dict(years=ys, periods=out, first_start=out[0]["start"], last_date=ys[max(ys)][-1]["to"])


def dot(d):
    return d.strftime("%Y.%m.%d")


def goto(p, hash_, want_view):
    """주소를 바꾸고 그 화면이 그려질 때까지 기다린다(해시 변경 이벤트는 비동기이므로 주소만 보고 읽으면 이전 화면을 읽는다)."""
    p.evaluate(f"location.hash={hash_!r}")
    p.wait_for_function(f"(document.getElementById('dash')||{{dataset:{{}}}}).dataset.view==={want_view!r}", timeout=60000)
    p.wait_for_function("document.querySelector('.dash-life .life-facts, .dash-life .v12-list, .dash-life #dash-life-retry, .dash-life a.dbtn')", timeout=60000)


def open_life(p):
    p.click("#dash .dash-views a[data-view=life]")
    p.wait_for_selector(".dash-life .v12-list", timeout=60000)


def rows_text(p):
    return p.evaluate("[...document.querySelectorAll('.dash-life .life-aside .v12-row')].map(e=>({t:e.innerText.replace(/\\s+/g,' '),href:e.getAttribute('href'),tag:e.tagName,label:e.getAttribute('aria-label')}))")


def test_life_list_matches_the_real_response_dates_and_names(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    calls = []
    p.on("request", lambda r: calls.append(json.loads(r.post_data)) if "/analysis/periods" in r.url else None)
    run(p, "year", "2027")
    open_life(p)
    assert h(p) == "#/life" and view(p) == "life"
    exp = expected(one["base"])
    rows = rows_text(p)
    assert len(rows) == len(exp["periods"]) + 1                                                  # 소운 전 + 대운들
    assert rows[0]["tag"] == "A" and "소운 전" in rows[0]["t"] and "아직 계산하지 않음" in rows[0]["t"]
    for r, e in zip(rows[1:], exp["periods"]):
        assert e["name"] in r["t"] and dot(e["start"]) in r["t"], (r, e)
        if e["end"]:
            assert dot(e["end"]) in r["t"], (r, e)
        else:
            assert "조회 가능" in r["t"] and dot(date.fromisoformat(exp["last_date"])) in r["t"], r   # 마지막 대운은 조회 끝에서 잘린다
        assert r["href"] == f"#/daeun/{e['order']}"
    ys = sorted(y for c in calls for y in c["years"])
    assert ys == list(range(1984, 2050)) and all(len(c["years"]) <= 10 for c in calls)        # 출생 연도~2049, 요청당 10개 이하
    assert not [c for c in calls if any(k in c for k in ("question",))]                          # 질문 등 불필요한 값은 보내지 않는다
    assert "독립 검증을 마치지 않았습니다" in p.inner_text(".dash-life")                          # 대운 검증 상태를 드러낸다
    assert "1984" not in h(p)
    ctx.close()


def test_current_period_is_marked_and_selected_and_ages_use_the_birthday(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "year", "2027")
    open_life(p)
    exp = expected(one["base"])
    today = date.today()
    cur = next(e for e in exp["periods"] if e["start"] <= today and (e["end"] is None or today <= e["end"]))
    now_rows = p.evaluate("[...document.querySelectorAll('.dash-life .v12-row.now')].map(e=>[e.innerText,e.getAttribute('aria-label')])")
    assert len(now_rows) == 1 and cur["name"] in now_rows[0][0] and "현재 시기" in now_rows[0][1]          # '지금' 표시는 CSS 글자이므로 접근성 이름으로 확인
    assert p.get_attribute(".dash-life .v12-row[aria-current=true]", "href") == f"#/daeun/{cur['order']}"
    first = rows_text(p)[1]["t"]
    assert re.search(r"\b7~16세", first)                                                         # 1984-06-15생: 1991-10-02 시작 → 만 7세
    ctx.close()


def test_first_period_before_the_first_daeun_is_shown_as_not_computed(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "year", "2027")
    open_life(p)
    exp = expected(one["base"])
    p.click(".dash-life .v12-row.off")
    p.wait_for_function("document.getElementById('dash').dataset.view==='daeun' && location.hash==='#/daeun/0'")
    p.wait_for_function("document.querySelector('.dash-life .life-detail h1') && /첫 대운 시작 전/.test(document.querySelector('.dash-life .life-detail h1').textContent)")
    t = p.inner_text(".dash-life .life-detail")
    assert "첫 대운 시작 전" in t and dot(exp["first_start"]) in t and "계산·해석을 제공하지 않습니다" in t
    rows = p.evaluate("[...document.querySelectorAll('.dash-life .life-detail .v12-row')].map(e=>({tag:e.tagName,t:e.innerText.replace(/\\s+/g,' ')}))")
    ys = [int(re.match(r"\d{4}", r["t"]).group(0)) for r in rows]
    assert ys == list(range(1984, 1992))                                                         # 출생 해~첫 대운이 시작되는 해
    assert all(r["tag"] == "DIV" for r in rows)                                                  # 해설이 없으므로 링크가 아니다
    assert "해석은 제공하지 않습니다" in rows[0]["t"] and "10월 2일 무렵 소운 전에서 신미 대운으로" in rows[-1]["t"]   # 1991: 같은 해에 소운 전 → 1번째 대운
    p.click(".dash-life .life-detail a.dbtn")                                                    # '첫 대운 보기'
    p.wait_for_function("location.hash==='#/daeun/1' && /신미 대운/.test((document.querySelector('.dash-life .life-detail h1')||{}).textContent||'')")
    rows1 = p.evaluate("[...document.querySelectorAll('.dash-life .life-detail .v12-list > li')].map(e=>({tag:e.firstElementChild.tagName,t:e.innerText.replace(/\\s+/g,' ')}))")
    assert rows1[0]["t"].startswith("1991") and rows1[0]["tag"] == "DIV"                          # 첫 대운 첫 해(1991)도 해설 없음
    assert rows1[1]["t"].startswith("1992") and rows1[1]["tag"] == "A"
    ctx.close()


def test_turn_year_is_listed_in_both_periods_and_keeps_the_entered_period_in_the_url(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "year", "2027")
    exp = expected(one["base"])
    turn = date.fromisoformat(next(g["from"] for g in exp["years"][2001] if g["luck"].get("order") == 2))
    assert (turn.month, turn.day) == (10, 2)
    for order, name in ((1, "신미 대운"), (2, "임신 대운")):
        goto(p, f"#/daeun/{order}", "daeun")
        p.wait_for_function(f"/{name}/.test((document.querySelector('.dash-life .life-detail h1')||{{}}).textContent||'')")
        row = p.locator(".dash-life .life-detail .v12-row", has_text="2001")
        assert row.count() == 1 and "10월 2일 무렵 신미 대운에서 임신 대운으로 바뀝니다" in row.inner_text().replace("\n", " ")
        assert row.get_attribute("href") == f"#/year/2001/d{order}"                              # 진입한 대운이 주소에 남는다
        assert "대운 교체 해" in row.get_attribute("aria-label")
    p.click(".dash-life .life-detail .v12-row >> text=2001")
    p.wait_for_function("(document.getElementById('h-concl')||{}).textContent==='2001년의 흐름' && (document.getElementById('dash')||{dataset:{}}).dataset.view==='year'", timeout=60000)   # 다시 분석하는 동안 #dash 가 잠시 없다
    assert h(p) == "#/year/2001/d2"
    crumb = p.evaluate("[...document.querySelectorAll('.dash-ctx .ctx-line a')].map(a=>[a.textContent,a.getAttribute('href')])")
    assert crumb == [["홈", "#/home/2001"], ["시기", "#/life"], ["임신 대운", "#/daeun/2"]], crumb
    p.go_back()
    p.wait_for_function("location.hash==='#/daeun/2'")
    assert "임신 대운" in p.inner_text(".dash-life h1")
    ctx.close()


def test_changing_the_year_in_the_year_page_drops_the_period_context(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "r5", "2027")
    goto(p, "#/daeun/4", "daeun")
    p.click(".dash-life .life-detail .v12-row >> text=2028")
    p.wait_for_function("(document.getElementById('dash')||{dataset:{}}).dataset.view==='year'")
    assert h(p) == "#/year/2028/d4"
    p.locator("#verdict .tl-node[data-year='2030']").click()                                      # 옆 해로 옮기면 그 대운 맥락이 아닐 수 있다
    assert h(p) == "#/year/2030"
    ctx.close()


def test_last_period_is_cut_at_the_support_end_and_says_so(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "year", "2027")
    exp = expected(one["base"])
    last = exp["periods"][-1]
    goto(p, f"#/daeun/{last['order']}", "daeun")
    t = p.inner_text(".dash-life .life-detail").replace("\n", " ")
    theo = last["start"].replace(year=last["start"].year + 10) - timedelta(days=1)
    assert "조회 가능 끝" in t and "2049.12.31" in t and dot(theo) in t and "조회는 2049년까지" in t
    assert "조회 범위 밖" in t
    ys = p.evaluate("[...document.querySelectorAll('.dash-life .life-detail .v12-list > li')].map(e=>parseInt(e.innerText))")
    assert ys[-1] == 2049 and ys[0] == last["start"].year
    p.click(".dash-life .life-detail .v12-row >> text=2049")                                      # 조회 끝 해도 해설로 들어간다(범위를 넘지 않는 기간으로 분석)
    p.wait_for_function("(document.getElementById('h-concl')||{}).textContent==='2049년의 흐름'", timeout=60000)
    assert h(p) == f"#/year/2049/d{last['order']}"
    ctx.close()


def test_url_context_survives_back_forward_and_reload(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "year", "2027")
    open_life(p)
    p.click(".dash-life .life-aside .v12-row >> text=갑술 대운")
    p.wait_for_function("location.hash==='#/daeun/4'")
    p.go_back()
    p.wait_for_function("location.hash==='#/life'")
    assert view(p) == "life"
    p.go_forward()
    p.wait_for_function("location.hash==='#/daeun/4'")
    assert view(p) == "daeun" and "갑술 대운" in p.inner_text(".dash-life h1")
    p.reload()                                                                                    # 결과는 저장하지 않으므로 입력 화면
    p.wait_for_selector("#date")
    assert p.is_visible("#f") and p.input_value("#date") == "" and h(p) == "#/daeun/4"
    fill(p)
    p.click("#f button[type=submit]")
    p.wait_for_selector(".dash-life .life-facts", timeout=60000)
    assert view(p) == "daeun" and "갑술 대운" in p.inner_text(".dash-life h1")
    assert "1984" not in h(p) and "06-15" not in h(p)
    ctx.close()


def test_unknown_period_number_is_explained_and_garbage_hash_is_ignored(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "year", "2027")
    p.evaluate("location.hash='#/daeun/99'")
    p.wait_for_function("/없는 시기입니다/.test((document.querySelector('.dash-life h1')||{}).textContent||'')", timeout=60000)
    assert p.is_visible(".dash-life a.dbtn")
    p.evaluate("location.hash='#/daeun/abc'")                                                     # 형식이 틀린 주소는 무시
    p.wait_for_timeout(300)
    assert view(p) == "daeun" and "없는 시기입니다" in p.inner_text(".dash-life h1")
    ctx.close()


def test_failed_period_request_shows_a_retry_and_leaves_the_rest_alone(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "year", "2027")
    p.route("**/api/v1/analysis/periods", lambda route: route.fulfill(status=500, content_type="application/json", body=json.dumps({"detail": "x"})))
    p.click("#dash .dash-views a[data-view=life]")
    p.wait_for_selector("#dash-life-retry", timeout=60000)
    assert "대운 정보를 불러오지 못했습니다" in p.inner_text(".dash-life") and "해석 결과에는 영향이 없습니다" in p.inner_text(".dash-life")
    p.click("#dash .dash-views a[data-view=home]")                                                # 다른 화면은 그대로 동작
    p.wait_for_function("document.getElementById('dash').dataset.view==='home'")
    assert p.is_visible(".concl-text")
    p.unroute("**/api/v1/analysis/periods")
    p.click("#dash .dash-views a[data-view=life]")
    p.click("#dash-life-retry")
    p.wait_for_selector(".dash-life .v12-list", timeout=60000)
    ctx.close()


def test_lunar_input_shows_dates_from_the_response_and_no_ages(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "year", "2027", date="1984-12-20", lunar=True)
    open_life(p)
    body = dict(BODY, calendar="lunar", birth_date="1984-12-20")
    exp = expected(one["base"], body)
    rows = rows_text(p)
    assert len(rows) == len(exp["periods"]) + 1
    for r, e in zip(rows[1:], exp["periods"]):
        assert e["name"] in r["t"] and dot(e["start"]) in r["t"] and "세" not in r["t"].split(e["name"])[0], r      # 날짜는 응답 값, 나이는 없음
    assert "음력으로 입력해 나이는 표시하지 않고" in p.inner_text(".dash-life .life-detail")
    ctx.close()


def test_home_has_a_link_to_the_life_screen_and_nav_marks_the_current_screen(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    run(p, "year", "2027")
    p.click("#dash-open-life")
    p.wait_for_function("document.getElementById('dash').dataset.view==='life'", timeout=60000)
    assert p.get_attribute("#dash .dash-views a[aria-current=page]", "data-view") == "life"
    goto(p, "#/daeun/4", "daeun")
    assert p.get_attribute("#dash .dash-views a[aria-current=page]", "data-view") == "life"       # 대운 상세도 '시기' 탭
    ctx.close()


@pytest.mark.parametrize("hash_", ["#/life", "#/daeun/2"])
def test_phone_layout_has_no_overflow_and_touch_sized_rows_and_focus_moves_to_the_heading(browser, one, hash_):
    ctx, p, reqs, console = open_page(browser, one, "360")
    run(p, "year", "2027")
    goto(p, hash_, "life" if hash_ == "#/life" else "daeun")
    p.wait_for_selector(".dash-life .life-aside .v12-list" if hash_ == "#/life" else ".dash-life .life-facts", timeout=60000)
    assert p.evaluate("document.documentElement.scrollWidth <= document.documentElement.clientWidth")
    small = p.evaluate("""()=>[...document.querySelectorAll('.dash-life a,.dash-life button,.dash-life summary')].filter(e=>e.offsetParent!==null).map(e=>{const r=e.getBoundingClientRect();return [e.textContent.trim().slice(0,10),Math.round(r.width),Math.round(r.height)]}).filter(x=>x[1]<44||x[2]<44)""")
    assert small == [], small
    if hash_ == "#/life":
        assert not p.is_visible(".dash-life .life-detail")                                       # 모바일은 목록만(상세는 별도 화면)
        p.locator(".dash-life .life-aside .v12-row >> nth=2").focus()
        p.keyboard.press("Enter")
        p.wait_for_function("location.hash==='#/daeun/2' && document.activeElement && document.activeElement.hasAttribute('data-h1')")   # 화면을 옮기면 제목으로 포커스
    else:
        assert not p.is_visible(".dash-life .life-aside")
    ctx.close()
