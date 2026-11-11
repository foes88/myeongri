/* v10.1 대시보드형 결과 화면. 기존 API 응답(answer.verdict)을 ViewModel 로 한 번 재구성해 모든 영역이 같은 데이터·같은 선택 상태({year, domain})를 참조한다.
   새 점수·확률을 만들지 않는다(엔진이 준 상태와 문장만 배치). 내부 근거 ID·전문 용어는 다루지 않는다. */
(function(){
'use strict';
const TV={opportunity:['▲','기회','t-opp'],cautious:['▽','주의','t-cau'],mixed:['◆','양면','t-mix'],thin:['?','근거 부족','t-thin'],quiet:['–','변화 없음','t-quiet'],steady:['●','안정','t-steady'],balance:['○','균형','t-steady']};
const tv=t=>TV[t]||['·','','t-quiet'];
const first=t=>{const m=String(t||'').match(/^.*?[.!?](\s|$)/);return m?m[0].trim():String(t||'')};
const rest=t=>String(t||'').slice(first(t).length).trim();
const key18=t=>String(t||'').replace(/\s+/g,'').slice(0,18);
const bigrams=t=>{const s=String(t||'').replace(/[\s·.,!?‘’“”()\-—:]/g,''),o=new Set();for(let i=0;i<s.length-1;i++)o.add(s.slice(i,i+2));return o};
const dice=(a,b)=>{const A=bigrams(a),B=bigrams(b);if(!A.size||!B.size)return 0;let c=0;A.forEach(x=>{if(B.has(x))c++});return 2*c/(A.size+B.size)};
const SAME_MEANING=0.4;   // 합성 5개 연도 측정에서 실제 반복은 0.42~0.51, 무관한 쌍은 0.3 미만
const E=(t,txt,cls)=>{const e=document.createElement(t);if(txt!==undefined&&txt!==null)e.textContent=txt;if(cls)e.className=cls;return e};
const A=(e,o)=>{Object.entries(o).forEach(([k,v])=>e.setAttribute(k,v));return e};

/* ---------- v12 화면 경로(URL 해시): #/home/2027 · #/year/2027[/분야] · #/basis/2027 ----------
   출생 정보는 URL 에 담지 않는다(해시는 브라우저 기록에 남는다). 해시에는 화면·연도·분야만 있다. */
const VIEWS=['home','year','basis','life','daeun'];
function parseHash(){const m=/^#\/(home|year|basis|life|daeun)(?:\/(\d{1,4}))?(?:\/([a-z_]+))?(?:\/d(\d{1,2}))?$/.exec(location.hash||'');if(!m)return null;
  const v=m[1];let year=null,order=null;
  if(v==='daeun'){if(m[2]===undefined||m[3]||m[4]!==undefined)return null;order=+m[2]}
  else if(v==='life'){if(m[2]!==undefined||m[3]||m[4]!==undefined)return null}
  else{if(m[2]!==undefined){if(m[2].length!==4)return null;const y=+m[2];year=y>=1901&&y<=2049?y:null}if(m[4]!==undefined)order=+m[4]}
  return {view:v,year,domain:m[3]||null,order}}
/* 화면 주소: 홈·연도 풀이·근거는 연도, 연도 풀이는 분야·(진입한 대운), 시기는 #/life, 대운 상세는 #/daeun/순번 */
function hashOf(view,year,domain,order){
  if(view==='life')return '#/life';
  if(view==='daeun')return '#/daeun/'+(order===null||order===undefined?0:order);
  let h='#/'+view+(year?'/'+year:'');
  if(view==='year'){if(domain&&domain!=='overall')h+='/'+domain;if(order!==null&&order!==undefined)h+='/d'+order}
  return h}
const thisYear=()=>new Date().getFullYear();
/* 입력한 양력 생일로만 나이를 계산한다. 음력 입력은 실제 양력 생일을 응답에서 얻을 수 없어 나이를 표시하지 않는다(잘못된 나이를 보이지 않는다) */
function birthDate(){const cal=document.getElementById('cal');if(cal&&cal.value==='lunar')return null;const el=document.getElementById('date');const m=el&&/^(\d{4})-(\d\d)-(\d\d)$/.exec(el.value||'');return m?new Date(+m[1],+m[2]-1,+m[3]):null}
function ageAt(b,d){let a=d.getFullYear()-b.getFullYear();const m=d.getMonth()-b.getMonth();if(m<0||(m===0&&d.getDate()<b.getDate()))a--;return a}
/* 엔진의 한 해는 양력 1월 1일~12월 31일(입춘 앞뒤로 구간만 나눈다)이므로 같은 기준(양력 1~12월)의 만 나이를 적는다. 출생 전 부분은 '출생~' */
function ageText(y){const b=birthDate();if(!b||y===null||y===undefined)return '';const a=ageAt(b,new Date(y,0,1)),c=ageAt(b,new Date(y,11,31));if(c<0)return '';if(a<0)return '출생~만 '+c+'세';return a===c?'만 '+a+'세':'만 '+a+'~'+c+'세'}

/* ---------- ViewModel ---------- */
function buildVM(a){
  const v=a.verdict,multi=v.mode==='multi',ys=(a.years||[]).slice();
  const blocksOf=y=>multi?((v.detail&&v.detail[String(y)]||{}).blocks||[]):(v.blocks||[]);
  const b0=blocksOf(ys[0]);
  const domains=b0.map(b=>({domain:b.domain,name:b.name}));
  const rows=multi?((v.period&&v.period.years)||[]):ys.map(y=>{const o=blocksOf(y).find(b=>b.domain==='overall')||blocksOf(y)[0]||{};return {year:y,tone:o.tone,line:null,change:null,caution:null,standout:false,why:''}});
  const ss=(v.profile&&v.profile.sipsung)||null;
  return {a,v,multi,years:ys,domains,rows,blocksOf,profile:v.profile||null,ss,
    row:y=>rows.find(r=>r.year===y)||{year:y},
    block:(y,d)=>blocksOf(y).find(b=>b.domain===d)||null,
    theme:y=>((ss&&ss.years)||[]).find(z=>z.year===y)||null,
    seg:y=>((v.segments||{})[String(y)])||[],
    months:y=>((v.months||{})[String(y)])||null};
}

/* ---------- 선택 상태 ---------- */
function makeState(vm,K){const ov=vm.domains.find(d=>d.domain==='overall'),H=parseHash();
  const inVm=y=>y!==null&&y!==undefined&&vm.years.indexOf(y)>=0;
  const year=K&&inVm(K.year)?K.year:(H&&inVm(H.year)?H.year:(vm.years[0]!==undefined?vm.years[0]:null));
  const hd=H&&H.domain&&inVm(H.year)&&H.year===year?H.domain:null,kd=K&&K.domain;
  const domain=[kd,hd].find(d=>d&&vm.domains.some(x=>x.domain===d))||((ov||vm.domains[0]||{}).domain||'overall');
  const hv=H&&(H.year===null||inVm(H.year))?H.view:null;
  const view=K&&VIEWS.indexOf(K.view)>=0?K.view:(hv||'home');
  const order=K&&K.order!==undefined?K.order:(H&&H.order!==undefined?H.order:null);
  return {year,domain,view,order}}
function keepSel(delta){const m=window.MingliSel;delta=delta||0;window.MingliKeep=m?{view:m.view,order:m.order,year:m.year===null||m.year===undefined?null:m.year+delta,domain:m.domain,month:delta?null:(m.month||null),monthOpen:!!MS.open}:null}
function scrollToDomains(root){const el=root.querySelector('.dash-domains');if(!el)return;const r=el.getBoundingClientRect();
  if(r.top>window.innerHeight*0.75||r.bottom<0){const red=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;el.scrollIntoView({block:'start',behavior:red?'auto':'smooth'})}}

/* ---------- A 컨트롤 바 ---------- */
function controlBar(vm){
  const n=vm.years.length,bar=E('div',null,'dash-bar');
  const span=n?(n>1?vm.years[0]+'–'+vm.years[n-1]+'년':vm.years[0]+'년'):'타고난 사주';
  const seg=E('div',null,'dash-seg');A(seg,{role:'group','aria-label':'분석 기간'});
  [['1년',1,'to1'],['5년',5,'to5'],['10년',10,'to10']].forEach(([lab,k,id])=>{const b=E('button',lab,'segbtn');b.type='button';b.id='dash-'+id;A(b,{'aria-pressed':String(n===k),'data-act':id});
    b.onclick=()=>{keepSel();if(id==='to1'){const y1=document.getElementById('y1');if(y1&&window.MingliSel&&window.MingliSel.year)y1.value=window.MingliSel.year}const t=document.getElementById(id);if(t)t.click()};seg.append(b)});
  const nav=E('div',null,'dash-nav');A(nav,{role:'group','aria-label':'분석 연도 이동'});
  const pv=E('button','◀ 이전 해','navbtn');pv.type='button';pv.id='dash-prev';pv.onclick=()=>{keepSel(-1);const t=document.getElementById('yprev');if(t)t.click()};
  const cur=E('span',span,'navcur');cur.id='dash-span';A(cur,{'aria-live':'polite'});
  const nx=E('button','다음 해 ▶','navbtn');nx.type='button';nx.id='dash-next';nx.onclick=()=>{keepSel(1);const t=document.getElementById('ynext');if(t)t.click()};
  const td=E('button','올해로','navbtn');td.type='button';td.id='dash-today';   // 다른 해를 보고 있을 때 올해로 돌아간다(범위 밖이면 다시 분석)
  nav.append(pv,cur,td,nx);
  const ed=E('button','입력 수정','navbtn ghost');ed.type='button';ed.id='dash-edit';ed.onclick=()=>{const t=document.getElementById('formedit');if(t)t.click()};
  bar.append(seg,nav,ed);return bar}

/* ---------- v12 화면 이동·맥락·홈 행동 ---------- */
function viewNav(){
  const n=E('nav',null,'dash-views');A(n,{'aria-label':'결과 화면'});
  [['home','홈'],['life','시기'],['year','연도 풀이'],['basis','내 사주·근거']].forEach(([v,t])=>{const a=E('a',t);a.dataset.view=v;a.href='#/'+v;n.append(a)});return n}
function ctxBar(){const c=E('div',null,'dash-ctx');c.append(E('p',null,'ctx-line'),E('div',null,'ctx-banner'),E('p',null,'ctx-note'));return c}
function homeButtons(vm){
  const row=E('div',null,'dash-home-actions');   // 홈의 행동: 주행동(이 해 자세히 읽기) + 보조(인생 전체 시기 보기). 머리 문장 바로 아래
  const open=E('a','이 해 자세히 읽기','dbtn');open.id='dash-open-year';open.href='#/year';row.append(open);
  const life=E('a','인생 전체 시기 보기','dbtn alt');life.id='dash-open-life';life.href='#/life';row.append(life);
  return row}
/* 분석한 다른 해 탐색(시기별 흐름·분야×연도 표)은 홈에서는 접어 둔다. 연도 풀이에서는 펼쳐진 채 그대로 있다 */
function flowFold(vm,S,sel){
  const n=vm.years.length,span=n>1?vm.years[0]+'–'+vm.years[n-1]+'년':(n?vm.years[0]+'년':'');
  const d=E('details',null,'dash-flowfold');const sm=E('summary');sm.append(E('b',n>1?'분석한 다른 해 살펴보기':'분야별 판정 한눈에 보기'),E('span','  '+span,'sum-hint'));
  d.append(sm,flow(vm,S,sel));return d}
function homeLinks(){
  const links=E('div',null,'dash-links dash-home-links');
  const b=E('a',null,'dlink');b.id='dash-open-basis';b.href='#/basis';b.append(E('span','내 사주 요약과 해석의 근거·한계'),E('span','›','chev'));A(b.lastChild,{'aria-hidden':'true'});links.append(b);return links}

/* ---------- v12 3단계: 인생 전체 시기(대운) 화면 ---------- */
const GROUP_PLAIN={비겁:'나와 같은 기운(동료·경쟁)',식상:'표현·기술의 기운',재성:'재물·현실 자원의 기운',관성:'직책·규율의 기운',인성:'배움·도움의 기운'};
const fmtD=iso=>{const m=/^(\d{4})-(\d\d)-(\d\d)/.exec(iso||'');return m?m[1]+'.'+m[2]+'.'+m[3]:''};
const fmtDate=d=>d.getFullYear()+'.'+String(d.getMonth()+1).padStart(2,'0')+'.'+String(d.getDate()).padStart(2,'0');
const mdText=iso=>{const m=/^\d{4}-(\d\d)-(\d\d)/.exec(iso||'');return m?(+m[1])+'월 '+(+m[2])+'일':''};
/* ---------- 내 사주·근거: 원국(네 기둥) · 계산 상태를 해석의 근거와 나눠 위에 보인다 ----------
   네 기둥·계산 상태는 실제 응답 값을 그대로 쓴다(새 계산·새 해석 없음). 글자 뜻은 한글 독음과 오행 이름으로만 풀고, 개수를 강약·길흉으로 말하지 않는다. */
const STEM_KO={甲:['갑','나무'],乙:['을','나무'],丙:['병','불'],丁:['정','불'],戊:['무','흙'],己:['기','흙'],庚:['경','쇠'],辛:['신','쇠'],壬:['임','물'],癸:['계','물']};
const BRANCH_KO={子:['자','물'],丑:['축','흙'],寅:['인','나무'],卯:['묘','나무'],辰:['진','흙'],巳:['사','불'],午:['오','불'],未:['미','흙'],申:['신','쇠'],酉:['유','쇠'],戌:['술','흙'],亥:['해','물']};
const PILLAR_NAME=[['year','태어난 해'],['month','태어난 달'],['day','태어난 날'],['hour','태어난 시각']];
/* 내용은 '내 사주·근거' 화면에 들어갈 때만 채우고 다른 화면에서는 비운다(한자 표가 홈·연도 풀이에 중복으로 남지 않게) */
function basisSaju(){return E('section',null,'basis-saju')}
function fillSaju(sec){
  const pre=window.MingliPre||{},P=pre.pillars;
  if(!P){sec.hidden=true;return sec}
  sec.hidden=false;
  const h2=E('h2','내 사주(네 기둥)');h2.setAttribute('aria-level','2');sec.append(h2);
  sec.append(E('p','태어난 해·달·날·시각을 각각 한자 두 글자로 적은 것입니다. 위 글자는 하늘 기운, 아래 글자는 땅 기운이며, 아래에 한글 읽기와 다섯 기운(나무·불·흙·쇠·물) 이름을 함께 적었습니다.','small muted'));
  const tb=window.MingliPillarTable?window.MingliPillarTable(P):null;if(tb)sec.append(tb);
  const dl=E('dl',null,'saju-read');
  PILLAR_NAME.forEach(([k,nm])=>{const v=P[k];if(!v)return;const s0=STEM_KO[v[0]]||['',''],b0=BRANCH_KO[v[1]]||['',''];
    dl.append(E('dt',nm+(k==='day'?' · 나의 중심':'')),E('dd',v+' — '+s0[0]+b0[0]+'. 위 글자 '+s0[0]+'('+s0[1]+' 기운), 아래 글자 '+b0[0]+'('+b0[1]+' 기운)'))});
  sec.append(dl);
  if(P.day){const s0=STEM_KO[P.day[0]]||['',''];sec.append(E('p','나의 중심은 태어난 날의 하늘 글자 '+P.day[0]+'('+s0[0]+', '+s0[1]+' 기운)입니다. 풀이에서 나를 대표하는 글자로 삼는 전통의 기준이며, 사람의 우열을 가리는 뜻이 아닙니다.','saju-me'))}
  if(!P.hour){const n=E('div',null,'v12-note');n.append(E('p','출생 시각을 입력하지 않아 태어난 시각의 기둥은 계산하지 않았습니다. 시각을 아시면 입력해 다시 분석하면 네 기둥이 모두 나옵니다.'));sec.append(n)}
  const c=pre.calc;
  if(c){const h2b=E('h2','계산 상태');h2b.setAttribute('aria-level','2');sec.append(h2b);
    const box=E('div',null,'calc calc-'+(c.level||''));box.append(E('p',c.title||'','saju-calc-title'));
    const ul=E('ul');(c.items||[]).forEach(t=>ul.append(E('li',t)));(c.alerts||[]).forEach(t=>ul.append(E('li',String(t))));box.append(ul);sec.append(box)}
  const h2c=E('h2','해석의 근거와 한계');h2c.setAttribute('aria-level','2');sec.append(h2c);
  return sec}
function basisHead(){const h=E('h1','내 사주와 해석의 근거','basis-h1');h.tabIndex=-1;h.setAttribute('data-h1','');return h}
const monthsBetween=(a,b)=>{let m=(b.getFullYear()-a.getFullYear())*12+(b.getMonth()-a.getMonth());if(b.getDate()<a.getDate())m--;return m};
const spanText=m=>{if(m<1)return '1개월 미만';const y=Math.floor(m/12),r=m%12;return (y?y+'년':'')+(y&&r?' ':'')+(r?r+'개월':'')};
const dayAfter=d=>{const x=new Date(d.getFullYear(),d.getMonth(),d.getDate());x.setDate(x.getDate()+1);return x};
const todayDate=()=>{const t=new Date();return new Date(t.getFullYear(),t.getMonth(),t.getDate())};
function lifeSection(){const s=E('section',null,'dash-life');s.setAttribute('aria-live','polite');return s}

/* ---------- B 핵심 결론 ---------- */
function hero(vm){
  const s=E('section',null,'dash-conclusion');s.setAttribute('aria-labelledby','h-concl');
  const k=E('div',null,'hero-head');const h=E('h2','');h.id='h-concl';h.setAttribute('aria-level','1');   // 화면의 1수준 제목(숨은 입력 화면 제목 대신)
  k.append(h,E('span','','hero-tone'));s.append(k);
  s.append(E('p','','concl-text'),E('p','','hero-sub'),homeButtons(vm),E('dl',null,'hero-signals'));
  const act=E('div',null,'hero-actions');
  const ask=E('button','궁금한 점 물어보기','hero-ask');ask.type='button';ask.onclick=()=>{const q=document.getElementById('q2');if(!q)return;const red=window.matchMedia&&window.matchMedia('(prefers-reduced-motion: reduce)').matches;q.scrollIntoView({block:'center',behavior:red?'auto':'smooth'});q.focus({preventScroll:true})};
  act.append(ask);
  const row=E('div',null,'hero-row');row.append(act);s.append(row);
  return s}
/* 이 해의 종합 해석(연도 전체): 선택한 분야의 결론·연간 상세·월별 상세 뒤에 둔다. 해 전체의 핵심 결론·자세한 풀이·반대 근거와 한계 */
function yearAll(vm){
  const s=E('section',null,'dash-yearall');s.setAttribute('aria-labelledby','h-yall');
  const h=E('h2','이 해의 종합 해석');h.id='h-yall';s.append(h);
  const d=E('details',null,'hero-more');const hsm=E('summary');hsm.append(E('b','자세한 해석 보기'),E('span','  자세한 풀이 · 반대 근거와 한계','sum-hint'));
  const yp=E('div',null,'year-panel');yp.id='dash-year-panel';A(yp,{'aria-live':'polite'});d.append(hsm,yp);s.append(d);return s}
function fillHero(vm,S,root){
  const s=root.querySelector('.dash-conclusion');if(!s)return;const homeV=S.view==='home';
  const y=S.year,has=y!==null&&y!==undefined,ov=has?(vm.block(y,'overall')||vm.blocksOf(y)[0]):null;
  const dom=(!homeV&&has&&S.domain!=='overall')?vm.block(y,S.domain):null;   // 홈은 항상 종합운. 연도 풀이는 선택한 분야의 결론(종합운이 아닌 분야를 골랐는데 위에 종합운 결론이 나오지 않게)
  const ow=dom||ov,m=ow?tv(ow.tone):null;
  s.querySelector('#h-concl').textContent=has?y+'년'+(dom?' '+dom.name:'')+'의 흐름':'타고난 사주의 흐름';
  s.dataset.domain=dom?dom.domain:'overall';
  const tone=s.querySelector('.hero-tone');tone.textContent=m?m[0]+' '+m[1]:'';tone.className='hero-tone '+(m?m[2]:'');
  const text=ow&&ow.headline?ow.headline:(vm.profile?vm.profile.conclusion:'이 결과에는 종합 결론이 없습니다.');
  const lead=first(text),sub=rest(text),ct=s.querySelector('.concl-text');ct.textContent='';
  let hl=false;String(lead).split(/(‘[^’]+’)/).forEach(t=>{if(!t)return;if(t[0]==='‘'&&!hl){hl=true;ct.append(E('mark',t,'hl'))}else ct.append(document.createTextNode(t))});
  const sb=s.querySelector('.hero-sub');sb.textContent=sub;sb.hidden=!sub||homeV;   // 머리 문장의 나머지를 모두 보인다(주의사항이 잘리거나 접힘으로 밀려나지 않게)
  const sg=(ow&&ow.signals)||{},hs=s.querySelector('.hero-signals');hs.textContent='';
  const covered=x=>dice(lead,x)>=SAME_MEANING||(!homeV&&dice(sub,x)>=SAME_MEANING);   // 홈은 머리 문장만 보이므로 그 문장이 말한 항목만 뺀다   // 위 문장이 이미 말한 항목은 되풀이하지 않는다
  [['좋은 흐름',(sg.support||[]).filter(x=>!covered(x))],['조심할 점',(sg.tension||[]).filter(x=>!covered(x))]].forEach(([lab,arr])=>{if(!arr.length)return;const row=E('div');row.append(E('dt',lab),E('dd',arr.join(', ')));hs.append(row)});
  hs.hidden=!hs.childElementCount}

/* ---------- 2 올해의 주요 변화: 기존 데이터의 변화·기간·점검 문장과 기존 판정 요약만 보여 준다 ---------- */
function changes(vm){
  const s=E('section',null,'dash-changes');s.setAttribute('aria-labelledby','h-chg');
  const h=E('h2','');h.id='h-chg';s.append(h,E('div',null,'chg-list'),E('p',null,'chg-tones small'));return s}
function fillChanges(vm,S,root){
  const s=root.querySelector('.dash-changes');if(!s)return;const y=S.year,has=y!==null&&y!==undefined;
  s.querySelector('#h-chg').textContent=has?y+'년의 주요 변화':'주요 변화';
  const list=s.querySelector('.chg-list');list.textContent='';
  const r=has?vm.row(y):{},ow=(has&&vm.block(y,'overall'))||{},why=ow.why||{},th=has?vm.theme(y):null,sg=has?vm.seg(y):[];
  const refs=[];root.querySelectorAll('.dash-conclusion .concl-text,.dash-conclusion .hero-sub').forEach(e=>refs.push(e.textContent));
  const cands=[];   // [아이콘, 제목, 한 문장 요약, 접힌 상세]
  if(r.change)cands.push(['↗','이 해에 달라지는 점',first(r.change),rest(r.change)]);
  if(th&&th.theme)cands.push(['◎','이 해의 주제',first(th.theme),rest(th.theme)]);
  const md=iso=>{const m=/^\d{4}-(\d\d)-(\d\d)/.exec(iso||'');return m?(+m[1])+'월 '+(+m[2])+'일':''};
  const turns=sg.slice(1).filter(g=>g.note&&md(g.from)).map(g=>md(g.from)+'부터 '+g.note.replace(/^이 날부터\s*/,'').replace(/^입춘부터\s*/,'입춘 이후 ').replace(/^입춘 전:\s*/,''));   // 구간 경계는 엔진이 정한 날짜 그대로
  if(sg.length>1)cands.push(['◷','변화가 적용되는 기간',turns.length?turns.join(' · ')+'.':'이 해는 '+sg.length+'개 구간으로 나뉩니다.',()=>{const ul=E('ul');sg.forEach(g=>{const li=E('li');li.append(E('b',g.label),document.createTextNode(' ('+g.days+'일)'+(g.note?' · '+g.note:'')));ul.append(li)});return ul}]);
  const c3=r.caution||((why.against||[])[0]);if(c3)cands.push(['◇',r.caution?'점검할 점':'반대로 보는 근거',first(c3),rest(c3)]);
  const chosen=[],dropped=[];
  cands.forEach(c=>{const same=refs.concat(chosen.map(x=>x[2])).some(x=>key18(x)===key18(c[2])||dice(x,c[2])>=SAME_MEANING);if(same)dropped.push(c[2]);else if(chosen.length<3)chosen.push(c)});
  s.dataset.dropped=dropped.map(key18).join('|');
  chosen.forEach(([ic,t,one,more])=>{const d=E('div',null,'chg-item');const h3=E('h3');h3.append(E('span',ic,'chg-ic'),document.createTextNode(' '+t));h3.firstChild.setAttribute('aria-hidden','true');d.append(h3,E('p',one));
    if(more){const dt=E('details',null,'fold chg-more');dt.append(E('summary','자세히 보기'));dt.append(typeof more==='function'?more():E('p',more));d.append(dt)}list.append(d)});
  if(!list.childElementCount)list.append(E('p','이 해에는 따로 짚을 변화가 확인되지 않았습니다.','muted'));
  const groups={};vm.domains.forEach(d=>{const b=has?vm.block(y,d.domain):null;if(!b)return;const m=tv(b.tone);(groups[m[1]]=groups[m[1]]||{sym:m[0],names:[]}).names.push(d.name)});
  const tl=s.querySelector('.chg-tones');tl.textContent='';const keys=Object.keys(groups);
  if(keys.length){tl.append(E('b','분야별 판정 요약 '));keys.forEach((k,i)=>tl.append(document.createTextNode((i?'  ·  ':'')+groups[k].sym+' '+k+': '+groups[k].names.join('·'))))}}

/* ---------- 5 해석의 근거(기본 접힘): 사주 구조 요약 + 내 사주의 모습(오행·계절) + 해석의 한계 ---------- */
function natalBlock(vm){
  const p=vm.profile,d=E('div',null,'ev-natal');if(!p)return d;
  const nh=E('h3','이 사주의 가장 뚜렷한 특징');nh.setAttribute('aria-level','2');d.append(nh,E('p',p.conclusion,'ev-concl'));
  const re=p.reality||[];
  const timeLine=re.find(t=>t.indexOf('선택한 시기에 달라지는 조건')===0);
  const change=vm.multi&&vm.v.period&&vm.v.period.summary&&vm.v.period.summary.length>1?vm.v.period.summary[1]:(timeLine?timeLine.replace(/^선택한 시기에 달라지는 조건\s*[—-]\s*/,''):(vm.multi&&vm.v.period&&vm.v.period.summary?vm.v.period.summary[0]:null));
  const viewRaw=re.find(t=>/방향이 읽힙니다|판단을 유보|함께 있어 하나로|맞서/.test(t))||re.find(t=>t!==timeLine)||null;const view=viewRaw?first(viewRaw):null;
  const tend=vm.ss&&vm.ss.sections&&vm.ss.sections[0]?first(vm.ss.sections[0].text):null;const feat=tend||(vm.ss&&vm.ss.summary?vm.ss.summary.replace(/^한 줄로 말하면,\s*/,''):null);
  const trio=E('div',null,'concl-trio');
  [['이 사주의 특징',feat],['선택한 시기의 변화',change],['참고할 관점',view]].forEach(([lab,txt])=>{const x=E('div',null,'trio-item');const th4=E('h4',lab);th4.setAttribute('aria-level','3');x.append(th4);x.append(E('p',txt||'이 항목은 근거가 부족해 말하지 않습니다.',txt?'':'muted'));trio.append(x)});
  d.append(trio);
  const d1=E('details',null,'fold');d1.append(E('summary','왜 그렇게 읽나요?'));const u1=E('ul');(p.why||[]).forEach(t=>u1.append(E('li',t)));d1.append(u1);
  const d2=E('details',null,'fold');d2.append(E('summary','판단이 달라질 수 있는 조건'));const u2=E('ul');(p.conditions||[]).forEach(t=>u2.append(E('li',t)));d2.append(u2);
  const folds=E('div',null,'folds');folds.append(d1,d2);d.append(folds);return d}
function evidence(vm){
  const d=E('details',null,'dash-evidence');d.id='dash-evidence';
  const sm=E('summary');sm.append(E('b','해석의 근거 보기'),E('span','  사주 구조 · 오행 · 계절 · 큰 흐름 · 해석의 한계','small muted'));d.append(sm);
  const body=E('div',null,'ev-body');body.append(natalBlock(vm),me(vm),E('div',null,'ev-extra'));d.append(body);return d}

/* 다섯 기운의 상생 순환도(장식·보조): 나무→불→흙→쇠→물→나무. 원 크기는 글자 수. 값은 아래 막대·aria-label 이 그대로 전한다 */
function wheel(shape,cl){
  const NS='http://www.w3.org/2000/svg',mk=(t,a)=>{const e=document.createElementNS(NS,t);Object.entries(a||{}).forEach(([k,v])=>e.setAttribute(k,v));return e};
  const names=['나무','불','흙','쇠','물'],C=130,R=82,svg=mk('svg',{viewBox:'-12 -12 284 284',class:'wheel','aria-hidden':'true',focusable:'false'});
  const pos=names.map((n,i)=>{const a=(-90+72*i)*Math.PI/180;return {n,x:C+R*Math.cos(a),y:C+R*Math.sin(a),r:19,c:shape[n]||0}});
  const defs=mk('defs'),mkr=mk('marker',{id:'wa',viewBox:'0 0 8 8',refX:'6',refY:'4',markerWidth:'6',markerHeight:'6',orient:'auto'});mkr.append(mk('path',{d:'M0 0L8 4L0 8z',fill:'#a89a8a'}));defs.append(mkr);svg.append(defs);
  pos.forEach((p,i)=>{const q=pos[(i+1)%5],dx=q.x-p.x,dy=q.y-p.y,d=Math.hypot(dx,dy),ux=dx/d,uy=dy/d;
    svg.append(mk('line',{class:'wline',x1:p.x+ux*(p.r+3),y1:p.y+uy*(p.r+3),x2:q.x-ux*(q.r+6),y2:q.y-uy*(q.r+6),pathLength:'1','marker-end':'url(#wa)'}))});
  pos.forEach(p=>{const g=mk('g',{class:'wnode'}),ci=mk('circle',{cx:p.x,cy:p.y,r:p.r,class:cl[p.n]+' wc'+(p.c?'':' zero')});
    const t1=mk('text',{x:p.x,y:p.y+1,class:'wnum wn-'+cl[p.n].slice(2)+(p.c?'':' z'),'text-anchor':'middle','dominant-baseline':'middle'});t1.textContent=String(p.c);
    const k=(R+p.r+26)/R,lx=C+(p.x-C)*k,ly=C+(p.y-C)*k;
    const t2=mk('text',{x:lx,y:ly,class:'wname','text-anchor':'middle','dominant-baseline':'middle'});t2.textContent=p.n;g.append(ci,t1,t2);svg.append(g)});
  const w=E('div',null,'wheel-wrap');w.append(svg,E('p','원 크기는 모두 같습니다. 숫자는 글자 수이며, 화살표는 기운이 이어지는 순서입니다.','small muted wheel-note'));return w}

/* ---------- C-좌 내 사주의 모습 ---------- */
function me(vm){
  const aside=E('aside',null,'dash-me');aside.setAttribute('aria-labelledby','h-me');
  const h=E('h3','내 사주의 모습(오행·계절)');h.id='h-me';aside.append(h);
  const body=E('div',null,'me-body'),cA=E('div',null,'me-col'),cB=E('div',null,'me-col');
  const st=vm.profile&&vm.profile.story;
  if(st){
    const im=E('div',null,'me-image');im.append(E('p','자연에 빗대면','kicker'),E('h3',st.image,'storytitle'),E('p','전통에서 쓰는 설명용 비유입니다. 결론이나 운의 좋고 나쁨을 정하는 근거가 아닙니다.','small muted'));cA.append(im);
    const el=E('div',null,'me-elements');el.append(E('h4','타고난 기운의 구성'),E('p','네 기둥 여덟 글자를 나무·불·흙·쇠·물 다섯 기운으로 나누어 센 개수입니다. 숫자는 글자 수일 뿐 기운의 강약이나 운세 점수가 아니며, 많고 적음이 곧 좋고 나쁨도 아닙니다.','small muted'));
    const cl={나무:'e-wood',불:'e-fire',흙:'e-earth',쇠:'e-metal',물:'e-water'},mx=Math.max(...Object.values(st.shape),1);
    const bars=E('div',null,'ebars');A(bars,{role:'group','aria-label':'다섯 가지 기운의 글자 수'});
    Object.entries(st.shape).forEach(([nm,c])=>{const col=E('div',null,'ecol');A(col,{role:'img','aria-label':nm+' 기운 '+c+'개'});col.append(E('span',String(c),'enum'));const bar=E('span',null,'ebar');const f=E('span',null,'efill '+cl[nm]);f.style.height=Math.max(c?12:0,c/mx*100)+'%';bar.append(f);col.append(bar,E('span',nm,'ename'));bars.append(col)});
    el.append(bars);
    const wd=E('details',null,'fold wheel-fold');wd.append(E('summary','오행이 서로 돕는 관계 알아보기'),wheel(st.shape,cl));el.append(wd);cA.append(el);
    const seasonBeat=(st.beats||[]).find(t=>/필요하다고 보는데/.test(t));
    if(seasonBeat){const sb=E('div',null,'me-season');sb.append(E('h4','계절 균형'),E('p',seasonBeat));cB.append(sb)}
  }
  const ss=vm.ss;
  if(ss){const tr=E('div',null,'me-traits');
    ss.sections.filter(x=>x.key!=='tendency').forEach(x=>{const row=E('div',null,'trait');row.append(E('h4',x.title));const p=E('p',first(x.text));row.append(p);
      const r=rest(x.text);if(r){const more=E('span',' '+r,'more');more.hidden=true;p.append(more);const b=E('button','더 보기','morebtn');b.type='button';A(b,{'aria-expanded':'false'});b.onclick=()=>{more.hidden=!more.hidden;b.textContent=more.hidden?'더 보기':'접기';b.setAttribute('aria-expanded',String(!more.hidden))};row.append(b)}
      tr.append(row)});cB.append(tr)}
  body.append(cA,cB);aside.append(body);
  const dt=E('details',null,'fold');dt.append(E('summary','큰 흐름 표와 근거 자리 보기'));
  if(st&&st.timeline&&st.timeline.length){const w=E('div',null,'needline');w.append(E('p','필요한 ‘'+st.need.join('·')+'’의 기운이 들어오는 때(좋은 운이라는 뜻이 아니라 계절 균형의 참고 표시)','small b'));
    const row=E('div',null,'needrow');st.timeline.forEach(r=>{const c=E('div',null,'needcell'+((r.luck_hit||r.year_hit)?' on':''));c.append(E('b',String(r.year)),E('span',(r.luck_hit?'●':'○')+' 큰 흐름','nl'),E('span',(r.year_hit?'●':'○')+' 그해','nl'));
      A(c,{'aria-label':r.year+'년: 10년 큰 흐름 '+(r.luck_hit?'들어옴':'없음')+', 그해의 기운 '+(r.year_hit?'들어옴':'없음')});row.append(c)});w.append(row);dt.append(w)}
  if(ss){const ul=E('ul');ss.palaces.forEach(p=>ul.append(E('li',p.text)));dt.append(E('h4','어느 자리의 어떤 기운인가'),ul,E('p',ss.label,'small muted'))}
  if(st)dt.append(E('p',st.note,'small muted'));
  if(dt.childElementCount>1)aside.append(dt);
  return aside}

/* ---------- C-우 시기별 흐름 ---------- */
function flow(vm,S,sel){
  const sec=E('section',null,'dash-flow'+(vm.years.length===1?' one-year':''));sec.setAttribute('aria-labelledby','h-flow');
  const n=vm.years.length,span=n?(n>1?vm.years[0]+'–'+vm.years[n-1]+'년':vm.years[0]+'년'):'타고난 사주';
  const single=n===1;
  const h=E('h2',span+' 시기별 흐름');h.id='h-flow';sec.append(h);
  if(vm.multi&&vm.v.period&&vm.v.period.summary&&vm.v.period.summary[0])sec.append(E('p',vm.v.period.summary[0],'flow-lead'));
  if(!single){const rows=vm.years.map(y=>vm.row(y)),ky=(rows.some(r=>r.standout)?rows.filter(r=>r.standout):rows.filter(r=>r.change)).map(r=>r.year).slice(0,3);
    if(ky.length){const kp=E('p',null,'key-years');kp.append(E('b','먼저 볼 시기 '));ky.forEach(y=>{const bt=E('button',y+'년','keyyear');bt.type='button';bt.onclick=()=>sel({year:y,open:true});kp.append(bt)});sec.append(kp)}}
  // 타임라인
  const tl=E('div',null,'timeline'+(n>6?' compact':''));if(!single)sec.append(E('p','옆으로 밀어서 다른 해를 볼 수 있습니다.','small muted swipe-hint'));A(tl,{role:'group','aria-label':'연도별 흐름(연도를 눌러 선택)'});
  let lastLine=null;
  vm.years.forEach(y=>{const r=vm.row(y),m=tv(r.tone);const b=E('button',null,'tl-node '+m[2]);b.type='button';b.dataset.year=y;A(b,{'aria-pressed':String(y===S.year),'aria-label':y+'년 '+m[1]+(r.standout?', 가장 달라지는 해':'')});
    const hd=E('span',null,'tl-head');hd.append(E('b',String(y),'tl-year'),E('span',r.standout?'★':'','tl-star'));b.append(hd);
    const sy=E('span',null,'tl-sym');sy.append(E('span',m[0],'sym'),E('span',m[1],'lab'));b.append(sy);
    const ln=r.change||r.line,cur=ln?first(ln):'';if(cur&&cur!==(m[1]||'')){if(cur===lastLine)b.append(E('span','앞 해와 같은 흐름','tl-line same'));else{const sp=E('span',cur,'tl-line');sp.title=ln;b.append(sp)}lastLine=cur}
    const sg=vm.seg(y);if(sg.length){const bar=E('span',null,'tl-seg');A(bar,{'aria-hidden':'true'});sg.forEach((s,i)=>{const p=E('span',null,'segpart '+(i%2?'sb':'sa'));p.style.flexGrow=String(Math.max(s.share,0.04));p.title=s.label+(s.note?' · '+s.note:'');bar.append(p)});b.append(bar);
      if(sg.length>1)b.append(E('span',sg.length+'개 구간','tl-segn'))}
    b.onclick=()=>sel({year:y,open:true});tl.append(b)});
  if(!single)sec.append(tl);
  // 분야 × 연도 표
  const gw=E('div',null,'dgrid-wrap');if(!single)gw.append(E('h3','분야 × 연도 한눈에 보기'));
  const sc=E('div',null,'dgrid-scroll');const t=E('table',null,'dgrid');A(t,{'aria-label':'분야별·연도별 흐름 표(칸을 눌러 선택)'});
  const hr=E('tr');const th0=E('th','분야');th0.scope='col';hr.append(th0);vm.years.forEach(y=>{const th=E('th',String(y));th.scope='col';th.dataset.year=y;hr.append(th)});const thead=E('thead');thead.append(hr);t.append(thead);
  const tb=E('tbody');vm.domains.forEach(d=>{const r=E('tr');const nm=E('th',d.name);nm.scope='row';r.append(nm);
    vm.years.forEach(y=>{const b=vm.block(y,d.domain),td=E('td');td.dataset.year=y;td.dataset.domain=d.domain;if(b){const m=tv(b.tone);td.className=m[2];const bt=E('button',null,'cell');bt.type='button';A(bt,{'aria-label':y+'년 '+d.name+' '+m[1],'data-year':y,'data-domain':d.domain});bt.append(E('span',m[0],'sym'),E('span',m[1],'lab'));bt.onclick=()=>sel({year:y,domain:d.domain,scroll:true,open:true});td.append(bt)}r.append(td)});tb.append(r)});
  t.append(tb);sc.append(t);if(!single)gw.append(sc);
  if(!single)gw.append(E('p','표는 옆으로 밀어서 볼 수 있습니다.','small muted swipe-hint'));
  const lg=E('p',null,'dlegend');['opportunity','cautious','mixed','thin','quiet','steady'].forEach(k=>{const m=TV[k];const sp=E('span',null,m[2]);sp.textContent=m[0]+' '+m[1]+(k==='mixed'?'(기회와 점검할 점이 함께)':'');lg.append(sp)});const lf=E('details',null,'fold legend-fold');lf.append(E('summary','기호 설명 보기'),lg);
  lf.append(E('p','기회·주의는 그해의 구조 변화가 한쪽으로 뚜렷할 때만 표시합니다. 좋은 일·나쁜 일이 일어난다는 뜻이 아니며 확률이나 점수도 아닙니다. 근거가 부족하면 ‘근거 부족’으로 두고 억지로 방향을 정하지 않습니다.','small muted'));gw.append(lf);
  sec.append(gw);
  return sec}

/* 비슷한 문장 겹침 제거(앞 16자 기준) */
function uniq(list){const seen=[];const out=[];(list||[]).filter(Boolean).forEach(t=>{const k=String(t).replace(/\s+/g,'').slice(0,16);if(seen.indexOf(k)<0){seen.push(k);out.push(t)}});return out}

function fillYearPanel(vm,S,root,sel){
  const yp=root.querySelector('#dash-year-panel');if(!yp)return;yp.textContent='';
  const y=S.year;if(y===null||y===undefined){return}
  const r=vm.row(y),m=tv(r.tone),ow=vm.block(y,'overall')||{},why=ow.why||{},th=vm.theme(y);
  const hd=E('div',null,'yp-head');const yh3=E('h3',y+'년');yh3.setAttribute('aria-level','2');hd.append(yh3,E('span',m[0]+' '+m[1],'chip '+m[2]));if(r.standout)hd.append(E('span','★ 가장 달라지는 해','chip star'));  yp.append(hd);
  const L=E('div',null,'yp-left'),R=E('div',null,'yp-right'),ycols=E('div',null,'yp-cols');
  /* 1 핵심 결론 */
  const core=E('div',null,'yp-core');const ch4=E('h4','핵심 결론');ch4.setAttribute('aria-level','3');core.append(ch4);
  const heroKeys=new Set();root.querySelectorAll('.dash-conclusion .concl-text,.dash-conclusion .hero-sub').forEach(e=>heroKeys.add(key18(e.textContent)));
  const heroDom=(root.querySelector('.dash-conclusion')||{dataset:{}}).dataset.domain||'overall';   // 위 큰 결론이 종합운이 아니면 종합운의 머리 문장은 여기(이 해의 종합 해석)에서 읽는다
  const leads=[];if(heroDom!=='overall'&&ow.headline)leads.push(ow.headline);const lead0=r.change||ow.headline;if(lead0&&leads.every(x=>key18(x)!==key18(lead0)))leads.push(lead0);
  const shownLeads=leads.filter(x=>!heroKeys.has(key18(x)));shownLeads.forEach(x=>core.append(E('p',x,'yp-change')));const lead=shownLeads.length?shownLeads[0]:null;
  if(r.caution)core.append(E('p','주의: '+r.caution,'yp-caution'));
  if(lead||r.caution)L.append(core);
  /* 2 자세한 풀이 */
  const det=E('div',null,'yp-detail');const dh4=E('h4','자세한 풀이');dh4.setAttribute('aria-level','3');det.append(dh4);let n=0;
  const para=(label,texts,max)=>{const t=uniq(texts).slice(0,max||2);if(!t.length)return;n++;const d=E('div',null,'yp-para');d.append(E('b',label,'ypl'),E('span',t.join(' ')));det.append(d)};
  para('타고난 사주에서는',why.natal,1);
  if(S.domain!=='overall')para('이 해에 달라지는 조건은',[r.why].concat(why.period||[]),2);
  else{n++;const d=E('div',null,'yp-para');d.append(E('b','이 해에 달라지는 조건은','ypl'),E('span','아래 ‘분야별 연간 상세 해설’에 자세히 풀어 두었습니다. 다른 분야의 조건을 보려면 위의 분야 선택 상자를 바꿔 보세요.'));det.append(d)}
  if(th)para('이 해의 주제는',[th.theme+' '+th.link]);
  const sg=vm.seg(y);
  if(sg.length>1){n++;const w=E('div',null,'yp-seg');const sh5=E('h5','이 해의 구간(입춘·큰 흐름 교체 기준)');sh5.setAttribute('aria-level','4');w.append(sh5);const ul=E('ul');sg.forEach(s=>{const li=E('li');li.append(E('b',s.label),document.createTextNode(' ('+s.days+'일)'+(s.note?' · '+s.note:'')));ul.append(li)});w.append(ul);
    w.append(E('p','구간이 나뉘면 짧은 구간의 변화를 한 해 전체의 특징으로 읽지 않습니다.','small muted'));det.append(w)}
  const lim=uniq([].concat(why.against||[]).concat(ow.counter||[])).slice(0,2);
  {n++;const d=E('div',null,'yp-para yp-limit');d.append(E('b','반대로 보는 근거와 한계','ypl'),E('span',(lim.length?lim.join(' ')+' ':'')+'이 풀이는 전통 명리학의 해석이며, 일어날 일을 알려 주거나 보장하지 않습니다.'));det.append(d)}
  if(n)L.append(det);
  /* 3 현실에서 생각해 볼 점 */
  const domThink=S.domain!=='overall'?((vm.block(y,S.domain)||{}).think||[]):[];   // 아래 분야 패널에 이미 있는 조언은 해 패널에서 빼 같은 문장이 한 화면에 두 번 나오지 않게 한다
  const think=uniq((ow.think||[]).filter(x=>domThink.indexOf(x)<0)).slice(0,2);
  if(think.length||th){const w=E('div',null,'yp-think');const th4b=E('h4','현실에서 생각해 볼 점');th4b.setAttribute('aria-level','3');w.append(th4b);if(think.length){const ul=E('ul');think.forEach(t=>ul.append(E('li',t)));w.append(ul)}
    if(th&&th.prep)w.append(E('p','준비해 볼 일: '+th.prep,'yprep'));R.append(w)}
  ycols.append(L,R);yp.append(ycols);
}

/* ---------- C 시기별 상세 해설(v12): 양력 1~12월을 절기 구간까지 모두 펼쳐 한 페이지에서 읽는다 ----------
   월별 데이터(v10.3 months)는 실제 절입 구간(날짜 단위)이다. 양력 한 달과 구간은 다르므로 구간을 달 경계에서 잘라 그 달에 실제 적용되는 날짜를 적고,
   원래 구간(전체 날짜)을 함께 적어 혼동하지 않게 한다. 구간마다 다른 값을 한 달의 같은 판정으로 합치지 않는다. 월별 좋고 나쁨 판정은 하지 않는다. */
const MS={open:false,year:null,idx:0,keepMonth:null};   // open/idx: 상담 질문을 걸 구간 하나(없으면 연도·분야 기준)
const lastDay=(y,m)=>new Date(y,m,0).getDate();
const iso2=(y,m,d)=>y+'-'+String(m).padStart(2,'0')+'-'+String(d).padStart(2,'0');
/* items(절기 구간) → 1~12월. 한 달에 겹치는 구간을 모두 담고, 그 달 안의 실제 적용 날짜(from~to)를 계산한다 */
function sheetMonths(items,year){
  const out=[];
  for(let m=1;m<=12;m++){const a=iso2(year,m,1),b=iso2(year,m,lastDay(year,m)),parts=[];
    items.forEach((it,i)=>{if(it.to<a||it.from>b)return;const f=it.from>a?it.from:a,t=it.to<b?it.to:b;parts.push({item:it,idx:i,from:f,to:t,cut:f!==it.from||t!==it.to})});
    out.push({month:m,parts})}
  return out}
function sheetSection(){
  const sec=E('section',null,'dash-sheet');sec.setAttribute('aria-labelledby','h-sheet');
  const h=E('h2','','sheet-h');h.id='h-sheet';
  sec.append(h,E('p',null,'sheet-explain'),E('div',null,'sheet-body'));return sec}
function fillSheet(vm,S,root,sync){
  const sec=root.querySelector('.dash-sheet');if(!sec)return;
  const h=sec.querySelector('.sheet-h'),ex=sec.querySelector('.sheet-explain'),body=sec.querySelector('.sheet-body');body.textContent='';
  const dn=(vm.domains.find(d=>d.domain===S.domain)||{}).name||'종합운';
  h.textContent=(S.year!==null&&S.year!==undefined?S.year+'년 ':'')+'시기별 상세 해설';
  const mo=vm.months(S.year);
  if(!mo){ex.textContent='';sec.dataset.state='none';
    body.append(E('p','이 상담에는 월별 흐름이 들어 있지 않습니다. 월별 흐름이 생기기 전에 저장한 상담이거나, 1901~2049년 범위 밖의 해입니다. 다시 분석하면 월별 흐름을 볼 수 있습니다.','sheet-none small'));return}
  sec.dataset.state='ok';
  const items=mo.items;
  if(MS.year!==S.year){const keep=MS.keepMonth;MS.keepMonth=null;MS.year=S.year;MS.open=false;MS.idx=0;
    if(keep){const k=items.findIndex(x=>x.from<=keep&&keep<=x.to);if(k>=0){MS.idx=k;MS.open=true}}}
  if(MS.idx>=items.length)MS.idx=0;
  ex.textContent='양력 1월부터 12월까지를 절기(절입) 기준 구간으로 나누어 모두 펼쳤습니다. 한 달 안에 구간이 둘 이상이면 날짜별로 따로 적었고, 날짜는 그 달 안에서 실제로 적용되는 기간입니다. 선택한 분야('+dn+')의 변화와, 분야와 상관없이 함께 읽을 사주 관계를 나란히 두었습니다.';
  const guide=E('div',null,'ps-guide');   // 모든 행에 되풀이되는 용어 설명(접지 않고 항상 보인다)
  guide.append(E('b','읽는 방법'),E('p','‘함께 읽을 사주 관계’는 분야와 상관없이 그 구간의 월 기운과 타고난 사주의 관계를 적은 공통 사실입니다. 위 글자는 하늘 기운, 아래 글자는 땅 기운이고, ‘나에게 ‘…’’은 위 글자가 나에게 어떤 성격으로 작용하는지를 쉬운 말로 옮긴 것입니다. 좋은 달·나쁜 달을 뜻하지 않습니다.'));
  body.append(guide);
  const head=E('div',null,'ps-grid-head');head.setAttribute('aria-hidden','true');   // 눈으로 보는 열 이름(각 칸에는 읽어 주는 이름이 따로 있다)
  ['월','적용 날짜','선택 분야('+dn+')의 상세 변화','함께 읽을 사주 관계'].forEach(t=>head.append(E('span',t)));
  const wr=E('div',null,'ps-sheet');wr.append(head);
  const lab=t=>E('span',t,'ps-lab');
  sheetMonths(items,S.year).forEach(M=>{
    const mt=E('article',null,'ps-month');mt.dataset.month=String(M.month);mt.setAttribute('aria-labelledby','ps-m'+M.month);
    const t=E('h3',null,'ps-month-title');t.id='ps-m'+M.month;t.append(E('strong',M.month+'월'));mt.append(t);
    const ps=E('div',null,'ps-periods');
    M.parts.forEach(p=>{const it=p.item,row=E('div',null,'ps-period'+(MS.open&&MS.idx===p.idx?' sel':''));row.dataset.from=p.from;row.dataset.to=p.to;row.dataset.item=String(p.idx);
      /* 적용 날짜 */
      const dt=E('div',null,'ps-date');dt.append(lab('적용 날짜'),E('strong',p.from===p.to?mdText(p.from):mdText(p.from)+' ~ '+mdText(p.to)));
      const carry=p.from===it.from&&!it.term_at&&it.carry_in;   // 전해에서 이어져 이 해의 1월 1일에 시작하는 구간
      dt.append(E('span',carry?it.term+' 구간 중 이 해에 속하는 부분(앞선 절입에서 이어짐)':(p.cut?it.term+' 구간 중 '+M.month+'월에 적용되는 부분(원래 구간 '+it.span+')':it.term+' 구간 전체'),'ps-sub'));
      if(p.from===it.from){
        if(it.term_at)dt.append(E('span',it.term+' 절입: '+Number(it.term_at.slice(0,2))+'월 '+Number(it.term_at.slice(3,5))+'일 '+it.term_at.slice(6),'ps-sub'));
        (it.notes||[]).forEach(n=>dt.append(E('span',n,'ps-sub ps-note')))}
      else dt.append(E('span','앞 달에서 이어지는 같은 구간입니다.','ps-sub'));
      /* 선택 분야의 상세 변화 */
      const ch=E('div',null,'ps-prose');ch.append(lab(dn+'의 상세 변화'));
      const c=it.changes||{},names=Object.keys(c).filter(k=>S.domain==='overall'||k===S.domain);
      if(names.length){const by={};names.forEach(k=>{const nm=(vm.domains.find(z=>z.domain===k)||{}).name||k;c[k].forEach(x=>{(by[x.text]=by[x.text]||[]).push(nm)})});
        const ul=E('ul',null,'ps-list');Object.keys(by).forEach(tx=>ul.append(E('li',tx+(S.domain==='overall'?' — '+by[tx].join('·')+' 관련':''))));ch.append(ul)}
      else ch.append(E('p',S.domain==='overall'?'이 구간의 기운을 더해도 달라지는 구조가 확인되지 않았습니다.':dn+' 관련해서 달라지는 구조가 확인되지 않았습니다.','ps-empty'));
      /* 함께 읽을 사주 관계(분야와 무관한 공통 사실 — 월별 길흉 판정이 아니다) */
      const rl=E('div',null,'ps-rel');rl.append(lab('함께 읽을 사주 관계'));
      rl.append(E('p',it.pillar_ko+'월 · 위 글자 '+it.stem_el+' · 아래 글자 '+it.branch_el+' 기운 · 나에게 ‘'+it.god+'’','ps-gi'));
      const rels=it.relations||[];
      if(rels.length){const ul=E('ul',null,'ps-list');rels.forEach(x=>ul.append(E('li',(x.where?x.where+': ':'')+x.kind+' 관계'+(x.reference?' (참고용)':''))));rl.append(E('p','타고난 사주와의 관계','ps-mini'),ul)}
      else rl.append(E('p','타고난 사주와 새로 생기는 부딪힘·합이 확인되지 않았습니다.','ps-empty'));
      const on=MS.open&&MS.idx===p.idx;
      const ask=E('button',on?'이 구간 질문 선택됨(누르면 해제)':'이 구간으로 질문하기','ps-ask');ask.type='button';A(ask,{'aria-pressed':String(on)});
      ask.onclick=()=>{if(MS.open&&MS.idx===p.idx)MS.open=false;else{MS.open=true;MS.idx=p.idx}fillSheet(vm,S,root,sync);if(sync)sync();const nb=root.querySelector('.ps-period[data-item="'+p.idx+'"][data-from="'+p.from+'"] .ps-ask');if(nb)nb.focus()};
      rl.append(ask);
      row.append(dt,ch,rl);ps.append(row)});
    mt.append(ps);wr.append(mt)});
  body.append(wr);
  body.append(E('p',mo.withheld+' 월별 행동 해설도 제공하지 않습니다. 월운 해석은 고전과 대조하지 않은 구현 규약이며, 달라지는 점은 그 구간의 기운이 더해질 때 구조가 더해지거나 커지는지만 보여 줍니다(점수·순위가 아닙니다).','small muted mwith'))}

/* ---------- D 분야별 해석 ---------- */
/* 분야·연도 선택(연도 풀이 맨 위): 선택 상자 둘. 바꾸면 아래 모든 내용이 같은 해·분야로 갱신된다 */
function sheetControls(vm,S,sel){
  const w=E('section',null,'ps-controls');w.setAttribute('aria-label','분야와 연도 선택');
  const mk=(txt,id,opts,on)=>{const l=E('label');l.append(E('span',txt));const s0=E('select');s0.id=id;opts.forEach(([v,t])=>{const o=E('option',t);o.value=String(v);s0.append(o)});s0.onchange=()=>on(s0.value);l.append(s0);return l};
  w.append(mk('분야','dash-dom-select',vm.domains.map(d=>[d.domain,d.name]),v=>sel({domain:v})),mk('연도','dash-year-select',vm.years.map(y=>[y,y+'년']),v=>sel({year:Number(v)})));
  return w}
/* 연간 상세 해설(본문·생각해 볼 점·반대 근거·판단 근거를 접지 않고 그대로 보인다) */
function domains(vm,S,sel){
  const sec=E('section',null,'dash-domains');sec.setAttribute('aria-labelledby','h-dom');
  const h=E('h2','분야별 연간 상세 해설');h.id='h-dom';sec.append(h);
  const sub=E('p',null,'dom-sub');sub.id='dash-dom-sub';sec.append(sub);
  const pn=E('div',null,'dpanel');pn.id='dash-dom-panel';A(pn,{'aria-live':'polite'});sec.append(pn);return sec}

function fillDomain(vm,S,root){
  const pn=root.querySelector('#dash-dom-panel');if(!pn)return;pn.textContent='';
  const sub=root.querySelector('#dash-dom-sub');if(sub)sub.textContent=(S.year!==null&&S.year!==undefined?S.year+'년 · ':'')+((vm.domains.find(d=>d.domain===S.domain)||{}).name||'')+' — 위 선택 상자에서 분야와 연도를 바꾸면 이 내용이 함께 바뀝니다.';
  const ds=root.querySelector('#dash-dom-select'),ys=root.querySelector('#dash-year-select');   // 선택 상자를 지금 선택과 맞추고, 분야마다 그 해의 판정을 글자로 덧붙인다
  if(ds){ds.value=S.domain;[...ds.options].forEach(o=>{const blk=vm.block(S.year,o.value),m=blk?tv(blk.tone):null,nm=(vm.domains.find(d=>d.domain===o.value)||{}).name||o.value;o.textContent=nm})}
  if(ys&&S.year!==null&&S.year!==undefined)ys.value=String(S.year);
  const b=vm.block(S.year,S.domain);if(!b){pn.append(E('p','이 분야·연도의 해석이 없습니다.','muted'));return}
  const m=tv(b.tone);
  const hd=E('div',null,'dp-head'),h3=E('h3',b.name);h3.id='dom-h-'+S.domain;pn.setAttribute('aria-labelledby',h3.id);hd.append(h3);pn.append(hd);   // 판정(기호+글자)은 위 선택 분야 결론에 있다
  const kk=t=>String(t).replace(/\s+/g,'').slice(0,18);
  pn.dataset.deduped='0';pn.dataset.dropkeys='';   // 요약·주제별 해석·원문을 함께 두므로 화면에서 지우는 문장이 없다
  /* A 핵심 요약: 머리 문장 최대 2문장(원문 그대로, 굵지 않게). 남는 문장은 ‘전체 해석’에 있다 */
  const f1=first(b.headline),r1=rest(b.headline),f2=first(r1),sumText=(f1+(f2?' '+f2:'')).trim(),f2rest=f2?r1.slice(f2.length).trim():'';
  const heroTxt=[...root.querySelectorAll('.dash-conclusion .concl-text,.dash-conclusion .hero-sub')].map(e=>e.textContent).join(' ');
  const sameAsHero=heroTxt&&dice(sumText||b.headline,heroTxt)>=0.6;   // 위 선택 분야 결론이 같은 문장을 이미 보이므로 되풀이하지 않는다
  if(!sameAsHero)pn.append(E('p',sumText||b.headline,'dp-headline'));
  else pn.dataset.headlineInHero='1';
  /* B 주제별 해석: 엔진이 문장을 만든 칸(kind)별. 중요한 주제(함께 고려할 점·시기 참고)와 현실 관점은 기본으로 보이고, 나머지 주제는 접힘. A 와 같은 의미의 문장은 접힘으로 보낸다(지우지 않는다) */
  const TITLES={natal:'타고난 모습',period:'이 해에 달라지는 조건',relation:'관계와 변화',relation2:'관계와 변화',contrast:'함께 고려할 점',timing:'시기 참고',cross:'다른 분야와의 연결',emphasis:'무게가 실린 쪽',where:'나타나는 영역',where2:'나타나는 영역'};
  const CAUTION={relation:1,relation2:1,contrast:1},SHOW={contrast:1,timing:1};
  const sp=(b.story_parts&&b.story_parts.length)?b.story_parts:null;
  const groups=arr=>{const order=[],by={};arr.forEach(pt=>{const t=TITLES[pt.kind]||'해석';if(!by[t]){by[t]={title:t,caution:!!CAUTION[pt.kind],texts:[]};order.push(by[t])}by[t].texts.push(pt.text)});return order};
  const secEl=g=>{const sc=E('section',null,'dp-topic'+(g.caution?' caution':''));sc.append(E('h4',g.title));g.texts.forEach(x=>sc.append(E('p',x,'dp-story')));return sc};
  const visP=[];
  if(sp)sp.forEach(pt=>{if(pt.kind==='counter')return;visP.push(pt)});   // 주제별 해석은 접지 않고 모두 보인다. 다른 견해(counter)는 아래 ‘상반되는 근거와 한계’에 있다
  const leftover=sp?(b.story||[]).filter(t=>!sp.some(pt=>pt.text===t)):(b.story||[]);
  pn.dataset.deduped='0';pn.dataset.dropkeys='';
  const topics=E('div',null,'dp-topics');
  groups(visP).forEach(g=>topics.append(secEl(g)));
  if((b.think||[]).length&&!(S.domain==='overall'&&root.querySelector('#dash-year-panel .yp-think'))){const sc=E('section',null,'dp-topic dp-think');sc.append(E('h4','현실에서 생각해 볼 점'));const ul=E('ul');b.think.forEach(t=>ul.append(E('li',t)));sc.append(ul);topics.append(sc)}
  if(topics.childElementCount)pn.append(topics);
  /* C 전체 해석과 근거(접힘): 위에서 다시 쓰지 않은 전체 해석 · 용어 설명 · 해석 근거 · 상반되는 근거와 한계 */
  const w=b.why||{},cnt=[].concat(b.counter||[]).filter(Boolean);
  const c=E('section',null,'dp-more');c.append(E('h3','전체 해석과 근거'));   // 남은 해석 · 해석 근거 · 상반되는 근거와 한계(접지 않는다)
  const sect=(title,items,cls)=>{const arr=items.filter(Boolean);if(!arr.length)return;const d=E('div',null,'dp-src '+(cls||''));d.append(E('h4',title));arr.forEach(t=>d.append(E('p',t,'dp-story')));c.append(d)};
  sect('전체 해석',[f2rest].concat(leftover));
  if(sp)c.append(E('p','주제별 해석에 나온 문장은 여기서 다시 쓰지 않았습니다.','small muted'));
  const gl=(vm.a&&vm.a.glossary)||null;
  if(gl&&typeof gl==='object'){const all=[b.headline].concat(b.story||[],w.natal||[],w.period||[],w.against||[]).join(' ');const terms=Object.keys(gl).filter(k=>all.indexOf(k)>=0);
    if(terms.length){const d=E('div',null,'dp-src');d.append(E('h4','명리 용어 설명'));terms.forEach(k=>d.append(E('p',k+': '+gl[k],'dp-story')));c.append(d)}}
  const nz=t=>String(t).replace(/\s+/g,''),sn=(b.story||[]).map(nz);   // 주제별 해석·전체 해석에 이미 있는 문장(또는 그 문장을 품은 합친 문장)은 근거 목록에서 다시 쓰지 않는다(같은 화면 안에 그대로 있다)
  const shown=t=>{const n=nz(t);return sn.some(x=>n.indexOf(x)>=0||x.indexOf(n)>=0)};
  sect('해석 근거',[].concat((w.natal||[]).filter(t=>!shown(t)),(w.period||[]).filter(t=>!shown(t))));
  if(w.nature)c.append(E('p',w.nature,'small muted'));
  sect('상반되는 근거와 한계',cnt.map(t=>'다만 '+String(t).replace(/^다만\s*/,'')).concat(w.against||[]),'caution');
  if(c.childElementCount>1)pn.append(c)}

/* ---------- 조립 ---------- */
function build(a){
  const K=window.MingliKeep;window.MingliKeep=null;
  const note=window.MingliNote||'';window.MingliNote=null;const vm=buildVM(a),S=makeState(vm,K),root=E('div',null,'dash');root.id='dash';MS.open=!!(K&&K.monthOpen);MS.year=null;MS.idx=0;MS.pending=null;MS.keepMonth=(K&&K.month)||null;
  let started=false,prevYear=null,prevDomain=null;
  function sel(p){
    const prevView=S.view,pyear=S.year;
    if(p.year!==undefined&&p.year!==null){if(p.year!==S.year&&p.order===undefined)S.order=null;S.year=p.year}if(p.order!==undefined)S.order=p.order;if(p.domain)S.domain=p.domain;if(p.open&&S.view==='home')S.view='year';   // 홈에서 연도·칸을 고르면 연도 풀이로 간다
    const prevNode=root.querySelector('.tl-node[aria-pressed="true"]');
    root.querySelectorAll('.tl-node').forEach(b=>b.setAttribute('aria-pressed',String(Number(b.dataset.year)===S.year)));
    const nextNode=root.querySelector('.tl-node[aria-pressed="true"]');
    if(started&&window.MingliMotion&&prevNode&&nextNode&&prevNode!==nextNode)window.MingliMotion.slide(root.querySelector('.timeline'),prevNode,nextNode);
    root.querySelectorAll('.dgrid th[data-year]').forEach(th=>th.classList.toggle('selcol',Number(th.dataset.year)===S.year));
    root.querySelectorAll('.dgrid td').forEach(td=>{const on=Number(td.dataset.year)===S.year;td.classList.toggle('selcol',on);td.classList.toggle('selcell',on&&td.dataset.domain===S.domain)});
    root.querySelectorAll('.dgrid .cell').forEach(c=>c.setAttribute('aria-pressed',String(Number(c.dataset.year)===S.year&&c.dataset.domain===S.domain)));
    fillHero(vm,S,root);fillChanges(vm,S,root);fillYearPanel(vm,S,root,sel);fillSheet(vm,S,root,syncCtx);fillDomain(vm,S,root);
    if(p.scroll)scrollToDomains(root);
    if(started&&window.MingliMotion){if(S.year!==prevYear){window.MingliMotion.panel(root.querySelector('.hero-head'));window.MingliMotion.panel(root.querySelector('.concl-text'));window.MingliMotion.panel(root.querySelector('.chg-list'))}if(S.year!==prevYear||S.domain!==prevDomain)window.MingliMotion.panel(root.querySelector('#dash-dom-panel'))}
    const viewChanged=started&&prevView!==S.view,yearChanged=started&&pyear!==S.year;
    prevYear=S.year;prevDomain=S.domain;
    applyView({fromRoute:!!p.fromRoute,push:started?(viewChanged||yearChanged):!!K,focus:started&&(viewChanged||p.focus)});
    started=true;
    syncCtx();
  }
  /* ---- 시기(대운): 같은 출처의 공개 API(analysis/periods)로 대운 구간을 받아 그린다. 실패해도 나머지 화면은 그대로다 ---- */
  const life={st:'idle',data:null,msg:''};
  function ensureLife(){
    if(life.st!=='idle')return;   // 실패 뒤 자동으로 다시 요청하지 않는다(다시 불러오기 버튼으로만)
    life.st='loading';life.msg='';const L=window.MingliLife;
    if(!L){life.st='error';life.msg='시기 화면을 쓸 수 없습니다.';return}
    L.load(window.MingliLastBody&&window.MingliLastBody(),window.MingliCall).then(r=>{life.st=r.status;life.data=r.data||null;life.msg=r.message||'';if(root.isConnected)applyView({fromRoute:true})})}
  const todayISO=()=>{const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')};
  const inPeriod=(d,iso)=>iso>=d.start&&iso<=d.end;
  function periodAges(d){const b=birthDate();if(!b)return '';const a=ageAt(b,d.startDate);if(a<0)return '';if(d.clipped)return a+'~'+ageAt(b,d.limitDate)+'세';return a+'~'+(a+9)+'세'}
  /* ---- PC 비례 대운 띠(시각 보조). 폭은 실제 시작·끝 날짜의 일수에 비례한다(최소 폭 보정 없음). 마우스 전용이며 키보드·보조기술은 같은 선택지를 가진 아래 연표 목록을 쓴다.
     길흉·점수 그래프가 아니다: 모든 구간의 높이가 같고, 구간의 길이·현재 위치·선택·조회 끝만 보인다 ---- */
  function bandEl(m,selOrder,today,solar){
    const day=864e5,d0=toD(m.pre?m.pre.from:m.list[0].start),d1=new Date(toD(m.limitDate).getTime()+day),total=d1-d0;
    const wrap=E('div',null,'life-bandwrap');wrap.setAttribute('aria-hidden','true');   // 시각 보조: 같은 내용은 아래 연표 목록에 있다(중복 탐색 방지)
    const fig=E('div',null,'life-band');
    const seg=(cls,name,sub,flags,a,b,order)=>{const w=Math.max(0,(b-a))/total;const e=E('div',null,'band-seg '+cls);e.style.flex=(w*1000).toFixed(3)+' 1 0';e.dataset.order=String(order);
      const bi=E('div',null,'bi');bi.append(E('span',name,'bn'));if(sub)bi.append(E('span',sub,'bs'));const f=E('span',null,'bf');flags.forEach(t=>f.append(E('em',t)));bi.append(f);e.append(bi);   // 여백은 안쪽 요소에: 구간 폭 계산에 섞이지 않게
      e.onclick=()=>{location.hash='#/daeun/'+order};return e};
    const todayD=toD(today),inPeriodNow=(a,b)=>todayD>=a&&todayD<b;
    if(m.pre){const a=d0,b=new Date(toD(m.pre.to).getTime()+day);fig.append(seg('pre'+(selOrder===0?' sel':''),'소운 전',solar?'출생~':'',[...(selOrder===0?['선택']:[]),'계산 안 함'],a,b,0))}
    m.list.forEach(d=>{const a=d.startDate,b=d.clipped?d1:new Date(d.endDate.getTime()+day);
      const ag=periodAges(d);const flags=[];if(inPeriodNow(a,b))flags.push('지금');if(selOrder===d.order)flags.push('선택');if(d.clipped)flags.push('조회 끝에서 잘림');
      fig.append(seg((todayD>=b?'past':'')+(inPeriodNow(a,b)?' cur':'')+(selOrder===d.order?' sel':'')+(d.clipped?' clip':''),d.name,ag||fmtDate(a).slice(0,7)+'~',flags,a,b,d.order))});
    wrap.append(fig);
    if(todayD>=d0&&todayD<d1){const mk=E('div',null,'band-now');mk.style.left=((todayD-d0)/total*100).toFixed(3)+'%';mk.append(E('span','지금 '+fmtDate(todayD)));fig.append(mk)}   // 오늘 위치(이 기기의 날짜)
    const ax=E('div',null,'band-axis');ax.append(E('span',fmtD(m.pre?m.pre.from:m.list[0].start).slice(0,4)+'년(출생 해 1월 1일)'),E('span','조회 끝 '+fmtD(m.limitDate)));wrap.append(ax);
    wrap.append(E('p','폭은 실제 기간의 길이에 비례합니다. 좋고 나쁨이나 운의 높낮이를 나타내지 않습니다.'+(m.list.some(d=>d.clipped)?' 마지막 구간은 조회 가능 범위에서 잘려 있습니다.':''),'band-note small muted'));
    return wrap}
  const toD=iso=>{const m=/^(\d{4})-(\d\d)-(\d\d)/.exec(iso);return new Date(+m[1],+m[2]-1,+m[3])};
  /* 시기 데이터가 늦게 도착해 화면을 다시 그릴 때: 포커스가 (로딩) 제목에 있었다면 새 제목으로 이어 준다. 그 사이 사용자가 다른 곳으로 옮겼다면 빼앗지 않는다 */
  function fillLife(){
    const sec=root.querySelector('.dash-life');if(!sec)return;
    const ae=document.activeElement,keep=!!(ae&&sec.contains(ae)&&ae.hasAttribute('data-h1')&&(S.view==='life'||S.view==='daeun'));
    fillLifeInner();
    if(keep){const nh=sec.querySelector('[data-h1]');if(nh){if(nh.tabIndex<0)nh.tabIndex=-1;nh.focus({preventScroll:true})}}}
  function fillLifeInner(){
    const sec=root.querySelector('.dash-life');if(!sec)return;
    if(S.view!=='life'&&S.view!=='daeun'){sec.textContent='';return}
    sec.textContent='';
    const h1=(t)=>{const e=E('h1',t,'life-h1');e.tabIndex=-1;e.setAttribute('data-h1','');return e};
    if(life.st==='loading'||life.st==='idle'){sec.append(h1('시기(대운)'),E('p','인생 전체 시기를 계산하는 중입니다…','muted'));return}
    if(life.st==='error'){const d=E('div',null,'v12-note');d.append(E('p',life.msg||'시기 정보를 불러오지 못했습니다.'));const b=E('button','다시 불러오기','dbtn alt');b.type='button';b.id='dash-life-retry';b.onclick=()=>{life.st='idle';ensureLife();fillLife()};sec.append(h1('시기(대운)'),d,b);return}
    const m=life.data,today=todayISO(),L=window.MingliLife,solar=!!birthDate();
    const cur=m.list.find(d=>inPeriod(d,today));
    const selOrder=S.view==='daeun'?S.order:(cur?cur.order:(S.year!==null&&S.year!==undefined?((L.periodsOfYear(m,S.year).slice(-1)[0])||m.list[0].order):m.list[0].order));
    /* 연표(목록) */
    const aside=E('aside',null,'v12-aside life-aside');aside.setAttribute('aria-label','인생 전체 연표');
    const ul=E('ul',null,'v12-list');
    const row=(href,cls,aTxt,title,sub,right,label,cur2)=>{const li=E('li');const a=E('a',null,'v12-row '+cls);a.href=href;if(cur2)a.setAttribute('aria-current','true');a.setAttribute('aria-label',label);
      a.append(E('span',aTxt,'a'));const t=E('span',title,'t');if(sub)t.append(E('small',sub));a.append(t);a.append(E('span',right||'','gjk'));li.append(a);return li};
    if(m.pre)ul.append(row('#/daeun/0','off',solar?'출생~':fmtD(m.pre.from).slice(0,7),'소운 전','첫 대운 시작 전 · 아직 계산하지 않음','','소운 전, 첫 대운 시작 전, 아직 계산하지 않음',S.view==='daeun'&&S.order===0));
    m.list.forEach(d=>{const ag=periodAges(d),isNow=inPeriod(d,today);
      const range=fmtDate(d.startDate)+' ~ '+(d.clipped?'조회 가능 '+fmtD(m.limitDate):fmtDate(d.endDate));
      ul.append(row('#/daeun/'+d.order,isNow?'now':'',ag||fmtDate(d.startDate).slice(0,7),d.name,range,'',d.name+', '+(ag?ag+', ':'')+range+(isNow?', 현재 시기':''),selOrder===d.order&&(S.view==='daeun'||S.view==='life')))});
    const edge=E('li',null,'v12-edge');edge.textContent='조회 가능 범위는 '+m.limitYear+'년('+fmtD(m.limitDate)+')까지입니다. 그 이후는 계산하지 않습니다.';ul.append(edge);
    aside.append(E('div','인생 전체','life-aside-h'),ul);if(S.view==='life'){aside.append(askLink(),basisLink())}   // 모바일 시기 화면은 연표만 보이므로 근거 링크도 연표 쪽에
    const wrap=E('div',null,'v12-two life-two');wrap.append(aside);
    /* 상세 */
    const det=E('div',null,'life-detail v12-read');
    if(S.view==='life'){const hd=h1('시기 탐색');sec.append(hd);det.append(E('p','대운은 10년 단위로 바뀌는 큰 흐름을 가리키는 전통 용어입니다. 날짜는 계산한 구간을 그대로 쓰며, 서비스마다 며칠 다를 수 있습니다.','small muted'));
      const note=E('div',null,'v12-note');note.append(E('p',(m.levels&&m.levels.DAEUN_VERIFIED===false)?'대운 계산은 아직 독립 검증을 마치지 않았습니다. 참고용으로 보세요.':'대운 계산 상태는 근거와 한계 화면에서 확인할 수 있습니다.'));det.append(note);
      if(!solar)det.append(E('p','음력으로 입력해 나이는 표시하지 않고 날짜만 보입니다.','small muted'));
      const sel2=m.list.find(d=>d.order===selOrder);if(sel2){const go=E('a',(sel2===cur?'지금 시기(':'선택한 시기(')+sel2.name+') 자세히','dbtn');go.href='#/daeun/'+sel2.order;go.id='dash-life-open';det.append(go)}
      wrap.append(det);sec.append(bandEl(m,selOrder,todayISO(),solar),wrap);return}
    det.append(daeunDetail(m,S.order,cur,today,solar));wrap.append(det);sec.append(bandEl(m,selOrder,today,solar),wrap)}
  function daeunDetail(m,o,cur,today,solar){
    const L=window.MingliLife,box=E('div');
    const miss=()=>{const h=E('h1','없는 시기입니다');h.setAttribute('data-h1','');h.tabIndex=-1;box.append(h,E('p','이 입력에는 그 순번의 대운이 없습니다.'));const b=E('a','인생 전체로','dbtn');b.href='#/life';box.append(b);return box};
    const yearRows=(ys,ctxOrder)=>{const u=E('ul',null,'v12-list');
      ys.forEach(y=>{const li=E('li'),no=m.preYears.indexOf(y)>=0,ps=L.periodsOfYear(m,y),turn=ps.length>1?L.turnDate(m,y):null,at=ageText(y);
        const analyzed=vm.years.indexOf(y)>=0&&!no;   // 이미 분석한 해(이 결과에 들어 있음)
        const segs=m.years[y]||[],sw=L.hangul((segs[segs.length-1]||{}).sewun);
        const tone=analyzed?tv((vm.block(y,'overall')||{}).tone||(vm.row(y)||{}).tone):null;
        let sub='';if(turn){const names=ps.map(x=>x===0?'소운 전':((m.list.find(d=>d.order===x)||{}).name||x+'번째 대운'));sub='이 해 '+mdText(turn)+' 무렵 '+names[0]+'에서 '+names[names.length-1]+'으로 바뀝니다.'}
        if(no)sub=(sub?sub+' ':'')+'첫 대운 시작 전 구간이 있어 이 해의 해석은 제공하지 않습니다.';
        const cls='v12-row'+(no?' off':'')+(y===thisYear()?' now':'');
        // 표시는 서로 다른 두 사실을 따로 보인다: ① 대운 교체 해인가(날짜 사실) ② 해석이 있는가(분석 여부)
        const tags=E('span',null,'life-tags');
        if(turn)tags.append(E('span','대운 교체 해','life-tag turn'));
        if(no)tags.append(E('span','해석 없음','life-tag none'));
        else if(analyzed)tags.append(E('span','분석됨'+(tone&&tone[1]?' · '+tone[0]+' '+tone[1]:''),'life-tag done'));
        else tags.append(E('span','눌러서 분석','life-tag go'));
        const inner=(a)=>{a.append(E('span',String(y)+(at?'\n'+at.replace('만 ',''):''),'a'));const t=E('span',sw?sw+'년':'','t');if(sub)t.append(E('small',sub));t.append(tags);a.append(t);a.append(E('span',''))};
        const lab=y+'년'+(sw?', '+sw+'년':'')+(at?', '+at:'')+(turn?', 대운 교체 해':'')+(no?', 해석 없음':(analyzed?', 분석됨'+(tone&&tone[1]?' '+tone[1]:''):', 눌러서 분석'));
        if(no){const d=E('div',null,cls);d.setAttribute('aria-label',lab);inner(d);li.append(d)}
        else{const a=E('a',null,cls);a.href=hashOf('year',y,'overall',ctxOrder);a.setAttribute('aria-label',lab);inner(a);li.append(a)}
        u.append(li)});return u};
    if(o===0){
      const pre=m.pre;if(!pre)return miss();
      const h=E('h1','첫 대운 시작 전',null);h.setAttribute('data-h1','');h.tabIndex=-1;box.append(h);
      box.append(E('p','첫 대운은 '+fmtD(pre.firstDaeun)+'에 시작합니다. 이 앞(출생~'+fmtD(pre.to)+')은 소운 구간으로, 아직 계산하지 않습니다.'));
      const n=E('div',null,'v12-note');n.append(E('p','이 구간은 계산·해석을 제공하지 않습니다. 소운은 전통에 있으나 이 서비스는 검증 없이 풀이를 만들지 않아 비워 둡니다.'));box.append(n);
      box.append(E('h2','이 구간에 걸치는 해'));box.append(yearRows(L.yearsOfPeriod(m,0),0));
      const g=E('a','첫 대운 보기','dbtn');g.href='#/daeun/'+m.list[0].order;box.append(E('p',null),g);return box}
    const d=m.list.find(x=>x.order===o);if(!d)return miss();
    const ag=periodAges(d),isNow=inPeriod(d,today);
    const h=E('h1',(ag?ag+' · ':'')+d.name+' ',null);h.setAttribute('data-h1','');h.tabIndex=-1;if(isNow)h.append(E('span','지금','chip t-mix'));box.append(h);
    const dl=E('dl',null,'life-facts');const kv=(k,v)=>{dl.append(E('dt',k),E('dd',v))};
    kv('기간',fmtDate(d.startDate)+' ~ '+(d.clipped?fmtD(m.limitDate)+'(조회 가능 끝)':fmtDate(d.endDate)));
    {const t0=todayDate(),endEx=dayAfter(d.endDate),base='(이 기기의 오늘 '+fmtDate(t0)+' 기준)';   // 실제 시작·끝 날짜와 오늘로 계산
      if(t0<d.startDate)kv('시작까지',spanText(monthsBetween(t0,d.startDate))+' 남음 '+base);
      else if(t0>=endEx)kv('끝난 지',spanText(monthsBetween(endEx,t0))+' 지남 '+base);
      else kv('지금 위치','시작 후 '+spanText(monthsBetween(d.startDate,t0))+' 경과 · '+(d.clipped?'조회 가능 끝(':'끝(')+fmtDate(d.endDate)+')까지 '+spanText(monthsBetween(t0,endEx))+' 남음 '+base)}
    if(d.clipped)kv('원래 기간','시작 후 10년('+fmtDate(d.theoEndDate)+'까지)이지만 조회는 '+m.limitYear+'년까지입니다.');
    if(d.group)kv('천간의 역할',GROUP_PLAIN[d.group]||d.group);
    const nx=m.list.find(x=>x.order===d.order+1);if(nx)kv('다음 교체',fmtD(nx.start)+' → '+nx.name);else kv('다음 교체',d.clipped?'조회 범위 밖입니다.':'이후는 계산하지 않습니다.');
    const pv=m.list.find(x=>x.order===d.order-1);if(pv)kv('이전 시기',pv.name+'('+fmtD(pv.start)+' ~ '+fmtD(pv.end)+')');else if(m.pre)kv('이전 시기','소운 전(아직 계산하지 않음)');
    box.append(dl);
    const nt=E('div',null,'v12-note');
    nt.append(E('p',(m.levels&&m.levels.DAEUN_VERIFIED===false)?'대운 계산은 독립 검증 전입니다. 시작일이 다른 서비스와 며칠 다를 수 있습니다.':'대운 계산 상태는 근거와 한계에서 확인할 수 있습니다.'));
    const wh=E('details',null,'v12-why');wh.append(E('summary','이 시기 전체의 해설은 왜 없나요?'),E('p','10년 전체를 하나로 풀이하는 규칙은 아직 고전 대조를 마치지 않았고, 해마다의 결과를 합쳐 만들면 근거 없는 문장이 되기 때문입니다. 아래 해별 풀이를 이어서 읽어 주세요.'));nt.append(wh);box.append(nt);
    box.append(E('h2','이 시기의 연도별 풀이'));box.append(yearRows(L.yearsOfPeriod(m,d.order),d.order));
    box.append(E('p','한 해는 양력 1~12월이고 대운은 시작일에 바뀌므로, 같은 해가 두 대운에 걸칠 수 있습니다. 해의 간지 구간은 입춘(2월 4일 무렵)에 바뀝니다.','small muted'));
    const nav=E('div',null,'dash-home-actions life-pn');
    if(pv){const a=E('a','‹ '+pv.name,'dbtn alt');a.href='#/daeun/'+pv.order;nav.append(a)}else if(m.pre){const a=E('a','‹ 소운 전','dbtn alt');a.href='#/daeun/0';nav.append(a)}
    if(cur&&cur.order!==d.order){const a=E('a','현재 시기로','dbtn alt');a.href='#/daeun/'+cur.order;nav.append(a)}
    if(nx){const a=E('a',nx.name+' ›','dbtn alt');a.href='#/daeun/'+nx.order;nav.append(a)}
    box.append(nav);box.append(askLink(),basisLink());return box}
  function askLink(){const a=E('a',null,'life-link');a.href=hashOf('year',S.year,S.domain,null);a.append(E('span','질문은 연도를 골라 연도 풀이에서 할 수 있습니다'),E('span','›'));A(a.lastChild,{'aria-hidden':'true'});return a}
  function basisLink(){const a=E('a',null,'life-link');a.href=hashOf('basis',S.year);a.append(E('span','계산 상태와 해석의 한계 보기'),E('span','›'));A(a.lastChild,{'aria-hidden':'true'});return a}

  /* 화면 상태를 DOM·URL 에 반영: 화면 이동 링크, 맥락 줄, 올해로 버튼, 근거 열림. 사용자가 화면·연도를 바꾸면 기록을 남기고(뒤로 가기), 분야만 바꾸면 기록을 덮어쓴다 */
  function applyView(o){
    root.dataset.view=S.view;document.body.dataset.dashView=S.view;const y=S.year,ty=thisYear();
    root.querySelectorAll('.dash-views a').forEach(a=>{const v=a.dataset.view;a.href=hashOf(v,y,S.domain,null);const on=v===S.view||(v==='life'&&S.view==='daeun');if(on)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});
    const oy=root.querySelector('#dash-open-year');if(oy)oy.href=hashOf('year',y,S.domain,null);
    const ob=root.querySelector('#dash-open-basis');if(ob)ob.href=hashOf('basis',y);
    const at=ageText(y),ln=root.querySelector('.ctx-line');ln.textContent='';
    const crumb=(href,txt)=>{const a=E('a',txt);a.href=href;return a},sep=()=>document.createTextNode(' › ');
    const pname=o=>{const m=life.data;const d=m&&m.list.find(x=>x.order===o);return d?d.name:(o===0?'소운 전':o+'번째 대운')};
    if(S.view==='life'||S.view==='daeun'){ln.append(crumb(hashOf('home',y),'홈'),sep());if(S.view==='life')ln.append(document.createTextNode('시기'));else{ln.append(crumb('#/life','시기'),sep(),document.createTextNode(S.order===0?'소운 전':(S.order===null?'대운':pname(S.order))))}}
    else if(S.view==='year'||S.view==='basis'){ln.append(crumb(hashOf('home',y),'홈'),sep());
      if(S.view==='year'&&S.order!==null&&S.order!==undefined)ln.append(crumb('#/life','시기'),sep(),crumb(hashOf('daeun',null,null,S.order),pname(S.order)),sep());
      ln.append(document.createTextNode(S.view==='basis'?'내 사주·근거':(y!==null&&y!==undefined?y+'년':'타고난 사주')))}
    const L0=window.MingliLife,m0=L0&&L0.peek?L0.peek(window.MingliLastBody&&window.MingliLastBody()):null;   // 이미 받아 둔 시기 데이터가 있을 때만(홈을 위해 새로 요청하지 않는다)
    let inP='';if(m0&&y!==null&&y!==undefined){const os=L0.periodsOfYear(m0,y).filter(o=>o>0),ds=os.map(o=>m0.list.find(d=>d.order===o)).filter(Boolean);
      if(ds.length===1)inP='이 해는 '+ds[0].name+' 안에 있습니다('+fmtDate(ds[0].startDate)+' ~ '+(ds[0].clipped?fmtD(m0.limitDate)+' 조회 끝':fmtDate(ds[0].endDate))+')';
      else if(ds.length>1)inP='이 해에 '+ds[0].name+'에서 '+ds[ds.length-1].name+'으로 바뀝니다'}
    if(S.view==='home'){const bits=[];if(at)bits.push(at+'(양력 1~12월 기준)');if(inP)bits.push(inP);if(bits.length)ln.append(document.createTextNode(bits.join(' · ')))}
    const bn=root.querySelector('.ctx-banner');bn.textContent='';bn.hidden=!(y!==null&&y!==undefined&&y!==ty&&ty>=1901&&ty<=2049&&(S.view==='home'||S.view==='year'));
    if(!bn.hidden){const a2=E('a','올해('+ty+'년)로 돌아가기');a2.href=hashOf(S.view==='home'?'home':'year',ty);bn.append(E('span','지금('+ty+'년)이 아닌 해를 보고 있습니다. '),a2)}
    const td=root.querySelector('#dash-today');if(td){const inR=ty>=1901&&ty<=2049;td.hidden=!inR;const same=y===ty;td.disabled=same;td.textContent=same?'올해':'올해로';if(same)td.setAttribute('aria-current','true');else td.removeAttribute('aria-current');td.onclick=()=>goTo({view:S.view==='basis'?'year':S.view,year:ty,domain:null})}
    const nt=root.querySelector('.ctx-note');nt.textContent=note;nt.hidden=!note;   // 분석 기간을 조정했으면 알린다
    const hm=root.querySelector('.hero-more');if(hm&&S.view==='year')hm.open=true;
    const ff=root.querySelector('.dash-flowfold');if(ff&&ff.dataset.v!==S.view){ff.dataset.v=S.view;ff.open=S.view!=='home'}
    const bs=root.querySelector('.basis-saju');if(bs){if(S.view==='basis'){if(!bs.childElementCount)fillSaju(bs)}else bs.textContent=''}
    const ev=root.querySelector('#dash-evidence');if(ev&&S.view==='basis')ev.open=true;
    if(S.view==='life'||S.view==='daeun'||(S.view==='year'&&S.order!==null&&S.order!==undefined))ensureLife();
    fillLife();
    if(!o.fromRoute){const h=hashOf(S.view,y,S.domain,S.order);if(location.hash!==h){try{(o.push?history.pushState:history.replaceState).call(history,null,'',h)}catch(e){}}}
    if(o.focus){const t=S.view==='basis'?root.querySelector('.basis-h1'):((S.view==='life'||S.view==='daeun')?root.querySelector('.dash-life [data-h1]'):root.querySelector('#h-concl'));if(t){if(t.tabIndex<0)t.tabIndex=-1;t.focus({preventScroll:false})}}   // 홈·연도 풀이: 화면의 1수준 제목으로
  }
  /* 다른 해로: 지금 분석 범위 안이면 바로, 범위 밖이면 그 해를 다시 분석한다 */
  function goTo(r){
    if(r.year!==null&&r.year!==undefined&&vm.years.indexOf(r.year)<0){reanalyze(r);return}
    location.hash=hashOf(r.view,r.year,r.domain,r.order)}
  function reanalyze(r){
    const y1=document.getElementById('y1'),f=document.getElementById('f'),pk=document.getElementById('pk');if(!y1||!f)return;
    let k=pk?pk.value:'year';const note=[];
    if(k==='cmp'&&pk){pk.value='year';k='year';note.push('두 연도 비교를 선택한 해 하나의 분석으로 바꿨습니다.')}
    const len=k==='r5'?5:k==='r10'?10:1;let start=r.year;
    if(start+len-1>2049){start=2049-len+1;note.push(len+'년 범위가 2049년을 넘지 않도록 '+start+'~2049년으로 맞췄습니다.')}   // 선택한 해를 포함하면서 지원 범위 안에 있는 기간
    window.MingliKeep={view:r.view,order:r.order,year:r.year,domain:r.domain,monthOpen:false};window.MingliNote=note.length?note.join(' '):null;
    y1.value=String(start);if(typeof pdesc==='function')pdesc();if(f.requestSubmit)f.requestSubmit()}
  function applyRoute(){
    const r=parseHash();if(!r)return;
    if(r.year!==null&&vm.years.indexOf(r.year)<0){reanalyze(r);return}
    S.view=r.view;if(r.year!==null)S.year=r.year;S.order=r.order;
    if(r.view==='year'){const ov=(vm.domains.find(d=>d.domain==='overall')||vm.domains[0]||{}).domain;S.domain=r.domain&&vm.domains.some(d=>d.domain===r.domain)?r.domain:(ov||S.domain)}
    sel({fromRoute:true,focus:true})}
  window.MingliRoute={apply:applyRoute};
  function syncCtx(){
    const nm=(vm.domains.find(d=>d.domain===S.domain)||{}).name||'';
    const mo=MS.open?vm.months(S.year):null,it=mo&&mo.items[MS.idx]?mo.items[MS.idx]:null;
    window.MingliSel={view:S.view,order:S.order,year:S.year,domain:S.domain,domainName:nm,month:it?it.from:null,monthLabel:it?it.span+' '+it.term+' 구간':null};
    const cx=document.getElementById('ctxline');if(cx)cx.textContent='지금 보고 있는 것: '+(S.year?S.year+'년 · ':'')+(it?it.span+' ('+it.term+' 구간) · ':'')+nm;
    if(typeof window.MingliChips==='function')window.MingliChips(a,window.MingliSel);
  }
  root.append(controlBar(vm),viewNav(),ctxBar(),sheetControls(vm,S,sel),hero(vm),homeLinks(),domains(vm,S,sel),sheetSection(),yearAll(vm),changes(vm),flowFold(vm,S,sel),basisHead(),basisSaju(),evidence(vm),lifeSection());
  sel({});
  return root}

window.MingliDash={build,buildVM,tv:tv,ageText,sheetMonths};   // ageText: 점검용
/* 뒤로 가기·앞으로 가기·주소 직접 변경: 현재 결과 화면이 경로를 적용한다(범위 밖 연도는 다시 분석) */
window.addEventListener('hashchange',()=>{if(window.MingliRoute&&document.getElementById('dash'))window.MingliRoute.apply()});
/* 새로고침 뒤: 결과는 저장하지 않으므로 입력 화면이 나온다. 주소의 연도를 입력란에 미리 채워, 다시 분석하면 같은 해로 돌아오게 한다(출생 정보는 주소에 없다) */
(function(){const H=parseHash(),y1=document.getElementById('y1');if(H&&H.year&&y1&&!y1.disabled)y1.value=String(H.year);
  if(H&&H.domain&&y1&&!y1.disabled){const cb=document.querySelector('#doms input[value="'+H.domain+'"]');if(cb)cb.checked=true}})();   // 주소의 분야도 미리 체크해 같은 탭이 다시 열리게 한다
})();
