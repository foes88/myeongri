"""v11.0 연도·월·분야·후속 질문 통합 흐름. 화면에서 고른 월이 질문 맥락이 되고, 질문에 적은 연도·월이 화면 선택보다 우선한다. 합성 입력만 사용."""
import pytest

from tests.browser.test_dashboard import analyze
from tests.browser.test_motion import settle
from tests.browser.test_oneshot_ui import fill, one, open_page  # noqa: F401

pytestmark = pytest.mark.browser


def open_months(p):
    """v12: 월별 구간은 접힘 없이 연도 풀이에 모두 펼쳐져 있다(눌러서 여는 단계가 없다)."""
    p.wait_for_selector(".dash-sheet .ps-period")


def test_selected_month_becomes_the_follow_up_context(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    analyze(p)
    settle(p)
    open_months(p)
    p.locator(".dash-sheet .ps-ask").nth(3).click()
    term = p.locator(".dash-sheet .ps-period.sel .ps-sub").first.inner_text().split(" 구간")[0]
    assert f"({term} 구간)" in p.inner_text("#ctxline")                                  # 지금 고른 구간이 맥락 줄에 표시
    p.locator("#chips .chipq", has_text="이 달에는 무엇이 달라지나요").click()
    p.wait_for_selector("#out .record")
    rec = p.inner_text("#out .record >> nth=-1")
    assert "구간" in rec and "좋고 나쁨을 가르는 판정은 하지 않습니다" in rec and "참고로" not in rec   # 월별 사실 + 판정 없음, 연간 해석은 섞지 않는다
    ctx.close()


def test_question_year_and_month_override_the_screen_selection(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    analyze(p)
    settle(p)
    p.locator("#verdict .tl-node[data-year='2029']").click()
    p.fill("#q2", "2028년 5월은 어떤가요?")
    p.click("#askb")
    p.wait_for_selector("#out .record")
    rec = p.inner_text("#out .record >> nth=-1")
    assert "2028년" in rec and "입하 구간" in rec                                       # 화면은 2029인데 질문의 2028년 5월이 우선
    ctx.close()


def test_mobile_month_chips_and_no_overflow(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "360")
    analyze(p)
    settle(p)
    open_months(p)
    p.locator(".dash-sheet .ps-ask").nth(2).click()
    assert p.locator("#chips .chipq", has_text="이 달과 지난달은 무엇이 다른가요").count() == 1
    assert not p.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
    ctx.close()


def test_no_forced_line_breaks_in_rendered_text_and_korean_wraps_naturally(browser, one):
    """한 줄 길이 제한은 CSS 본문 폭(max-width, em 단위)으로만 한다. 문장 중간에 개행·<br> 을 넣지 않아 복사·저장·읽어 주기에 영향이 없다."""
    ctx, p, reqs, console = open_page(browser, one, "360")
    analyze(p)
    settle(p)
    open_months(p)
    assert p.evaluate("document.querySelectorAll('#dash br').length") == 0
    assert p.evaluate("[...document.querySelectorAll('#dash p, #dash li, #dash .yp-para span, #dash .ps-prose')].filter(e=>e.textContent.includes(String.fromCharCode(10))).length") == 0
    assert p.evaluate("getComputedStyle(document.querySelector('.yp-para span')).wordBreak") == "keep-all"            # 한국어는 어절 단위로 줄바꿈
    mw = p.evaluate("getComputedStyle(document.querySelector('.yp-para')).maxWidth")
    assert mw.endswith("px") and float(mw[:-2]) >= 300                                                                  # em 기반 폭 제한(약 40자)
    assert p.evaluate("[...document.querySelectorAll('#dash p, #dash li')].every(e=>e.getBoundingClientRect().right<=document.documentElement.clientWidth+1)")
    # 결론 글은 모바일에서 인장 때문에 좁아지지 않는다(본문 폭을 거의 다 쓴다)
    w = p.evaluate("(()=>{const c=document.querySelector('.concl-text').getBoundingClientRect(),b=document.querySelector('.dash-conclusion').getBoundingClientRect();return c.width/b.width})()")
    assert w > 0.85
    ctx.close()


def test_empty_month_state_is_explained_not_blank(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")

    def strip_months(route):
        resp = route.fetch()
        body = resp.json()
        ((body.get("answer") or {}).get("verdict") or {}).pop("months", None)
        route.fulfill(response=resp, json=body)

    p.route("**/api/v1/oneshot/analyze", strip_months)
    analyze(p)
    settle(p)
    assert p.locator(".dash-sheet").is_visible()
    assert "월별 흐름이 들어 있지 않습니다" in p.inner_text(".dash-sheet")
    assert p.locator(".dash-sheet .ps-period, .dash-sheet .ps-ask").count() == 0                                         # 없는 구간의 행·버튼을 만들지 않는다
    assert not p.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth")
    ctx.close()


def test_month_changes_are_not_listed_twice_for_overall(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    analyze(p)
    settle(p)
    open_months(p)
    for i in range(p.locator(".dash-sheet .ps-period").count()):
        items = p.evaluate("(i)=>[...document.querySelectorAll('.dash-sheet .ps-period')[i].querySelectorAll('.ps-prose li')].map(l=>l.textContent.split(' — ')[0])", i)
        assert len(items) == len(set(items)), items                                                                      # 같은 문구가 분야마다 반복되지 않는다
    ctx.close()


def test_no_identical_advice_sentence_appears_twice_on_one_screen(browser, one):
    ctx, p, reqs, console = open_page(browser, one, "1440")
    analyze(p)
    settle(p)
    for dom in ("overall", "wealth", "career", "love_marriage", "family"):
        p.select_option("#dash-dom-select", dom)
        top = p.evaluate("[...document.querySelectorAll('#dash-year-panel .yp-think li')].map(l=>l.textContent)")
        low = p.evaluate("[...document.querySelectorAll('#dash-dom-panel .dp-side li')].map(l=>l.textContent)")
        assert not (set(top) & set(low)), (dom, set(top) & set(low))
    ctx.close()
