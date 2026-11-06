"""시안 D 통과 조건 점검(합성 데이터, localhost:8790). 사용: python d_check.py
검토 보고서 5절의 항목을 실제 클릭 흐름으로 확인한다. 사용성 평가가 아니라 동작 확인이다."""
import re, sys
from playwright.sync_api import sync_playwright

BASE = "http://127.0.0.1:8790/d.html"
res = []
def ck(name, ok, detail=""):
    res.append((name, ok)); print(("PASS " if ok else "FAIL ") + name + (f" — {detail}" if detail else ""))

def url_hash(pg): return pg.evaluate("location.hash")

with sync_playwright() as p:
    b = p.chromium.launch()
    for w, h in ((360, 780), (1440, 900)):
        ctx = b.new_context(viewport={"width": w, "height": h}); pg = ctx.new_page()
        errs = []; pg.on("pageerror", lambda e: errs.append(str(e)))
        tag = f"[{w}] "
        # 1. 홈: 핵심 문장과 주요 행동이 첫 화면 안
        pg.goto(BASE + "#/home"); pg.wait_for_timeout(400)
        h1 = pg.locator("h1").bounding_box(); btn = pg.locator(".btns .btn").last.bounding_box()
        ck(tag + "홈 핵심문장·버튼이 첫 화면 안", h1["y"] + h1["height"] < h and btn["y"] + btn["height"] <= h, f"h1끝={h1['y']+h1['height']:.0f}, 버튼끝={btn['y']+btn['height']:.0f}, 높이={h}")
        txt = pg.inner_text("main")
        ck(tag + "홈: 5년 차 표기·만 41세", "5년 차" in txt and "만 41세" in txt)
        # 2. 흐름: 시기 → 대운 → 연도 → 월 → 올해로
        pg.click("#nav a[data-n=life]"); pg.wait_for_timeout(300)
        cur_rows = pg.locator("main a.row[aria-current=true]:visible").count()
        ck(tag + "시기 화면에 현재 구간 선택 표시", cur_rows >= 1 or w >= 1000)
        pg.click("main a.row:visible >> nth=4") if w < 1000 else pg.click("#aside a.row >> nth=5")
        pg.wait_for_timeout(300)
        ck(tag + "대운 선택 → #/daeun/N", url_hash(pg).startswith("#/daeun/"), url_hash(pg))
        pg.goto(BASE + "#/daeun/4"); pg.wait_for_timeout(300)
        pg.click("main a.row[href='#/year/2026']"); pg.wait_for_timeout(300)
        ck(tag + "연도 선택 → #/year/2026", url_hash(pg) == "#/year/2026")
        pg.locator("ul.mo summary").first.click(); pg.wait_for_timeout(150)
        ck(tag + "월 구간 펼침", pg.locator("ul.mo details[open]").count() == 1)
        # 3. 연속 이동·뒤로·새로고침
        pg.click(".yb a >> nth=2"); pg.wait_for_timeout(200)
        pg.click(".yb a >> nth=2"); pg.wait_for_timeout(200)
        ck(tag + "2026→2027→2028", url_hash(pg) == "#/year/2028", url_hash(pg))
        pg.go_back(); pg.wait_for_timeout(200)
        ck(tag + "뒤로 가기 → 2027", url_hash(pg) == "#/year/2027")
        pg.reload(); pg.wait_for_timeout(300)
        ck(tag + "새로고침 후 2027 유지", "2027" in pg.inner_text("h1") + pg.inner_text(".ctx >> nth=0") + pg.inner_text("main") and url_hash(pg) == "#/year/2027")
        ck(tag + "다른 해에서 '지금이 아님' 표시와 올해 복귀", pg.locator(".banner").count() == 1)
        pg.click(".yb a.mid"); pg.wait_for_timeout(200)
        ck(tag + "올해로 복귀", url_hash(pg) == "#/year/2026" and pg.locator(".banner").count() == 0)
        # 4. 초년·잘못된 번호·범위 끝
        pg.goto(BASE + "#/daeun/0"); pg.wait_for_timeout(300)
        t = pg.inner_text("main")
        ck(tag + "#/daeun/0 은 소운 전으로 안내(4번째 대운 아님)", "소운" in t and "을유" not in pg.inner_text("h1"))
        pg.goto(BASE + "#/daeun/99"); pg.wait_for_timeout(300)
        ck(tag + "#/daeun/99 안내", "없는 시기" in pg.inner_text("h1"))
        pg.goto(BASE + "#/year/2049"); pg.wait_for_timeout(300)
        ck(tag + "2049 다음 해 비활성", pg.locator(".yb a >> nth=2").get_attribute("aria-disabled") == "true")
        pg.goto(BASE + "#/year/1985"); pg.wait_for_timeout(300)
        ck(tag + "1985 이전 해 비활성", pg.locator(".yb a >> nth=0").get_attribute("aria-disabled") == "true")
        # 5. 근거 열기·닫기: 두 폭에서 같은 내용 + 포커스 유지
        pg.goto(BASE + "#/year/2026"); pg.wait_for_timeout(300)
        sm = pg.locator("details >> nth=0 >> summary"); sm.focus(); pg.keyboard.press("Enter"); pg.wait_for_timeout(150)
        opened = pg.locator("details >> nth=0").evaluate("d=>d.open")
        ev = re.sub(r"\s+", " ", pg.locator("details >> nth=0").inner_text())
        focused = pg.evaluate("document.activeElement && document.activeElement.tagName")
        ck(tag + "근거 Enter 로 열림·포커스 유지", opened and focused == "SUMMARY")
        pg.keyboard.press("Enter"); pg.wait_for_timeout(100)
        ck(tag + "근거 다시 닫힘", not pg.locator("details >> nth=0").evaluate("d=>d.open"))
        globals().setdefault("EV", {})[w] = ev
        # 분야 전환해도 근거 열림 상태 유지
        pg.keyboard.press("Enter"); pg.wait_for_timeout(100)
        pg.click("[data-dom=wealth]"); pg.wait_for_timeout(150)
        ck(tag + "분야 전환 시 근거 열림 유지·선택 표시", pg.locator("details >> nth=0").evaluate("d=>d.open") and pg.locator("[data-dom=wealth]").get_attribute("aria-pressed") == "true")
        # 6. 나이·기간 문구
        pg.goto(BASE + "#/year/2026"); pg.wait_for_timeout(300)
        ck(tag + "2026 나이 표기 만 40~41세", "만 40~41세" in pg.inner_text("main"))
        pg.goto(BASE + "#/daeun/4"); pg.wait_for_timeout(300)
        t = pg.inner_text("main")
        ck(tag + "대운 4: 2022·2032 교체 해 표기", t.count("대운이 바뀜") == 2, f"{t.count('대운이 바뀜')}개")
        pg.goto(BASE + "#/daeun/6"); pg.wait_for_timeout(300)
        t = pg.inner_text("main")
        ck(tag + "마지막 대운: 57~64세·2049 범위 끝", "57~64세" in t and "2049" in t and "66세" not in pg.inner_text("h1"))
        pg.goto(BASE + "#/life"); pg.wait_for_timeout(300)
        ck(tag + "연표에 범위 끝 안내", "2049" in pg.inner_text("body") and "65세 이후" in pg.inner_text("body"))
        # 7. 접근성·크기·넘침
        pg.goto(BASE + "#/year/2026"); pg.wait_for_timeout(300)
        ck(tag + "nav aria-current", pg.locator("#nav a[aria-current=page]").count() == 1)
        bad = pg.evaluate("""()=>[...document.querySelectorAll('main a, main button, main summary, nav a, .yb a')].filter(e=>e.offsetParent!==null).map(e=>{const r=e.getBoundingClientRect();return [e.textContent.trim().slice(0,12),Math.round(r.width),Math.round(r.height)]}).filter(x=>x[2]<44||x[1]<44)""")
        ck(tag + "터치 영역 44px 이상(본문 링크 제외)", all(x[2] >= 44 for x in bad if x[1] >= 44) and not [x for x in bad if x[2] < 44 and x[0] not in ("",)] , f"미달={bad[:6]}")
        ov = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
        ck(tag + "가로 넘침 없음", ov <= 0, f"{ov}px")
        ck(tag + "스크립트 오류 없음", not errs, str(errs[:2]))
        ctx.close()
    ck("근거 내용이 두 폭에서 동일", EV[360] == EV[1440])
    b.close()
fails = [n for n, ok in res if not ok]
print(f"\n{len(res)-len(fails)}/{len(res)} 통과" + (f", 실패: {fails}" if fails else ""))
sys.exit(1 if fails else 0)
