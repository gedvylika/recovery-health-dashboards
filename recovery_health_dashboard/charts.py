"""Standalone long-history dashboards, shared date axis, no external dependencies."""
import json
from html import escape

STYLE = """
:root{color-scheme:dark;--bg:#101722;--panel:#182331;--line:#304050;--muted:#a5b3c5;--text:#e8eef6;--accent:#52dbc2;--orange:#ffb56a}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:15px/1.5 system-ui,sans-serif}main{max-width:1440px;margin:auto;padding:28px}header{display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:14px}h1{font-size:clamp(25px,4vw,40px);margin:0}h2{font-size:20px;margin:0 0 12px}h3{font-size:16px;margin:0 0 8px}.muted,small{color:var(--muted)}a{color:var(--accent)}nav{display:flex;flex-wrap:wrap;gap:18px}nav a{text-decoration:none}.controls,.cards,.charts{display:grid;gap:14px;margin:20px 0}.controls{grid-template-columns:repeat(auto-fit,minmax(160px,1fr))}.cards{grid-template-columns:repeat(auto-fit,minmax(145px,1fr))}.charts{grid-template-columns:repeat(auto-fit,minmax(min(100%,450px),1fr))}.card,.panel{background:var(--panel);border:1px solid var(--line);border-radius:14px;padding:18px}.value{font-size:28px;font-weight:750;letter-spacing:-.7px;color:var(--accent);font-variant-numeric:tabular-nums}label{display:block;color:var(--muted);font-size:12px;margin-bottom:4px}select,input{width:100%;border:1px solid var(--line);background:var(--panel);color:var(--text);font:inherit;border-radius:7px;padding:9px}svg{display:block;width:100%;height:auto;overflow:visible}.scroll{overflow:auto;max-height:65vh}table{border-collapse:collapse;width:100%;white-space:nowrap;font-size:13px;font-variant-numeric:tabular-nums}td,th{border-bottom:1px solid var(--line);text-align:right;padding:9px 10px}th{color:var(--muted);position:sticky;top:0;background:var(--panel);z-index:1}td:first-child,th:first-child{text-align:left}tr:hover td{background:#ffffff08}.warning{color:var(--orange)}.tag{white-space:normal;color:var(--orange)}.legend{display:flex;gap:12px;flex-wrap:wrap;color:var(--muted);font-size:12px}.dot{display:inline-block;height:9px;width:9px;border-radius:50%;margin-right:4px}.spaced{margin-top:16px}footer{color:var(--muted);font-size:12px;margin-top:24px}button{background:var(--panel);border:1px solid var(--line);color:var(--text);border-radius:6px;padding:7px;cursor:pointer} @media(max-width:600px){main{padding:14px}.panel,.card{padding:12px}} @media print{body{background:white;color:black}.panel,.card{break-inside:avoid}.controls,nav{display:none}}
"""

