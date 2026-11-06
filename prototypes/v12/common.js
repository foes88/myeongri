/* v12 시안 공통 헬퍼. 데이터는 data/atlas.js(합성 명식 1985-05-15 10:00 여, 엔진 실제 출력)에서 온다.
   이 파일은 표시용 계산(나이·오행 색·구간 조회)만 한다. 명리 계산·판정은 하지 않는다. */
(function () {
  const A = window.ATLAS;
  const BIRTH = new Date('1985-05-15T10:00:00');
  const NOW = new Date('2026-11-06T09:00:00'); // 시안 기준일(고정)
  const NOW_YEAR = 2026;
  const STEM = { 甲: ['갑', 'wood'], 乙: ['을', 'wood'], 丙: ['병', 'fire'], 丁: ['정', 'fire'], 戊: ['무', 'earth'], 己: ['기', 'earth'], 庚: ['경', 'metal'], 辛: ['신', 'metal'], 壬: ['임', 'water'], 癸: ['계', 'water'] };
  const BRANCH = { 子: ['자', 'water'], 丑: ['축', 'earth'], 寅: ['인', 'wood'], 卯: ['묘', 'wood'], 辰: ['진', 'earth'], 巳: ['사', 'fire'], 午: ['오', 'fire'], 未: ['미', 'earth'], 申: ['신', 'metal'], 酉: ['유', 'metal'], 戌: ['술', 'earth'], 亥: ['해', 'water'] };
  const EL_KO = { wood: '나무', fire: '불', earth: '흙', metal: '쇠', water: '물' };
  const GOD_KO = { 比肩: '비견', 劫財: '겁재', 食神: '식신', 傷官: '상관', 偏財: '편재', 正財: '정재', 七殺: '편관', 正官: '정관', 偏印: '편인', 正印: '정인' };
  const GROUP_PLAIN = { 비겁: '나와 같은 기운(동료·경쟁)', 식상: '표현·기술의 기운', 재성: '재물·현실 자원의 기운', 관성: '직책·규율의 기운', 인성: '배움·도움의 기운' };
  const TONE = {
    opportunity: { sym: '▲', label: '기회', cls: 'opp' },
    mixed: { sym: '◆', label: '양면', cls: 'mix' },
    cautious: { sym: '▽', label: '다지기', cls: 'cau' },
    quiet: { sym: '–', label: '변화 적음', cls: 'qui' },
    steady: { sym: '–', label: '안정', cls: 'qui' },
    balance: { sym: '◆', label: '균형', cls: 'mix' },
    thin: { sym: '○', label: '근거 부족', cls: 'thn' },
  };
  const d = (s) => new Date(s + 'T00:00:00');
  const ageAt = (date) => { let a = date.getFullYear() - BIRTH.getFullYear(); const m = date.getMonth() - BIRTH.getMonth(); if (m < 0 || (m === 0 && date.getDate() < BIRTH.getDate())) a--; return a; };
  const ageOfYear = (y) => y - BIRTH.getFullYear(); // 해당 연도 말 기준(만 나이 근사: 생일 이후)
  const daeun = A.daeun.map((g) => Object.assign({}, g, { start: d(g.from), end: d(g.to), startAge: ageAt(d(g.from)), endAge: g.pillar ? ageAt(d(g.from)) + 10 : ageAt(d(g.to)) + 1 }));
  const current = daeun.find((g) => NOW >= g.start && NOW <= new Date(g.end.getTime() + 864e5));
  const daeunOfYear = (y) => daeun.find((g) => y >= g.start.getFullYear() && y <= g.end.getFullYear() && g.order === ((A.years[y] || {}).order)) || daeun.find((g) => g.order === (A.years[y] || {}).order);
  const yearsOf = (g) => Object.keys(A.years).map(Number).filter((y) => A.years[y].order === g.order).sort((a, b) => a - b);
  const parts = (p) => (p ? [p[0], p[1]] : [null, null]);
  const hangul = (p) => (p ? (STEM[p[0]] || [''])[0] + (BRANCH[p[1]] || [''])[0] : '');
  const el = (ch) => (STEM[ch] || BRANCH[ch] || [null, null])[1];
  const tone = (t) => TONE[t] || TONE.thin;
  const yearTone = (y) => (A.period10.years.find((v) => v.year === y) || null);
  const fmt = (dt) => `${dt.getFullYear()}.${String(dt.getMonth() + 1).padStart(2, '0')}.${String(dt.getDate()).padStart(2, '0')}`;
  const monthsLeft = (to) => { let m = (to.getFullYear() - NOW.getFullYear()) * 12 + (to.getMonth() - NOW.getMonth()); return { y: Math.floor(m / 12), m: m % 12 }; };
  const untilNext = () => { const nx = daeun.find((g) => g.order === current.order + 1); return nx ? Object.assign({ next: nx }, monthsLeft(nx.start)) : null; };
  const ganji = (p, cls) => p ? `<span class="gj ${cls || ''}"><b class="el-${el(p[0])}">${p[0]}</b><b class="el-${el(p[1])}">${p[1]}</b></span>` : '';
  const $ = (s, r) => (r || document).querySelector(s);
  const $$ = (s, r) => Array.from((r || document).querySelectorAll(s));
  const esc = (s) => String(s == null ? '' : s).replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const route = () => { const h = (location.hash || '#/home').slice(2).split('/'); return { name: h[0] || 'home', arg: h[1] || '' }; };
  const MAX_YEAR = 2049;
  const limits = A.limits; const calc = A.calc;
  window.V12 = { A, BIRTH, NOW, NOW_YEAR, STEM, BRANCH, EL_KO, GOD_KO, GROUP_PLAIN, TONE, daeun, current, daeunOfYear, yearsOf, parts, hangul, el, tone, yearTone, fmt, ageAt, ageOfYear, untilNext, monthsLeft, ganji, $, $$, esc, route, MAX_YEAR, limits, calc };
  // 공통 오행 색(밝은 바탕에서 글자 대비 4.5:1 이상 되는 값)
  const st = document.createElement('style');
  st.textContent = `.el-wood{color:#2b7a4b}.el-fire{color:#b23b2b}.el-earth{color:#85641a}.el-metal{color:#55606c}.el-water{color:#285a8d}
  .gj{display:inline-flex;flex-direction:column;align-items:center;line-height:1.05;font-family:"Noto Serif KR","Batang",serif;font-weight:700}
  .gj b{font-weight:700}`;
  document.head.appendChild(st);
})();
