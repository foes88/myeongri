/* v12 3단계: 인생 전체 시기(대운) 데이터. 기존 공개 API `POST /api/v1/analysis/periods` 응답만 사용한다(새 계산·새 판정 없음).
   - 구간·날짜·교체 경계는 응답의 segments(from/to/luck/starts_at_boundary)를 그대로 읽는다. 대운 기간의 '끝'은 다음 대운 시작 전날이다.
   - 마지막 대운은 조회 범위(2049년)에서 잘리므로 '원래 기간(시작+10년)'과 '조회 가능 끝'을 따로 둔다. 이 10년은 응답에서 확인되는 대운 간격이다.
   - 출생~첫 대운 시작 전(소운 전)은 엔진이 계산하지 않는다(luck.pillar 없음). 이 해들은 해설(oneshot 분석)도 만들 수 없으므로 '해설 없음'으로 표시한다.
   - 결과는 메모리에만 둔다(저장·전송 없음). 같은 입력이면 다시 받지 않는다. */
(function(){
'use strict';
const STEM={甲:'갑',乙:'을',丙:'병',丁:'정',戊:'무',己:'기',庚:'경',辛:'신',壬:'임',癸:'계'};
const BRANCH={子:'자',丑:'축',寅:'인',卯:'묘',辰:'진',巳:'사',午:'오',未:'미',申:'신',酉:'유',戌:'술',亥:'해'};
const hangul=p=>p?(STEM[p[0]]||'')+(BRANCH[p[1]]||''):'';
const FIELDS=['calendar','birth_date','birth_time','birth_place','gender','is_leap_month','calculation_profile','longitude','latitude','variant_id'];
const MAX_YEAR=2049,MIN_YEAR=1901;
const iso=d=>d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0');
const toDate=s=>{const m=/^(\d{4})-(\d\d)-(\d\d)$/.exec(s||'');return m?new Date(+m[1],+m[2]-1,+m[3]):null};
const addDays=(d,n)=>{const x=new Date(d.getFullYear(),d.getMonth(),d.getDate());x.setDate(x.getDate()+n);return x};
const addYears=(d,n)=>new Date(d.getFullYear()+n,d.getMonth(),d.getDate());
const cache=new Map();   // 키: 출생 입력(메모리에만)

function requestBody(last,years){const b={};FIELDS.forEach(k=>{if(last&&last[k]!==undefined&&last[k]!==null&&last[k]!=='')b[k]=last[k]});b.years=years;return b}
/* 출생 연도(음력이면 같은 해 이상)부터 2049년까지 10개 연도씩 요청 */
function chunks(last){const by=parseInt(String(last.birth_date).slice(0,4),10);const out=[];let y=Math.max(MIN_YEAR,by);while(y<=MAX_YEAR){const ys=[];for(let k=0;k<10&&y<=MAX_YEAR;k++,y++)ys.push(y);out.push(ys)}return out}

/* periods 응답들 → 화면용 모델 */
function model(responses){
  const years={};let levels=null,profile=null,disclaimer=null;
  responses.forEach(j=>{if(!j||!j.periods)return;levels=levels||(j.verification&&j.verification.levels)||null;profile=profile||j.calculation_profile_id||null;disclaimer=disclaimer||j.disclaimer||null;
    Object.keys(j.periods.per_year||{}).forEach(k=>{const y=+k;years[y]=(j.periods.per_year[k].segments||[]).map(g=>{const st=((g.analysis||{}).stems||{}).luck||{};return {from:g.from,to:g.to,order:g.luck&&g.luck.order!==undefined?g.luck.order:null,pillar:(g.luck&&g.luck.pillar)||null,label:(g.luck&&g.luck.label)||'',sewun:g.sewun_pillar||null,boundary:g.starts_at_boundary||[],group:st.stem_group||null}})})});
  const ys=Object.keys(years).map(Number).sort((a,b)=>a-b);
  if(!ys.length)return null;
  const firstSeg=years[ys[0]][0],lastYear=ys[ys.length-1],lastSeg=years[lastYear][years[lastYear].length-1];
  const by={};   // 대운 순번별: 시작 = 그 순번이 처음 나온 구간의 from
  ys.forEach(y=>years[y].forEach(s=>{if(s.order!==null&&s.order!==undefined){const d=by[s.order]||(by[s.order]={order:s.order,pillar:s.pillar,start:s.from,group:s.group,firstYear:y});if(!d.group&&s.group)d.group=s.group}}));
  const list=Object.keys(by).map(Number).sort((a,b)=>a-b).map(k=>by[k]);
  list.forEach((d,i)=>{const nx=list[i+1];d.startDate=toDate(d.start);
    if(nx){d.endDate=addDays(toDate(nx.start),-1);d.endKnown=true;d.clipped=false}
    else{const theo=addDays(addYears(d.startDate,10),-1),lim=toDate(lastSeg.to);d.theoEndDate=theo;d.limitDate=lim;d.clipped=lim<theo;d.endDate=d.clipped?lim:theo;d.endKnown=!d.clipped}
    d.end=iso(d.endDate);d.name=hangul(d.pillar)+' 대운'});
  const pre=list.length?{from:firstSeg.from,to:iso(addDays(toDate(list[0].start),-1)),firstDaeun:list[0].start}:null;
  const preYears=ys.filter(y=>years[y].some(s=>s.order===null||s.order===undefined));   // 소운 전 구간을 하루라도 포함하는 해 → 해설(oneshot)을 만들 수 없다
  return {years,ys,list,pre,preYears,levels,profile,disclaimer,limitYear:lastYear,limitDate:lastSeg.to}
}

/* 한 해가 걸치는 대운들(양력 해 기준, 시기 순서). 소운 전 구간은 order 0 */
function periodsOfYear(m,y){const segs=m.years[y]||[];const out=[];segs.forEach(s=>{const o=s.order===null||s.order===undefined?0:s.order;if(out.indexOf(o)<0)out.push(o)});return out}
/* 대운 순번 o 에 속하는 해들(그 해에 하루라도 걸치면 포함) */
function yearsOfPeriod(m,o){return m.ys.filter(y=>periodsOfYear(m,y).indexOf(o)>=0)}
/* 해에서 대운이 바뀌는 날(그 해 안에서 order 가 바뀌는 첫 구간의 from) */
function turnDate(m,y){const segs=m.years[y]||[];for(let i=1;i<segs.length;i++){const a=segs[i-1].order,b=segs[i].order;if((a===null?0:a)!==(b===null?0:b))return segs[i].from}return null}

function key(last){return FIELDS.map(k=>String(last[k]===undefined?'':last[k])).join('|')}
/* 불러오기: {status:'ok',data} | {status:'error',message} 를 돌려준다. 같은 입력은 캐시한다(성공만) */
async function load(last,call){
  if(!last||!last.birth_date)return {status:'error',message:'입력 정보가 없어 시기를 불러올 수 없습니다.'};
  if(typeof call!=='function')return {status:'error',message:'이 화면에서는 시기 정보를 불러올 수 없습니다(서버에 연결되지 않은 미리보기).'};
  const k=key(last);if(cache.has(k))return {status:'ok',data:cache.get(k)};
  const cs=chunks(last);
  const rs=await Promise.all(cs.map(ys=>call('/api/v1/analysis/periods',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(requestBody(last,ys))})));
  const bad=rs.find(r=>!r||!r.ok);
  if(bad)return {status:'error',message:'대운 정보를 불러오지 못했습니다'+(bad&&bad.status?'(오류 '+bad.status+')':'')+'. 해석 결과에는 영향이 없습니다.'};
  const data=model(rs.map(r=>r.j));
  if(!data||!data.list.length)return {status:'error',message:'이 입력에서는 대운 구간을 찾지 못했습니다.'};
  cache.set(k,data);return {status:'ok',data}
}
const peek=(last)=>(last&&last.birth_date)?(cache.get(key(last))||null):null;   // 이미 받아 둔 데이터만 돌려준다(홈을 위해 새로 요청하지 않는다)
window.MingliLife={load,peek,model,periodsOfYear,yearsOfPeriod,turnDate,hangul,key,clear:()=>cache.clear(),MAX_YEAR};
})();
