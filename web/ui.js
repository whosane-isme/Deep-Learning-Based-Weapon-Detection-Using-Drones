const $=id=>document.getElementById(id);
const node=(tag,text)=>Object.assign(document.createElement(tag),{textContent:text});
const value=(n,u='')=>Number.isFinite(n)?n+u:'—';
const gib=n=>Number.isFinite(n)?(n/1024).toFixed(1)+' GiB':'—';
const date=at=>new Date(at).toLocaleString('en-GB',{hour12:false});
let runs=[],chosen=[],points=[],running=false,busy=false;
async function api(url,opts){
  const response=await fetch(url,opts);
  if(!response.ok)throw Error(response.status);
  return response.json();
}
function plot(){
  const c=document.querySelector('canvas'),ctx=c.getContext('2d'),d=devicePixelRatio;
  const w=c.clientWidth,h=c.clientHeight;
  c.width=w*d;c.height=h*d;ctx.scale(d,d);ctx.direction='ltr';
  ctx.font='12px Consolas';ctx.fillStyle='#9baeba';
  for(let i=0;i<=100;i+=25){
    const y=12+(100-i)*(h-40)/100;
    ctx.fillText(i+'%',0,y+4);ctx.fillStyle='#293640';ctx.fillRect(38,y,w-47,1);ctx.fillStyle='#9baeba';
  }
  for(let i=0;i<=60;i+=15)ctx.fillText(i?'-'+i+'s':'0s',w-24-i*(w-62)/60,h-3);
  const now=Date.now();
  for(const [key,color] of [['ram','#68c9ff'],['gpu','#bcf77d']]){
    ctx.strokeStyle=ctx.fillStyle=color;ctx.lineWidth=2.5;
    let last=null;
    for(const p of points){
      if(!Number.isFinite(p[key])){last=null;continue}
      const x=w-10-(now-p.time)*(w-48)/60000,y=12+(100-p[key])*(h-40)/100;
      if(last && p.time-last.time<7000){ctx.beginPath();ctx.moveTo(last.x,last.y);ctx.lineTo(x,y);ctx.stroke()}
      ctx.beginPath();ctx.arc(x,y,2.7,0,2*Math.PI);ctx.fill();last={x,y,time:p.time};
    }
  }
}
window.addEventListener('resize',plot);
function controls(){
  $('record').disabled=busy||(!$('mode').value.includes('host')&&!running);
  if(!busy)$('notice').textContent=$('record').disabled?'شغّل VODKA أولاً':'تُحفظ النتائج على جهازك';
}
$('mode').onchange=controls;
async function live(){
  try{
    const s=await api('/live'),g=s.host.gpu?.[0],ram=s.host.totalMiB-s.host.freeMiB;
    if(running!==s.running){running=s.running;controls()}
    $('connection').textContent='متصل محلياً';$('connection').className='ok';
    $('state').textContent=running?'VODKA قيد التشغيل':running===false?'VODKA مغلق':'حالة اللعبة غير متاحة';
    $('metrics').replaceChildren(...[
      ['معدل الإطارات',value(s.processes?.length===1?s.processes[0].fps:null,' FPS'),'من نافذة اللعبة'],
      ['معالج الرسوميات',value(g?.utilizationPct,'%'),g?.name??'غير متاح'],
      ['ذاكرة الرسوميات',gib(g?.usedMiB),'من '+gib(g?.totalMiB)],
      ['ذاكرة الجهاز',gib(ram),'المتاح '+gib(s.host.freeMiB)]
    ].map(([title,v,info])=>{
      const card=node('article',title);card.append(node('div',v),node('small',info));return card;
    }));
    const time=Date.now();
    points=points.filter(p=>time-p.time<60000);
    points.push({time,gpu:g?.utilizationPct,ram:100*ram/s.host.totalMiB});plot();
  }catch{
    $('connection').textContent='انقطع الاتصال';$('connection').className='';
    $('state').textContent='آخر قراءة محفوظة';running=false;controls();
  }finally{setTimeout(live,2500)}
}
function table(id,headers,rows,empty){
  const t=node('table',''),head=t.createTHead().insertRow();
  headers.forEach(h=>head.append(node('th',h)));
  const body=t.createTBody();
  for(const values of rows){
    const tr=body.insertRow();
    for(const v of values){const cell=tr.insertCell();cell.dir='auto';cell.append(v??'—')}
  }
  const msg=node('p',empty);msg.className='empty';
  $(id).replaceChildren(rows.length?t:msg);
}
function renderRuns(){
  $('export').disabled=!runs.length;
  const [a,b]=chosen.map(id=>runs.find(r=>r.at===id));
  function change(k,u){
    if(!Number.isFinite(a[k])||!Number.isFinite(b[k]))return '—';
    const n=Math.round((b[k]-a[k])*10)/10;
    return (n>0?'+':'')+n+u;
  }
  $('comparison').textContent=b?a.label+' ← '+b.label+'  |  فرق الإطارات '+change('meanFps',' FPS')+'  |  فرق استخدام المعالج الرسومي '+change('meanGpu',' نقطة مئوية'):runs.length?'اختر تجربتين لعرض الفرق من الأولى إلى الثانية.':'';
  table('runs',['التجربة','بداية التسجيل','المدة الفعلية','متوسط FPS','متوسط GPU','أقل ذاكرة متاحة'],runs.map(r=>{
    const check=document.createElement('input');check.type='checkbox';check.checked=chosen.includes(r.at);
    check.setAttribute('aria-label',r.label);
    check.onchange=()=>{chosen=check.checked?[...chosen,r.at].slice(-2):chosen.filter(id=>id!==r.at);renderRuns()};
    const name=node('span',r.label);name.prepend(check);
    return [name,date(r.at),(r.elapsedMs/1000).toFixed(1)+' s',value(r.meanFps),value(r.meanGpu,'%'),gib(r.minFreeMiB)];
  }),'ماكو تجارب مسجّلة بعد. ابدأ بقياس أداء الجهاز حتى لو اللعبة مغلقة.');
}
async function archive(){
  const data=await api('/archive');
  runs=data.runs;chosen=chosen.filter(id=>runs.some(r=>r.at===id));renderRuns();
  table('logs',['الملف','آخر تعديل','الإصدار','الدقة','هدف FPS','توليد الإطارات','LarpFPV'],data.sessions.map(s=>
    [s.name,date(s.modified),s.build,s.resolution,s.targetFps,s.frameGeneration,s.modLoaded?'محمّل':'—']),data.available?'لا توجد سجلات':'مجلد السجلات غير متوفر');
}
document.querySelector('form').onsubmit=async e=>{
  e.preventDefault();
  const label=$('label').value.trim(),seconds=Number($('duration').value),mode=$('mode').value;
  if(!label||busy)return;
  busy=true;controls();$('record').textContent='جارٍ التسجيل…';$('notice').textContent=label;
  let message;
  try{
    const result=await api('/record',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({label,seconds,mode})});
    message='تم حفظ '+result.count+' قراءة';await archive();
  }catch(err){message=err.message==='409'?'توجد تجربة قيد التسجيل':'تعذّر إكمال التسجيل'}
  finally{busy=false;controls();$('record').textContent='بدء التسجيل';$('notice').textContent=message}
};
$('export').onclick=()=>{
  const data=chosen.length?runs.filter(r=>chosen.includes(r.at)):runs;
  const link=node('a','');link.download='dronesafe.json';
  link.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
  link.click();setTimeout(()=>URL.revokeObjectURL(link.href),1000);
};
controls();live();
const refresh=()=>archive().catch(()=>{$('logs').textContent='تعذّر تحديث السجل'});
refresh();setInterval(refresh,15000);
