"""화면에서 실제 접근성 수치를 재는 측정 도구(브라우저 안에서 계산). 테스트와 수동 점검이 같이 쓴다.
- 클릭 영역: 보이는 모든 링크·버튼·summary·입력·탭의 실제 영역(가로·세로 44px 이상)과 중심점이 다른 요소에 가려지지 않는지.
  입력 label 은 연결된 입력 요소와 함께 평가한다(label 단독으로 재지 않는다). label↔입력 연결 여부도 본다.
- 글자 크기: 보이는 모든 글자의 실제 렌더 크기(SVG 는 viewBox 배율 반영)가 14px 미만인 것.
- 대비: 글자색과 실제 배경(조상 배경·그라디언트의 모든 색 정지점·반투명 합성)의 대비. 일반 글자 4.5:1, 큰 글자 3:1.
- 제목: 보이는 제목의 수준(aria-level 우선)과 순서."""

PROBE = r"""
(() => {
  const vw = innerWidth, vh = innerHeight;
  const cv = document.createElement('canvas'); cv.width = cv.height = 1; const cx = cv.getContext('2d', {willReadFrequently: true});
  const rgba = (c) => { cx.clearRect(0,0,1,1); cx.fillStyle = '#000'; cx.fillStyle = c; cx.fillRect(0,0,1,1); const d = cx.getImageData(0,0,1,1).data; return [d[0], d[1], d[2], d[3]/255]; };
  const lum = ([r,g,b]) => { const f = v => { v/=255; return v<=.03928 ? v/12.92 : Math.pow((v+.055)/1.055, 2.4); }; return .2126*f(r)+.7152*f(g)+.0722*f(b); };
  const ratio = (a,b) => { const x = lum(a), y = lum(b); return (Math.max(x,y)+.05)/(Math.min(x,y)+.05); };
  const over = (top, bot) => { const a = top[3]; return [top[0]*a+bot[0]*(1-a), top[1]*a+bot[1]*(1-a), top[2]*a+bot[2]*(1-a), 1]; };
  const visible = (e) => { const r = e.getBoundingClientRect(); if (r.width <= 0 || r.height <= 0) return false;
    for (let n = e; n && n.nodeType === 1; n = n.parentElement) { const s = getComputedStyle(n); if (s.display === 'none' || s.visibility === 'hidden' || +s.opacity === 0) return false;
      if (n.tagName === 'DETAILS' && !n.open) { const sm = [...n.children].find(c => c.tagName === 'SUMMARY'); if (!(sm && (sm === e || sm.contains(e)))) return false; } }   // 닫힌 접힘의 내용은 보이지 않는다
    return true; };
  const name = (e) => (e.id ? '#'+e.id : '') + (e.className && typeof e.className === 'string' ? '.'+e.className.trim().split(/\s+/).slice(0,2).join('.') : '') || e.tagName.toLowerCase();
  const label = (e) => (e.getAttribute('aria-label') || e.textContent || e.value || e.placeholder || '').trim().replace(/\s+/g,' ').slice(0,18);
  const out = {touch: [], covered: [], label: [], small: [], contrast: [], headings: [], overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth, stats: {minTouchW: 999, minTouchH: 999, minPx: 999, minContrast: 99, interactive: 0, texts: 0}};

  // ---- 클릭 영역
  const inter = [...document.querySelectorAll('a[href],button,summary,input:not([type=hidden]),select,textarea,[role=tab],[role=button]')].filter(visible).filter(e => !e.closest('.skip') && !e.disabled);
  for (const e of inter) {
    let r = e.getBoundingClientRect(), tag = e.tagName;
    const isCheck = tag === 'INPUT' && /checkbox|radio/.test(e.type);
    let area = r;
    if (isCheck || tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA') {       // 입력은 연결된 label 과 함께 평가
      const lab = e.labels && e.labels[0];
      if (lab && visible(lab)) { const l = lab.getBoundingClientRect(); area = {left: Math.min(r.left,l.left), top: Math.min(r.top,l.top), right: Math.max(r.right,l.right), bottom: Math.max(r.bottom,l.bottom)}; area.width = area.right-area.left; area.height = area.bottom-area.top; }
      if (!lab && !e.getAttribute('aria-label') && !e.getAttribute('aria-labelledby') && !(isCheck && e.closest('label'))) out.label.push(name(e));
    }
    out.stats.interactive++; out.stats.minTouchW = Math.min(out.stats.minTouchW, Math.round(area.width)); out.stats.minTouchH = Math.min(out.stats.minTouchH, Math.round(area.height));
    if (area.width < 43.5 || area.height < 43.5) out.touch.push([name(e), label(e), Math.round(area.width), Math.round(area.height)]);
    // 가려짐: 보이는 영역의 중심점
    const cxp = Math.min(Math.max(r.left + r.width/2, 1), vw-1), cyp = Math.min(Math.max(r.top + r.height/2, 1), vh-1);
    if (r.top >= 0 && r.bottom <= vh && r.left >= 0 && r.right <= vw) { const t = document.elementFromPoint(cxp, cyp); const fixedTop = (n) => { for (; n && n.nodeType === 1; n = n.parentElement) if (getComputedStyle(n).position === 'fixed') return true; return false; };
    if (t && !fixedTop(t) && !(e === t || e.contains(t) || t.contains(e) || (e.labels && [...e.labels].some(l => l === t || l.contains(t))))) out.covered.push([name(e), label(e), name(t)]); }
  }

  // ---- 글자 크기 · 대비
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  while (walker.nextNode()) {
    const t = walker.currentNode; if (!t.nodeValue.trim()) continue; const e = t.parentElement; if (!e || seen.has(e)) continue; seen.add(e);
    if (e.closest('script,style,noscript,.skip') || !visible(e)) continue;
    const cs = getComputedStyle(e); let px = parseFloat(cs.fontSize);
    const svg = e.closest('svg'); if (svg) { const vb = svg.viewBox && svg.viewBox.baseVal; if (vb && vb.width) px *= svg.getBoundingClientRect().width / vb.width; }
    out.stats.texts++; out.stats.minPx = Math.min(out.stats.minPx, Math.round(px*100)/100);
    if (px < 13.95) out.small.push([name(e), t.nodeValue.trim().slice(0,14), Math.round(px*100)/100]);
    // 대비: 실제 배경(조상 배경색 합성 + 그라디언트의 모든 색 정지점 중 최악)
    let fg = rgba(cs.color); const bgs = [];
    let base = [255,255,255,1], stack = [];
    for (let n = e; n && n.nodeType === 1; n = n.parentElement) { const s = getComputedStyle(n); stack.push(s); }
    let solid = null; const grads = [];
    for (const s of stack) { const bi = s.backgroundImage; if (bi && bi !== 'none') { const cols = bi.match(/(rgba?\([^)]*\)|color\([^)]*\)|#[0-9a-f]{3,8})/gi) || []; if (cols.length) grads.push(cols.map(rgba)); } const bc = rgba(s.backgroundColor); if (bc[3] > 0 && !solid) solid = bc; if (bc[3] >= 1) break; }
    let under = solid ? over(solid, base) : base;
    const candidates = grads.length ? grads[0].map(g => over(g, under)) : [under];
    let worst = 99; for (const bg of candidates) { const f = fg[3] < 1 ? over(fg, bg) : fg; worst = Math.min(worst, ratio(f, bg)); }
    if (!(px >= 24 || (px >= 18.66 && +cs.fontWeight >= 700))) out.stats.minContrast = Math.min(out.stats.minContrast, Math.round(worst*100)/100);
    const large = px >= 24 || (px >= 18.66 && +cs.fontWeight >= 700);
    if (worst < (large ? 3 : 4.5)) out.contrast.push([name(e), t.nodeValue.trim().slice(0,14), Math.round(worst*100)/100]);
  }

  // ---- 제목(보이는 것만, aria-level 우선)
  for (const h of document.querySelectorAll('h1,h2,h3,h4,h5,h6,[role=heading]')) { if (!visible(h)) continue; const lv = +(h.getAttribute('aria-level') || (h.tagName.match(/^H(\d)$/) || [0,0])[1]); out.headings.push([lv, h.textContent.trim().slice(0,16)]); }
  return out;
})()
"""


def probe(page):
    return page.evaluate(PROBE)


def heading_problems(heads):
    """보이는 첫 제목은 1수준이고, 그 뒤로 수준이 한 단계보다 크게 건너뛰지 않는다(내려갈 때). 1수준은 하나."""
    bad = []
    if not heads:
        return ["제목 없음"]
    if heads[0][0] != 1:
        bad.append(f"첫 제목이 {heads[0][0]}수준: {heads[0][1]}")
    if sum(1 for h in heads if h[0] == 1) != 1:
        bad.append("1수준 제목이 하나가 아님: " + str([h for h in heads if h[0] == 1]))
    prev = heads[0][0]
    for lv, t in heads[1:]:
        if lv > prev + 1:
            bad.append(f"{prev}→{lv} 건너뜀: {t}")
        prev = lv
    return bad
