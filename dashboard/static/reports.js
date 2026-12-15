(() => {
  const root = document.createElement('div');
  root.id = 'insights';
  document.getElementById('report').before(root);
  root.innerHTML = `
    <div class="tools"><small>Simulator &nbsp; / &nbsp; All recorded activity</small>
      <span class="note" id="fresh" role="status"></span><button id="reload">Refresh ↻</button></div>
    <div id="results" hidden>
      <div class="metrics"></div>
      <div class="pair">
        <section><h2>Events by hour</h2><p id="hourText"></p><div class="plot" id="hours"></div>
          <div class="axis"><span>00</span><span>06</span><span>12</span><span>18</span><span>23</span></div></section>
        <section><h2>Opening methods</h2><p>Share of successful openings</p>
          <div class="ringbox"><div class="ring"><i></i></div><div class="legend"></div></div></section>
      </div>
      <section><h2>Monthly performance</h2><p>Growth compares event counts with the previous calendar month. The current month may be incomplete.</p>
        <div class="scroll" id="months"></div></section>
      <section><div class="split"><h2>Daily activity</h2><button id="download">Export daily CSV ↓</button></div>
        <p>Dates filter this section and its export. Only days with recorded activity appear.</p>
        <div class="filters"><label>From <input type="date" id="start"></label><label>Through <input type="date" id="end"></label><button id="clear">All dates</button></div>
        <p id="total"></p><div class="scroll" id="daily"></div></section>
    </div>`;
  const $ = s => root.querySelector(s);
  const pct = v => v == null ? '—' : Number(v).toLocaleString('en-US',{maximumFractionDigits:2})+'%';
  const node = (tag,text) => {
    const n=document.createElement(tag);
    n.textContent=text;
    return n;
  };
  function table(target, headings, rows) {
    const t=document.createElement('table');
    const head=t.createTHead().insertRow();
    headings.forEach(h=>head.append(node('th',h)));
    const body=t.createTBody();
    for(const row of rows){
      const tr=body.insertRow();
      row.forEach(v=>tr.append(node('td',v)));
    }
    $(target).replaceChildren(rows.length ? t : node('p','No recorded activity in this period.'));
  }
  let daily=[], filtered=[];
  function filter(){
    const a=$('#start').value, b=$('#end').value;
    filtered=daily.filter(r=>(!a||r.activity_date>=a)&&(!b||r.activity_date<=b));
    $('#total').textContent=a&&b&&a>b ? 'Choose an end date on or after the start date.' :
      filtered.reduce((n,r)=>n+r.total_events,0)+' events · '+filtered.length+' active days';
    $('#download').disabled=!filtered.length;
    table('#daily',['Date','Events','Openings','Automated','Auto share','Ignored','Denied'],
      filtered.map(r=>[r.activity_date,r.total_events,r.openings,r.automated_openings,pct(r.automation_pct),r.ignored,r.denied]));
  }
  $('#start').onchange=$('#end').onchange=filter;
  $('#clear').onclick=()=>{ $('#start').value=$('#end').value='';filter(); };
  $('#download').onclick=()=>{
    const fields=['activity_date','total_events','openings','manual_actions','automated_openings','denied','ignored','automation_pct'];
    const csv=[fields,...filtered.map(r=>fields.map(k=>r[k]??''))].map(row=>row.join(',')).join('\r\n');
    const a=document.createElement('a');
    a.href=URL.createObjectURL(new Blob([csv],{type:'text/csv'}));
    a.download='garagepilot-daily.csv';a.click();
    setTimeout(()=>URL.revokeObjectURL(a.href),1500);
  };
  function render(data){
    const s=data.summary[0], d=data.duplicates[0];
    $('.metrics').replaceChildren();
    for(const [title,value,note] of [
      ['Total events',s.total_events,s.denied_events+' denied'],
      ['Openings',s.total_openings,s.manual_openings+' manual'],
      ['Automation',pct(s.automation_percentage),s.automated_openings+' automated openings'],
      ['Duplicate share',pct(d.duplicate_rate_pct),d.duplicate_arrivals+' of '+d.total_arrivals+' arrivals']
    ]){
      const item=node('div','');item.className='metric';
      const v=node('span',value);v.className='number';
      const n=node('span',note);n.className='note';
      item.append(node('small',title),v,n);$('.metrics').append(item);
    }
    const ring=$('.ring'), share=s.automation_percentage;
    ring.style.background=share==null?'#303236':'conic-gradient(#e0e4ec '+share+'%, #484e57 0)';
    $('.ring i').textContent=pct(share);
    ring.setAttribute('aria-label','Automated share '+pct(share));
    $('.legend').replaceChildren(node('small','Opening count'));
    for(const r of data.adoption){
      const row=node('div',r.opening_method);row.append(node('span',r.total_openings));$('.legend').append(row);
    }
    const counts=Array(24).fill(0);
    data.hourly.forEach(r=>counts[Number(r.hour_of_day)]=r.total_events);
    const peak=Math.max(...counts);
    const label=i=>String(i).padStart(2,'0')+':00 · '+counts[i]+' events';
    $('#hourText').textContent=peak?'Peak · '+label(counts.indexOf(peak)):'No events recorded';
    $('#hours').replaceChildren(...counts.map((n,i)=>{
      const bar=node('button',''), fill=node('span','');
      bar.title=label(i);bar.setAttribute('aria-label',bar.title);
      fill.style.height=(peak?95*n/peak:0)+'%';bar.append(fill);
      bar.onfocus=bar.onmouseenter=bar.onclick=()=>$('#hourText').textContent=label(i);
      return bar;
    }));
    table('#months',['Month','Events','Openings','Auto share','Denied','Event growth'],
      data.monthly.map(r=>[r.month,r.total_events,r.openings,pct(r.automation_pct),r.denied_events,pct(r.monthly_growth_pct)]));
    daily=data.daily;filter();
  }
  let busy=false;
  async function refresh(){
    if(root.hidden||busy)return;
    busy=true;$('#reload').disabled=true;
    try{
      $('#fresh').textContent='Updating…';
      const state=await fetch('/api/state',{cache:'no-store'});
      if(!state.ok)throw Error('State unavailable');
      const response=await fetch('/api/analytics',{cache:'no-store'});
      if(!response.ok)throw Error('Reports unavailable');
      render(await response.json());
      $('#results').hidden=false;
      $('#fresh').textContent='Updated '+new Date().toLocaleTimeString();
    }catch(error){
      $('#results').hidden=true;
      $('#fresh').textContent='Reports unavailable. Try Refresh.';
      console.error(error);
    }finally{busy=false;$('#reload').disabled=false;}
  }
  function view(){root.hidden=location.hash!=='#analytics';refresh();}
  $('#reload').onclick=refresh;
  window.addEventListener('hashchange',view);view();
})();