SCRIPT=r"""
const D=JSON.parse(document.getElementById('payload').textContent), $=id=>document.getElementById(id);
const fmt=(v,n=1)=>v==null?'—':Number(v).toLocaleString('en',{maximumFractionDigits:n});
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const dx=d=>Date.parse(d+'T00:00:00Z')/86400000, day=x=>new Date(x*86400000).toISOString().slice(0,10);
const colors=['#52dbc2','#ffb56a','#75a9ff','#ef82a5','#b8a0ff'];
function card(title,value,detail=''){return '<div class="card"><small>'+esc(title)+'</small><div class="value">'+esc(value)+'</div><small>'+esc(detail)+'</small></div>'}
function panel(id,title,description){return '<section class="panel"><h3>'+esc(title)+'</h3><small>'+esc(description)+'</small><div id="'+id+'"></div></section>'}
function chart(id,series,{domain=null,calendar=false,zero=false,unit='',ref=null}={}){
 const points=series.flatMap(s=>s.points).filter(p=>p.y!=null&&Number.isFinite(p.y));
 if(!points.length){$(id).innerHTML='<p class="muted">No eligible data for this period.</p>';return}
 const W=1000,H=248,L=65,R=22,T=22,B=37;
 let lo=domain?domain[0]:Math.min(...points.map(p=>p.x)), hi=domain?domain[1]:Math.max(...points.map(p=>p.x));
 if(lo===hi){lo-=.5;hi+=.5}
 let mn=zero?Math.min(0,...points.map(p=>p.y)):Math.min(...points.map(p=>p.y)),mx=Math.max(...points.map(p=>p.y));
 if(ref!=null){mn=Math.min(mn,ref);mx=Math.max(mx,ref)}
 if(mx===mn){mx+=1;mn-=zero?0:1} else {let pad=(mx-mn)*.06;mx+=pad;if(!zero)mn-=pad}
 const X=x=>L+(x-lo)/(hi-lo)*(W-L-R),Y=y=>T+(mx-y)/(mx-mn)*(H-T-B);
 let svg='<svg viewBox="0 0 '+W+' '+H+'" role="img" aria-label="'+esc(id)+'">';
 for(let i=0;i<=4;i++){let y=mn+(mx-mn)*i/4,py=Y(y);svg+='<line x1="'+L+'" x2="'+(W-R)+'" y1="'+py+'" y2="'+py+'" stroke="#304050"/><text x="'+(L-8)+'" y="'+(py+4)+'" text-anchor="end" fill="#a5b3c5" font-size="12">'+fmt(y,2)+'</text>'}
 for(let i=0;i<=5;i++){let x=lo+(hi-lo)*i/5;svg+='<text x="'+X(x)+'" y="'+(H-12)+'" text-anchor="middle" fill="#a5b3c5" font-size="12">'+esc(calendar?day(Math.round(x)):fmt(x,0))+'</text>'}
 if(unit)svg+='<text x="'+L+'" y="15" fill="#a5b3c5" font-size="12">'+esc(unit)+'</text>';
 if(ref!=null)svg+='<line x1="'+L+'" x2="'+(W-R)+'" y1="'+Y(ref)+'" y2="'+Y(ref)+'" stroke="#a5b3c5" stroke-dasharray="5 5"/>';
 series.forEach((s,i)=>{
   let path='',on=false,c=s.color||colors[i%colors.length];
   for(const p of s.points){if(p.y==null||!Number.isFinite(p.y)){on=false;continue}
     const x=X(p.x).toFixed(2),y=Y(p.y).toFixed(2);
     if(s.bars){const base=Y(Math.max(mn,0)),w=Math.max(1,Math.min(20,(W-L-R)/(hi-lo+1)*.8));svg+='<rect x="'+(+x-w/2)+'" y="'+Math.min(y,base)+'" width="'+w+'" height="'+Math.max(1,Math.abs(y-base))+'" fill="'+c+'" opacity=".7"><title>'+esc((p.label??p.x)+': '+fmt(p.y,2))+'</title></rect>'}
     else {path+=(on?'L':'M')+x+' '+y+' ';if(!on)path+='l0.01 0 ';on=true}
   }
   if(path)svg+='<path d="'+path+'" fill="none" stroke="'+c+'" stroke-width="'+(s.width||2.5)+'" opacity="'+(s.opacity??1)+'" stroke-linecap="round" stroke-linejoin="round"/>';
 });
 svg+='</svg><div class="legend">'+series.map((s,i)=>'<span><i class="dot" style="background:'+(s.color||colors[i%colors.length])+'"></i>'+esc(s.name)+'</span>').join('')+'</div>';
 $(id).innerHTML=svg;
 // Calendar hover uses one interaction target instead of thousands of SVG markers.
 const el=$(id).querySelector('svg'); if(calendar){el.addEventListener('pointermove',e=>{const b=el.getBoundingClientRect(),p=(e.clientX-b.left)/b.width*W;let x=Math.round(lo+(p-L)/(W-L-R)*(hi-lo));if(x<lo||x>hi)return;let lines=series.map(s=>{let v=s.points.find(q=>q.x===x);return s.name+': '+fmt(v?.y,2)});$(id).querySelector('.hover').textContent=day(x)+' · '+lines.join(' · ');});$(id).insertAdjacentHTML('beforeend','<p class="muted hover">Hover over a date for values.</p>')}
}
const S=(rr,key,name,extra={})=>({name,points:rr.map(r=>({x:dx(r.date),y:r[key]})),...extra});
const measured=D.days.filter(r=>r.overnight_ms!=null);
const first=D.days[0]?.date,last=D.days.at(-1)?.date;
const hasHRV=measured.length>0;
const hfirst=measured[0]?.date,hlast=measured.at(-1)?.date;
const isHRV=document.body.dataset.page==='hrv';
let initialFirst=isHRV&&hasHRV?hfirst:first,initialLast=isHRV&&hasHRV?hlast:last;
if(initialFirst){$('from').value=initialFirst;$('to').value=initialLast;}
function selection(){return D.days.filter(r=>(!$('from').value||r.date>=$('from').value)&&(!$('to').value||r.date<=$('to').value))}
function lastValue(rr,k){return rr.filter(r=>r[k]!=null).at(-1)}
function valCard(rr,k,name,unit){let r=lastValue(rr,k);return card(name,r?fmt(r[k],2)+' '+unit:'—',r?r.date:'No eligible values')}
function heatmap(){
 const months=D.months,years=[...new Set(months.map(m=>m.month.slice(0,4)))],vals=months.filter(m=>m.mean_ms!=null).map(m=>m.mean_ms);
 if(!vals.length){$('heat').innerHTML='<p class="muted">Not enough measured nights per calendar month.</p>';return}
 const mn=Math.min(...vals),mx=Math.max(...vals);let header='<tr><th>Year</th>'+['Jan','Feb','Mar','Apr','May','Jun','Jul','Aug','Sep','Oct','Nov','Dec'].map(m=>'<th>'+m+'</th>').join('')+'</tr>';
 $('heat').innerHTML='<p class="muted">Lower HRV '+fmt(mn)+' ms · higher HRV '+fmt(mx)+' ms · blank = fewer than 60% of all nights measured.</p><table><thead>'+header+'</thead><tbody>'+years.map(y=>'<tr><td>'+y+'</td>'+Array.from({length:12},(_,i)=>{let m=months.find(m=>m.month===y+'-'+String(i+1).padStart(2,'0'));let v=m?.mean_ms;return v==null?'<td class="muted">—</td>':'<td title="'+m.n+'/'+m.days+' nights" style="background:hsl('+(25+145*(v-mn)/(mx-mn||1))+',48%,26%)">'+fmt(v,0)+'<br><small>'+m.n+'/'+m.days+'</small></td>'}).join('')+'</tr>').join('')+'</tbody></table>';
}
function hrvPage(){
 const c=D.cycles;
 $('cycleinfo').textContent=(c.weeks!=null?c.weeks+' qualifying weeks · '+fmt(c.coverage*100,0)+'% coverage · '+c.span_days+' days · ':'')+c.reason;
 chart('spectrum',[{name:'Explained detrended variance',points:c.scan.map(p=>({x:p.period,y:p.score*100}))}],{unit:'% · period in days',zero:true});
 chart('autocorr',[{name:'Correlation by lag',points:c.acf.map(p=>({x:p.lag,y:p.correlation}))}],{unit:'Correlation · lag in days',ref:0});
 $('peaks').innerHTML=c.peaks.length?'<table><thead><tr><th>Candidate period</th><th>Variance explained</th><th>Fitted amplitude</th><th>Cycles in span</th></tr></thead><tbody>'+c.peaks.map(p=>'<tr><td>'+p.period+' days</td><td>'+fmt(p.score*100)+'%</td><td>'+fmt(p.amplitude_ms)+' ms</td><td>'+fmt(p.cycles)+'</td></tr>').join('')+'</tbody></table>':'<p class="muted">No interior candidate peaks available.</p>';
 heatmap();
 function update(){
   const rr=selection(),valid=rr.filter(r=>r.overnight_ms!=null),domain=rr.length?[dx(rr[0].date),dx(rr.at(-1).date)]:null;
   $('cards').innerHTML=card('Measured nights',valid.length,rr.length?fmt(100*valid.length/rr.length,0)+'% of selected days':'No dates')+valCard(rr,'overnight_ms','Latest overnight HRV','ms')+valCard(rr,'overnight_ms_28','28-day HRV','ms')+valCard(rr,'overnight_ms_90','90-day HRV','ms')+valCard(rr,'overnight_ms_180','180-day HRV','ms');
   let series=[];if($('raw').checked)series.push(S(rr,'overnight_ms','Nightly HRV',{color:'#94a3b8',width:1,opacity:.35}));
   series.push(S(rr,'overnight_ms_7','7-day mean',{color:'#75a9ff',width:1.5}),S(rr,'overnight_ms_28','28-day mean',{color:'#52dbc2'}),S(rr,'overnight_ms_90','90-day mean',{color:'#ffb56a',width:3}),S(rr,'overnight_ms_180','180-day mean',{color:'#ef82a5',width:3}),S(rr,'overnight_ms_365','365-day mean',{color:'#b8a0ff',width:3}));
   chart('hrvlines',series,{domain,calendar:true,unit:'ms'});
   chart('baseline',[S(rr,'overnight_ms_7','7-day mean'),S(rr,'baseline_low_ms','Garmin baseline low'),S(rr,'baseline_high_ms','Garmin baseline high')],{domain,calendar:true,unit:'ms'});
   chart('deviation',[S(rr,'hrv_deviation_pct','7-day vs trailing 90-day mean')],{domain,calendar:true,unit:'%',ref:0});
 }
 bind(update);$('raw').addEventListener('change',update);update();
}
function bind(update){['from','to'].forEach(id=>$(id).addEventListener('change',update));$('all').addEventListener('click',()=>{$('from').value=initialFirst||'';$('to').value=initialLast||'';update()});$('year').addEventListener('click',()=>{if(initialLast){$('to').value=initialLast;$('from').value=day(Math.max(dx(initialFirst),dx(initialLast)-364));update()}})}
function adaptationPage(){
 const specs=[
 ...(D.extra_panels||[]),
 ['load','All-sport Garmin load','Rolling sum of recorded activity load; blank when any day or activity load missing.','load',[['load_7','7-day sum'],['load_28','28-day sum']]],
 ['duration','Recorded activity duration','7-day and 28-day sums; blank when daily coverage or an activity duration is missing.','min',[['activity_duration_7','7-day sum'],['activity_duration_28','28-day sum']]],
 ['hrv','Recovery: HRV','7-day and 28-day observed means.','ms',[['overnight_ms_7','7-day'],['overnight_ms_28','28-day']]],
 ['rhr','Resting heart rate','Daily resting HR, smoothed over 7 and 28 calendar days.','bpm',[['resting_hr_7','7-day'],['resting_hr_28','28-day']]],
 ['sleep','Sleep duration','Observed mean overnight hours; not inferred from missing nights.','hours',[['sleep_hours_7','7-day'],['sleep_hours_28','28-day']]],
 ['sleepvar','Sleep duration consistency','28-day population SD of measured sleep hours; lower means more consistent duration, not necessarily better sleep.','hours',[['sleep_duration_sd_28','28-day SD']]],
 ['score','Sleep score','Garmin proprietary score, not clinical sleep quality.','score',[['sleep_score_7','7-day'],['sleep_score_28','28-day']]],
 ['stress','Average stress','Garmin estimate from available daily summaries.','score',[['stress_avg_7','7-day'],['stress_avg_28','28-day']]],
 ['steps','Daily steps','Background movement and non-workout activity.','steps',[['steps_7','7-day'],['steps_28','28-day']]],
 ['battery','Body Battery','7-day means of available daily extremes.','score',[['battery_max_7','Daily maximum'],['battery_min_7','Daily minimum']]],
 ['resp','Daily respiration','7-day mean where provided by the device.','breaths/min',[['respiration_avg_7','7-day']]]
 ];
 $('panels').innerHTML=specs.map(s=>panel(s[0],s[1],s[2])).join('');
 function update(){const rr=selection(),domain=rr.length?[dx(rr[0].date),dx(rr.at(-1).date)]:null;
 $('cards').innerHTML=(D.extra_cards||[]).map(c=>valCard(rr,...c)).join('')+valCard(rr,'load_7','7-day Garmin load','')+valCard(rr,'overnight_ms_7','7-day HRV','ms')+valCard(rr,'resting_hr_7','7-day resting HR','bpm')+valCard(rr,'sleep_hours_7','7-day sleep','h');
 $('coverage').textContent=rr.length+' calendar dates · '+rr.filter(r=>r.activity_coverage).length+' queried activity days · '+rr.filter(r=>r.overnight_ms!=null).length+' HRV nights · '+rr.filter(r=>r.sleep_hours!=null).length+' sleep nights. Aligned axes; associations are not causal evidence.';
 specs.forEach(s=>chart(s[0],s[4].map(([key,name])=>S(rr,key,name)),{domain,calendar:true,unit:s[3]}));
 }
 bind(update);update();
}
isHRV?hrvPage():adaptationPage();
"""
CONTROLS='''<div class="controls"><div><label>From</label><input id="from" type="date"></div><div><label>To</label><input id="to" type="date"></div><div><label>Quick ranges</label><button id="all">All history</button> <button id="year">Last year</button></div></div>'''
HRV='''<div class="cards" id="cards"></div><section class="panel"><h2>Long-term HRV timeline</h2><p class="muted">Calendar-aligned trailing means. The longer windows help reveal multi-month or annual waves. At least 60% of each window must have measured nights.</p><label><input type="checkbox" id="raw" style="width:auto"> Show individual nights</label><div id="hrvlines"></div></section>
<section class="panel spaced"><h2>Personal baseline and deviation</h2><p class="muted">Compare Garmin's supplied baseline with your own rolling averages. Long-term averages are descriptive, not medical thresholds.</p><div id="baseline"></div><h3>HRV deviation from your trailing baseline</h3><div id="deviation"></div></section>
<section class="panel spaced"><h2>Year × month HRV</h2><p class="muted">All available years, independent of the selected date range. Cell numbers are mean HRV in ms and measured nights.</p><div class="scroll" id="heat"></div></section>
<section class="panel spaced"><h2>Do recurring slow cycles appear?</h2><p class="muted">All available HRV history. Weekly medians (minimum four nights), detrended, with actual calendar gaps retained. Scan tests periods from 21 to 730 days, and at least three cycles must fit in the observed span.</p><p id="cycleinfo" class="warning"></p><h3>Period scan</h3><div id="spectrum"></div><h3>Autocorrelation — does a similar HRV pattern recur after a given lag?</h3><div id="autocorr"></div><h3>Candidate periods (not confirmed)</h3><div class="scroll" id="peaks"></div><p class="muted">A peak is an exploratory clue, not a diagnosis or statistical proof. Compare with the timeline and month grid; device changes, seasonal behavior, stress and illness can create similar patterns. Positive autocorrelation at matching lags strengthens a descriptive hunch but does not establish periodicity.</p></section>
<p><a href="hrv-monthly.csv">Monthly data</a> · <a href="hrv-cycle-scan.csv">Period scan CSV</a> · <a href="hrv-autocorrelation.csv">Autocorrelation CSV</a> · <a href="wellness-daily.csv">Daily data</a></p>'''
ADAPT='''<div class="cards" id="cards"></div><p class="muted" id="coverage"></p><div id="panels" class="stack"></div><p><a href="wellness-daily.csv">Download daily aggregate CSV</a></p>'''
def render(data,page,*,navigation=None,brand="RECOVERY HEALTH DASHBOARD",extra_panels=(),extra_cards=(),overview_title="Recovery & activity"):
    """Offline reusable pages. Extension panels/cards refer to caller's daily columns."""
    if page not in ("hrv","adaptation"): raise ValueError("Unknown page")
    title="Long-term HRV" if page=="hrv" else overview_title
    navigation=navigation or [("Overview","index.html"),("Long-term HRV","hrv.html")]
    nav="".join(f'<a href="{escape(href,quote=True)}">{escape(label)}</a>' for label,href in navigation)
    payload={**data,"extra_panels":list(extra_panels),"extra_cards":list(extra_cards)}
    body=json.dumps(payload,separators=(",",":"),ensure_ascii=False,allow_nan=False).replace("<","\\u003c").replace("&","\\u0026")
    version=escape(str(data.get("kpi_version","0.1")))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(title)}</title><style>{STYLE}.stack{{display:grid;gap:14px}}.hover{{font-size:12px;min-height:18px}}</style></head><body data-page="{page}"><main><header><div><small>{escape(brand)} · KPI {version}</small><h1>{escape(title)}</h1></div><nav>{nav}</nav></header>{CONTROLS}{HRV if page=="hrv" else ADAPT}<footer>Private offline report · Calendar dates · missing values remain missing · exploratory metrics, not clinical interpretation.</footer></main><script id="payload" type="application/json">{body}</script><script>{SCRIPT}</script></body></html>"""
