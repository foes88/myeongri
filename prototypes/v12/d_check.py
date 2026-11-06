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
        pg.click("main a.row[href^='#/year/2026']"); pg.wait_for_timeout(300)
        ck(tag + "연도 선택 → #/year/2026", url_hash(pg).startswith("#/year/2026"))
        pg.locator("ul.mo summary").first.click(); pg.wait_for_timeout(150)
        ck(tag + "월 구간 펼침", pg.locator("ul.mo details[open]").count() == 1)
        # 3. 연속 이동·뒤로·새로고침
        pg.click(".yb a >> nth=2"); pg.wait_for_timeout(200)
        pg.click(".yb a >> nth=2"); pg.wait_for_timeout(200)
        ck(tag + "2026→2027→2028", url_hash(pg).startswith("#/year/2028"), url_hash(pg))
        pg.go_back(); pg.wait_for_timeout(200)
        ck(tag + "뒤로 가기 → 2027", url_hash(pg).startswith("#/year/2027"))
        pg.reload(); pg.wait_for_timeout(300)
        ck(tag + "새로고침 후 2027 유지", "2027" in pg.inner_text("h1") + pg.inner_text(".ctx >> nth=0") + pg.inner_text("main") and url_hash(pg).startswith("#/year/2027"))
        ck(tag + "다른 해에서 '지금이 아님' 표시와 올해 복귀", pg.locator(".banner").count() == 1)
        pg.click(".yb a.mid"); pg.wait_for_timeout(200)
        ck(tag + "올해로 복귀", url_hash(pg).startswith("#/year/2026") and pg.locator(".banner").count() == 0)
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
        # 8. 지적 반영: 분야 본문 보존·출생 연도·포커스·교체 연도 맥락
        pg.goto(BASE + "#/year/2026"); pg.wait_for_timeout(300)
        doms = pg.evaluate("Object.keys(ATLAS.y2026)")
        for dm in doms:
            pg.click(f"[data-dom={dm}]"); pg.wait_for_timeout(80)
            want = pg.evaluate(f"(()=>{{const b=ATLAS.y2026['{dm}'];return [...((b.story_parts&&b.story_parts.length)?b.story_parts.map(p=>p.text):(b.story||[])),...(b.think||[]),...(b.counter||[])]}})()")
            got = re.sub(r"\s+", "", pg.inner_text("#domPanel"))
            miss = [t for t in want if re.sub(r"\s+", "", t) not in got]
            ck(tag + f"분야 {dm}: 본문·생각해 볼 점·반대 근거 {len(want)}개 전부 표시", not miss, f"누락 {len(miss)}")
        pg.goto(BASE + "#/year/1985"); pg.wait_for_timeout(300)
        t = pg.inner_text("main")
        ck(tag + "1985: 음수 나이 없음·'출생~만 0세'", "출생~만 0세" in t and not re.search(r"만 -\d", t) and not re.search(r"(?<![\d~])-\d+세", t))
        pg.goto(BASE + "#/daeun/0"); pg.wait_for_timeout(250)
        so = pg.inner_text("main"); row = pg.locator("a.row[href='#/daeun/0']").first
        base_ok = "0~7세" in so and "1992.08.08" in so
        sel_ok = row.get_attribute("aria-current") == "true" if w >= 1000 else True  # 모바일은 연표가 이 화면에 없다
        ck(tag + "소운 전 화면: 0~7세·첫 대운 시작일·연표 선택 표시", base_ok and sel_ok, so[:60].replace(chr(10), " "))
        pg.goto(BASE + "#/home"); pg.wait_for_timeout(250)
        pg.click(".btns .btn.alt"); pg.wait_for_timeout(300)
        foc = pg.evaluate("(()=>{const a=document.activeElement;return a&&a.tagName==='H1'&&a.offsetParent!==null&&a.textContent.trim().length>0})()")
        ck(tag + "홈→시기: 보이는 제목으로 포커스", foc, pg.evaluate("document.activeElement.tagName"))
        pg.goto(BASE + "#/daeun/4"); pg.wait_for_timeout(250)
        pg.click("main a.row[href='#/year/2032/4']"); pg.wait_for_timeout(300)
        crumb = pg.evaluate("[...document.querySelectorAll('main .ctx a')].slice(0,2).map(a=>a.getAttribute('href'))")
        asd = pg.evaluate("document.querySelector('#aside h2') ? document.querySelector('#aside h2').textContent : ''")
        ck(tag + "2032(교체 해): 두 대운이 각각 별도 링크(4·5)", crumb == ["#/daeun/4", "#/daeun/5"], str(crumb))
        ck(tag + "대운 4에서 진입하면 대운 4 맥락 유지(PC 목록 제목)", (w < 1000) or "을유" in asd, asd)
        pg.goto(BASE + "#/year/2032/5"); pg.wait_for_timeout(250)
        ok5 = w < 1000 or "병술" in pg.evaluate("document.querySelector('#aside h2').textContent")
        ck(tag + "대운 5에서 진입하면 대운 5 맥락", ok5)
        pg.goto(BASE + "#/year/2032"); pg.wait_for_timeout(250)
        ck(tag + "교체 해 설명 문구(8월 8일 무렵)", "8월 8일 무렵" in pg.inner_text("main"), pg.inner_text(".ctx >> nth=1")[:60])
        pg.goto(BASE + "#/year/2028"); pg.wait_for_timeout(250)
        ck(tag + "2028 중: 상단 메뉴는 '연도 풀이'(올해와 구분)", pg.inner_text("#nav a[aria-current=page]").strip() == "연도 풀이")
        pg.goto(BASE + "#/year/2026"); pg.wait_for_timeout(250)
        ck(tag + "월 목록에 펼침 표시(▾)", pg.evaluate("getComputedStyle(document.querySelector('ul.mo summary'),'::after').content").strip('"') == "▾")
        ck(tag + "월 목록 범위 명시(종합)", pg.locator("main h2", has_text="월별 종합 흐름").count() == 1 and "분야와 무관" in pg.inner_text("main"))
        pg.goto(BASE + "#/daeun/4"); pg.wait_for_timeout(250)
        ck(tag + "현재 대운에 '올해 풀이 바로 보기'", pg.locator("text=올해 풀이 바로 보기").count() >= 1)
        h2s = pg.evaluate("[...document.querySelectorAll('main h2')].map(e=>e.textContent)")
        ok_order = pg.evaluate("(()=>{const l=document.querySelector('main .rows');const n=document.querySelector('main .note');return l&&n&&(l.compareDocumentPosition(n)&Node.DOCUMENT_POSITION_FOLLOWING)>0})()")
        ck(tag + "대운 상세: 연도 목록이 미제공 안내보다 먼저", ok_order)
        # 7. 접근성·크기·넘침
        pg.goto(BASE + "#/year/2026"); pg.wait_for_timeout(300)
        ck(tag + "nav aria-current", pg.locator("#nav a[aria-current=page]").count() == 1)
        for route_ in ("#/home", "#/life", "#/daeun/4", "#/year/2026", "#/year/2032/4"):
            pg.goto(BASE + route_); pg.wait_for_timeout(250)
            bad = pg.evaluate("""()=>[...document.querySelectorAll('a, button, summary')].filter(e=>e.offsetParent!==null||e.getClientRects().length).filter(e=>{const r=e.getBoundingClientRect();return r.width>0&&r.height>0}).map(e=>{const r=e.getBoundingClientRect();return [e.textContent.trim().slice(0,10),Math.round(r.width),Math.round(r.height)]}).filter(x=>x[1]<44||x[2]<44)""")
            ck(tag + f"{route_} 모든 링크·버튼 너비·높이 44px 이상", not bad, f"미달={bad[:5]}")
        ov = pg.evaluate("document.documentElement.scrollWidth - innerWidth")
        ck(tag + "가로 넘침 없음", ov <= 0, f"{ov}px")
        ck(tag + "스크립트 오류 없음", not errs, str(errs[:2]))
        ctx.close()
    ck("근거 내용이 두 폭에서 동일", EV[360] == EV[1440])
    b.close()
fails = [n for n, ok in res if not ok]
print(f"\n{len(res)-len(fails)}/{len(res)} 통과" + (f", 실패: {fails}" if fails else ""))
sys.exit(1 if fails else 0)
