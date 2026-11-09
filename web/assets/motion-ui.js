/* 명리 明理 — 움직임 계층 (v10.2). Motion(고정 버전 배포본, assets/vendor/motion-14.9.0.js) 위에서 '읽는 순서를 안내하는' 움직임만 만든다.
   원칙
   - 장식이 아니라 상태 변화를 이해시키는 용도: 결과가 나타나는 순서(결론 → 특징 → 내 사주 → 시기 흐름), 연도·분야 선택 시 내용 교체, 오행 막대의 크기, 구간 막대의 비율.
   - 사용자가 '움직임 줄이기'를 켰거나 Motion 을 못 불러오면 아무 것도 하지 않는다(내용은 이미 최종 상태).
   - 내용·판정과 무관하다: 이 파일은 DOM 의 opacity/transform/height 만 건드리고 텍스트·데이터를 읽거나 바꾸지 않는다.
   - 끝나면 인라인 스타일을 모두 치워 최종 상태가 CSS 와 같도록 한다(접근성 도구·인쇄·테스트에 잔여 변형 없음). */
(function(){
'use strict';
const M=(typeof window.Motion==='object'&&window.Motion)||null;
const mq=window.matchMedia?window.matchMedia('(prefers-reduced-motion: reduce)'):null;
const on=()=>!!(M&&typeof M.animate==='function'&&!(mq&&mq.matches));
const EASE=[0.22,0.61,0.36,1];
const arr=x=>x?(x.length!==undefined&&typeof x!=='string'&&!(x instanceof Element)?Array.from(x):[x]):[];
/* Motion 은 끝날 때 마지막 값을 인라인 스타일로 확정한다 → 그 확정이 끝난 뒤(두 프레임 + 짧은 지연)에 치워야 흔적이 남지 않는다 */
const later=fn=>requestAnimationFrame(()=>requestAnimationFrame(()=>setTimeout(fn,30)));
const clean=els=>els.forEach(e=>{if(e&&e.style){e.style.opacity='';e.style.transform='';e.style.transformOrigin='';e.style.willChange=''}});

/* 나타남: 처음 상태를 즉시 적용한 뒤 목표로. 실패하면 바로 최종 상태로 둔다. */
function appear(target,o){
  const els=arr(target).filter(Boolean);if(!els.length||!on())return null;
  o=o||{};const y=o.y===undefined?10:o.y,dur=o.duration||0.45,delay=o.delay||0,gap=o.stagger||0;
  try{
    const plain=!!o.plain;   // plain: 투명도만(transform·will-change:transform 이 있으면 안의 position:fixed 버튼이 그 요소 기준으로 그려진다)
    els.forEach(e=>{e.style.opacity='0';e.style.transform=(y&&!plain)?'translateY('+y+'px)':'';e.style.willChange=plain?'opacity':'opacity, transform'});
    const a=M.animate(els,plain?{opacity:[0,1]}:{opacity:[0,1],transform:[y?'translateY('+y+'px)':'none','none']},{duration:dur,ease:EASE,delay:gap?M.stagger(gap,{startDelay:delay}):delay});
    const done=()=>later(()=>clean(els));
    if(a&&a.finished&&a.finished.then)a.finished.then(done,done);else setTimeout(done,(dur+delay+gap*els.length)*1000+60);
    return a}
  catch(e){clean(els);return null}}

/* 막대가 차오름(오행 글자 수의 크기를 눈으로 보이게) */
function grow(fills,o){
  if(!on())return;o=o||{};
  arr(fills).forEach((f,i)=>{try{const t=f.style.height||'0%';f.style.height='0%';
    const a=M.animate(f,{height:['0%',t]},{type:'spring',stiffness:170,damping:22,delay:(o.delay||0)+i*0.06});
    const fin=()=>{f.style.height=t};if(a&&a.finished&&a.finished.then)a.finished.then(fin,fin);else fin()}catch(e){}})}

/* 구간 막대: 해 안의 실제 구간 비율이 왼쪽에서부터 펼쳐짐 */
function sweep(els,o){
  if(!on())return;o=o||{};const list=arr(els);if(!list.length)return;
  try{list.forEach(e=>{e.style.transformOrigin='left center';e.style.transform='scaleX(0)'});
    const a=M.animate(list,{transform:['scaleX(0)','scaleX(1)']},{duration:0.5,ease:EASE,delay:M.stagger(0.04,{startDelay:o.delay||0})});
    const d=()=>later(()=>clean(list));if(a&&a.finished&&a.finished.then)a.finished.then(d,d);else setTimeout(d,800)}catch(e){clean(list)}}

/* 연도·분야를 바꿀 때 내용이 갈아 끼워졌음을 알려 주는 짧은 전환(내용은 이미 바뀐 뒤) */
function panel(el){if(!el)return;appear(el,{y:6,duration:0.28})}

/* 인장: 결론 옆에 붉은 도장이 '찍힘'(크게 내려와 제자리). 최종 기울기는 CSS 가 가진다 */
function stampIn(el,o){
  if(!el||!on())return;o=o||{};
  try{el.style.opacity='0';el.style.willChange='opacity, transform';
    const a=M.animate(el,{opacity:[0,1],transform:['scale(2.4) rotate(-20deg)','scale(0.94) rotate(-6deg)','scale(1) rotate(-6deg)']},{duration:0.55,ease:[0.2,0.9,0.3,1.0],delay:o.delay||0});
    const d=()=>later(()=>clean([el]));if(a&&a.finished&&a.finished.then)a.finished.then(d,d);else setTimeout(d,900)}
  catch(e){clean([el])}}

/* 붓 밑줄: 왼쪽에서 오른쪽으로 그어짐 */
function brush(el,o){
  if(!el||!on())return;o=o||{};
  try{el.style.transformOrigin='left center';el.style.transform='scaleX(0)';
    const a=M.animate(el,{transform:['scaleX(0)','scaleX(1)']},{duration:0.7,ease:[0.4,0,0.2,1],delay:o.delay||0});
    const d=()=>later(()=>clean([el]));if(a&&a.finished&&a.finished.then)a.finished.then(d,d);else setTimeout(d,1000)}
  catch(e){clean([el])}}

/* ★(가장 달라지는 해) 표시가 반짝 커졌다 자리잡음 */
function twinkle(els,o){
  const list=arr(els).filter(e=>e&&e.textContent);if(!list.length||!on())return;o=o||{};
  try{list.forEach(e=>{e.style.display='inline-block';e.style.transform='scale(0)'});
    const a=M.animate(list,{transform:['scale(0) rotate(-90deg)','scale(1.5) rotate(10deg)','scale(1) rotate(0deg)']},{duration:0.6,delay:M.stagger(0.12,{startDelay:o.delay||0})});
    const d=()=>later(()=>{clean(list);list.forEach(e=>{e.style.display=''})});if(a&&a.finished&&a.finished.then)a.finished.then(d,d);else setTimeout(d,1200)}
  catch(e){clean(list);list.forEach(x=>{x.style.display=''})}}

/* 연도 선택 표시(인장 테두리)가 이전 연도에서 새 연도로 미끄러져 이동 — 무엇이 선택됐는지 눈으로 따라가게 한다 */
function slide(container,from,to){
  if(!container||!from||!to||!on())return;
  try{
    const c=container.getBoundingClientRect(),f=from.getBoundingClientRect(),t=to.getBoundingClientRect();
    const g=document.createElement('span');g.className='tl-ghost';g.setAttribute('aria-hidden','true');
    const box=r=>({left:(r.left-c.left)+'px',top:(r.top-c.top)+'px',width:r.width+'px',height:r.height+'px'});
    Object.assign(g.style,box(f));container.append(g);
    const b=box(t);
    const a=M.animate(g,{left:[g.style.left,b.left],top:[g.style.top,b.top],width:[g.style.width,b.width],height:[g.style.height,b.height],opacity:[1,1,0]},{duration:0.42,ease:[0.22,0.61,0.36,1]});
    const rm=()=>{if(g.parentNode)g.parentNode.removeChild(g)};
    if(a&&a.finished&&a.finished.then)a.finished.then(rm,rm);else setTimeout(rm,600)}
  catch(e){}}

/* 먹 번짐: 선택한 노드 자리에서 해 패널이 둥글게 퍼지며 열림(내용은 이미 바뀐 뒤) */
function ink(el,origin){
  if(!el||!on())return;
  try{
    const r=el.getBoundingClientRect(),o=origin?origin.getBoundingClientRect():null;
    const x=o?Math.max(0,Math.min(r.width,o.left+o.width/2-r.left)):r.width/2,y=o?Math.max(0,Math.min(r.height,o.top+o.height/2-r.top)):0;
    const from='circle(0px at '+x+'px '+y+'px)',to='circle('+Math.ceil(Math.hypot(Math.max(x,r.width-x),Math.max(y,r.height-y))+8)+'px at '+x+'px '+y+'px)';
    el.style.clipPath=from;el.style.opacity='0.2';
    const a=M.animate(el,{clipPath:[from,to],opacity:[0.2,1]},{duration:0.55,ease:EASE});
    const d=()=>later(()=>{clean([el]);el.style.clipPath=''});if(a&&a.finished&&a.finished.then)a.finished.then(d,d);else setTimeout(d,800)}
  catch(e){clean([el]);el.style.clipPath=''}}

/* 상생 순환도: 원이 하나씩 커지고(나무→불→흙→쇠→물) 화살표가 이어서 그려짐 */
function wheelIn(root,o){
  if(!root||!on())return;o=o||{};const nodes=arr(root.querySelectorAll('.wnode')),lines=arr(root.querySelectorAll('.wline'));if(!nodes.length)return;
  try{nodes.forEach(n=>{n.style.opacity='0';n.style.transformBox='fill-box';n.style.transformOrigin='center'});lines.forEach(l=>{l.style.strokeDasharray='1';l.style.strokeDashoffset='1'});
    const a=M.animate(nodes,{opacity:[0,1],transform:['scale(0)','scale(1)']},{duration:0.5,ease:[0.34,1.56,0.64,1],delay:M.stagger(0.12,{startDelay:o.delay||0})});
    const b=M.animate(lines,{strokeDashoffset:[1,0]},{duration:0.5,ease:EASE,delay:M.stagger(0.12,{startDelay:(o.delay||0)+0.25})});
    const dn=()=>later(()=>nodes.forEach(n=>{n.style.opacity='';n.style.transform='';n.style.transformBox='';n.style.transformOrigin=''}));
    const dl=()=>later(()=>lines.forEach(l=>{l.style.strokeDasharray='';l.style.strokeDashoffset=''}));
    if(a&&a.finished)a.finished.then(dn,dn);else dn();if(b&&b.finished)b.finished.then(dl,dl);else dl()}
  catch(e){nodes.forEach(n=>{n.style.opacity='';n.style.transform=''});lines.forEach(l=>{l.style.strokeDasharray='';l.style.strokeDashoffset=''})}}

/* 형광펜: 결론의 핵심 구절(‘…’)에 노란 밑칠이 왼쪽에서 번짐 */
function highlight(els,o){
  const list=arr(els);if(!list.length||!on())return;o=o||{};
  try{list.forEach(e=>{e.style.backgroundSize='0% 100%'});
    const a=M.animate(list,{backgroundSize:['0% 100%','100% 100%']},{duration:0.7,ease:[0.4,0,0.2,1],delay:M.stagger(0.2,{startDelay:o.delay||0})});
    const d=()=>later(()=>list.forEach(e=>{e.style.backgroundSize=''}));if(a&&a.finished&&a.finished.then)a.finished.then(d,d);else setTimeout(d,1400)}
  catch(e){list.forEach(x=>{x.style.backgroundSize=''})}}

/* 결과 화면이 나타나는 순서 = 읽는 순서 */
function results(root){
  if(!on()||!root)return;
  const q=s=>root.querySelectorAll(s),one=s=>root.querySelector(s);
  appear(one('.dash-bar'),{y:0,duration:0.3,plain:true});
  appear(one('.dash-conclusion'),{y:12,duration:0.5,delay:0.05});
  appear(q('.chg-item'),{y:8,duration:0.4,delay:0.3,stagger:0.08});
  highlight(q('.dash-conclusion .hl'),{delay:0.7});
  wheelIn(one('.me-elements'),{delay:0.6});
  appear(q('.trio-item'),{y:8,duration:0.4,delay:0.25,stagger:0.09});
  appear(q('.dash-me > *'),{y:8,duration:0.4,delay:0.4,stagger:0.07});
  grow(q('.me-elements .efill'),{delay:0.55});
  appear(q('.dash-flow > h2, .dash-flow > .flow-lead'),{y:8,duration:0.4,delay:0.45,stagger:0.07});
  appear(q('.timeline .tl-node'),{y:10,duration:0.4,delay:0.55,stagger:0.05});
  sweep(q('.timeline .segpart'),{delay:0.75});
  twinkle(q('.timeline .tl-star'),{delay:1.0});
  appear(q('.dgrid-wrap > h3, .dlegend'),{y:6,duration:0.35,delay:0.7,stagger:0.05});
  appear(q('.dgrid .cell'),{y:0,duration:0.3,delay:0.75,stagger:0.018});
  appear(one('.year-panel'),{y:8,duration:0.4,delay:0.9});
  const dom=one('.dash-domains');
  if(dom&&typeof M.inView==='function'){try{M.inView(dom,()=>{appear(dom.children,{y:10,duration:0.45,stagger:0.07});return undefined},{margin:'0px 0px -12% 0px'})}catch(e){}}
}

/* 입력 화면: 제목·안내 → 입력 구역이 위에서 아래로, 스크롤로 보일 때 나타남 */
function intro(){
  if(!on())return;
  appear(document.querySelectorAll('main > .kicker, main > h1, main > p.lead, main > ol.steps'),{y:10,duration:0.5,stagger:0.08});
  if(typeof M.inView==='function'){document.querySelectorAll('#f > fieldset, #f > .formrow, #f > p').forEach(fs=>{try{M.inView(fs,()=>{appear(fs,{y:12,duration:0.45});return undefined},{margin:'0px 0px -8% 0px'})}catch(e){}})}
}

/* 고정 컨트롤 바: 내용이 아래로 지나가면 경계선 그림자가 생겨 '떠 있음'을 알림(CSS 클래스만 바꾼다) */
let stickyOff=null;
function sticky(bar){
  if(stickyOff){try{stickyOff()}catch(e){}stickyOff=null}
  if(!bar)return;
  const upd=()=>{const off=parseFloat(getComputedStyle(bar).top)||0;bar.classList.toggle('stuck',getComputedStyle(bar).position==='sticky'&&bar.getBoundingClientRect().top<=off+1&&window.scrollY>40)};   // 고정 위치(머리글 아래 등)를 기준으로 판정
  window.addEventListener('scroll',upd,{passive:true});upd();
  stickyOff=()=>window.removeEventListener('scroll',upd);
}

if(document.getElementById('f'))intro();
window.MingliMotion={enabled:on,appear,grow,sweep,panel,wheelIn,highlight,stampIn,brush,twinkle,slide,ink,results,intro,sticky,version:M?'motion@14.9.0':null};
})();
