"""화면에서 실제 접근성 수치를 재는 측정 도구(브라우저 안에서 계산). 테스트와 수동 점검이 같이 쓴다.

측정하는 것
- 클릭 영역: 보이는 링크·버튼·summary·탭·입력. 링크·버튼·summary·탭은 요소 자신의 영역(가로·세로 44px 이상).
  글자 입력(text/select/textarea)은 입력 자신이 실제 탭 대상이므로 입력 자신의 영역을 잰다(label 과 합친 바깥 사각형을 쓰지 않는다).
  체크박스·라디오는 label 을 눌러도 켜지므로 연결된 label(감싼 label 포함) 영역으로 잰다. label↔입력 연결이 없으면 위반.
- 가려짐: 요소를 화면 가운데로 스크롤한 뒤 영역 안 5개 점(중심 + 안쪽 네 점)이 다른 요소(고정·덮개 포함)에 가려지는지.
  중심이 가려지거나 과반이 가려지면 위반. 고정 바 아래로 스크롤되는 정상 동작은 가운데 스크롤로 걸러낸다.
- 글자 크기: 보이는 글자(요소 글자 + ::before/::after 내용)의 실제 렌더 크기(SVG 는 viewBox 배율 반영) 14px 미만.
- 대비: 실제 글자색(SVG 는 fill, 불투명도 곱 반영)과 실제 배경(조상 배경색 합성 + 그라디언트의 모든 색 정지점 중 최악). 일반 4.5:1, 큰 글자 3:1.
- 제목: 보이는 제목의 수준(aria-level 우선)과 순서.

측정하지 못하는 것(통과를 이 범위 밖으로 넓게 해석하지 않는다): 이미지·url() 배경 위 글자(unmeasuredBg 로 개수만 센다), 그림자·블렌드 모드·필터·변형으로 바뀐 색,
확대(200%)·고대비·스크린리더 음성, 마우스 올림/눌림 상태의 색, 캔버스 안 글자, 닫힌 접힘 내용(열어서 따로 잰다)."""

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
  const out = {touch: [], covered: [], label: [], small: [], contrast: [], headings: [], overflow: document.documentElement.scrollWidth > document.documentElement.clientWidth,
    stats: {minTouchW: 999, minTouchH: 999, minPx: 999, minContrast: 99, interactive: 0, texts: 0, pseudo: 0, unmeasuredBg: 0}};
  const sx = scrollX, sy = scrollY;

  // ---- 클릭 영역 + 가려짐
  const inter = [...document.querySelectorAll('a[href],button,summary,input:not([type=hidden]),select,textarea,[role=tab],[role=button]')].filter(visible).filter(e => !e.closest('.skip') && !e.disabled);
  for (const e of inter) {
    const tag = e.tagName, isCheck = tag === 'INPUT' && /checkbox|radio/.test(e.type), isField = tag === 'INPUT' || tag === 'SELECT' || tag === 'TEXTAREA';
    let target = e, hasLabel = true;
    if (isField) {
      const labs = e.labels ? [...e.labels].filter(visible) : [];
      hasLabel = labs.length > 0 || !!e.getAttribute('aria-label') || !!e.getAttribute('aria-labelledby');
      if (!hasLabel) out.label.push(name(e));
      if (isCheck && labs.length) { target = labs.reduce((a, b) => (a.getBoundingClientRect().width * a.getBoundingClientRect().height >= b.getBoundingClientRect().width * b.getBoundingClientRect().height ? a : b)); }   // 체크박스·라디오: label 이 탭 대상
    }
    let r = target.getBoundingClientRect();
    out.stats.interactive++; out.stats.minTouchW = Math.min(out.stats.minTouchW, Math.round(r.width)); out.stats.minTouchH = Math.min(out.stats.minTouchH, Math.round(r.height));
    if (r.width < 43.5 || r.height < 43.5) out.touch.push([name(e), label(e), Math.round(r.width), Math.round(r.height)]);
    // 가려짐: 가운데로 스크롤한 뒤 영역 안 5개 점 검사
    e.scrollIntoView({block: 'center', inline: 'center'});
    r = e.getBoundingClientRect();
    if (r.width > 0 && r.height > 0) {
      const pts = [[.5,.5],[.25,.25],[.75,.25],[.25,.75],[.75,.75]].map(([a,b]) => [r.left + r.width*a, r.top + r.height*b]).filter(([x,y]) => x >= 0 && y >= 0 && x < vw && y < vh);
      const related = (t) => t && (e === t || e.contains(t) || t.contains(e) || (e.labels && [...e.labels].some(l => l === t || l.contains(t))));
      const hits = pts.map(([x,y]) => document.elementFromPoint(x, y));
      const bad = hits.filter(t => !related(t)); const centerBad = hits[0] && !related(hits[0]);
      if (pts.length && (centerBad || bad.length * 2 > pts.length)) out.covered.push([name(e), label(e), name(bad[0] || hits[0])]);
    }
  }
  scrollTo(sx, sy);

  // ---- 글자 크기 · 대비 (요소 글자 + 가상 요소 내용)
  const effOpacity = (e) => { let o = 1; for (let n = e; n && n.nodeType === 1; n = n.parentElement) o *= +getComputedStyle(n).opacity; return o; };
  const bgCandidates = (e) => {
    let base = [255,255,255,1], stack = [];
    for (let n = e; n && n.nodeType === 1; n = n.parentElement) stack.push(getComputedStyle(n));
    let solid = null; const grads = [];
    for (const s of stack) { const bi = s.backgroundImage;
      if (bi && bi !== 'none') { const cols = bi.match(/(rgba?\([^)]*\)|color\([^)]*\)|#[0-9a-f]{3,8})/gi) || []; if (cols.length) grads.push(cols.map(rgba)); else out.stats.unmeasuredBg++; }
      const bc = rgba(s.backgroundColor); if (bc[3] > 0 && !solid) solid = bc; if (bc[3] >= 1) break; }
    const under = solid ? over(solid, base) : base;
    return grads.length ? grads[0].map(g => over(g, under)) : [under];
  };
  const check = (e, cs, text, isSvg, pseudo) => {
    let px = parseFloat(cs.fontSize);
    const svg = e.closest('svg'); if (svg) { const vb = svg.viewBox && svg.viewBox.baseVal; if (vb && vb.width) px *= svg.getBoundingClientRect().width / vb.width; }
    out.stats.texts++; if (pseudo) out.stats.pseudo++; out.stats.minPx = Math.min(out.stats.minPx, Math.round(px*100)/100);
    const tag = pseudo ? name(e) + pseudo : name(e);
    if (px < 13.95) out.small.push([tag, text.slice(0,14), Math.round(px*100)/100]);
    let fg = rgba(isSvg ? (cs.fill && cs.fill !== 'none' ? cs.fill : cs.color) : cs.color);
    let a = fg[3] * effOpacity(e) * (isSvg ? +(cs.fillOpacity || 1) : 1);
    fg = [fg[0], fg[1], fg[2], a];
    let bgs = bgCandidates(e);
    if (isSvg) { const sh = e.parentElement && e.parentElement.querySelector('circle,rect,ellipse,path,polygon'); const tr = e.getBoundingClientRect(), sr = sh ? sh.getBoundingClientRect() : null, inside = sr && (tr.left + tr.width/2) >= sr.left && (tr.left + tr.width/2) <= sr.right && (tr.top + tr.height/2) >= sr.top && (tr.top + tr.height/2) <= sr.bottom;
      if (sh && inside) { const f = rgba(getComputedStyle(sh).fill); if (f[3] > 0) bgs = [over([f[0], f[1], f[2], f[3] * +(getComputedStyle(sh).fillOpacity || 1)], bgs[0])]; } }   // SVG 글자는 같은 묶음의 도형 색 위에 있다
    let worst = 99; for (const bg of bgs) { worst = Math.min(worst, ratio(over(fg, bg), bg)); }
    const large = px >= 24 || (px >= 18.66 && +cs.fontWeight >= 700);
    if (!large) out.stats.minContrast = Math.min(out.stats.minContrast, Math.round(worst*100)/100);
    if (worst < (large ? 3 : 4.5)) out.contrast.push([tag, text.slice(0,14), Math.round(worst*100)/100]);
  };
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  while (walker.nextNode()) {
    const t = walker.currentNode; if (!t.nodeValue.trim()) continue; const e = t.parentElement; if (!e || seen.has(e)) continue; seen.add(e);
    if (e.closest('script,style,noscript,.skip') || !visible(e)) continue;
    check(e, getComputedStyle(e), t.nodeValue.trim(), !!e.closest('svg'), '');
  }
  for (const e of document.body.querySelectorAll('*')) {
    if (e.closest('script,style,noscript,.skip,svg') || !visible(e)) continue;
    for (const ps of ['::before', '::after']) { const cs = getComputedStyle(e, ps); let c = cs.content;
      if (!c || c === 'none' || c === 'normal') continue; c = c.replace(/^["']|["']$/g, '').trim(); if (!c || /^url\(/.test(c)) continue;
      if (cs.display === 'none') continue; check(e, cs, c, false, ps); }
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
