(() => {
 const byId = id => document.getElementById(id);
 const bars = byId('bars');
 let rows = [];
 function draw(){
   const buttons = [...bars.querySelectorAll('button')];
   const w = bars.clientWidth, h = bars.clientHeight;
   if (!w || !buttons.length) return;
   bars.querySelector('svg')?.remove();
   rows = buttons.map(b => [b.title.slice(0,10),Number(b.title.split(' · ')[1].split(' ')[0])]);
   const max = Math.max(1,...rows.map(r=>r[1]));
   const points = rows.map(([date,n],i)=>{
     buttons[i].dataset.label = rows.length===7 ? new Date(date+'T12:00').toLocaleDateString('en-US',{weekday:'short'}) : i%5===2 ? date.slice(5) : '';
     return [(i+.5)*w/rows.length,h-4-n*(h-9)/max];
   });
   const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
   svg.setAttribute('width',w); svg.setAttribute('height',h); svg.setAttribute('aria-hidden','true');
   svg.innerHTML='<polyline fill="none" stroke="#c7cdd5" stroke-width="1.6" points="'+points.join(' ')+'"/>'+points.map(([x,y],i)=>'<circle cx="'+x+'" cy="'+y+'" r="'+(rows[i][1]===max?5:3)+'" fill="#e0e4eb"/>').join('');
   bars.prepend(svg);
   const total = rows.reduce((sum,r)=>sum+r[1],0);
   byId('summary').textContent=total+' events across '+rows.length+' days · '+rows.filter(r=>r[1]).length+' active days';
   byId('days').replaceChildren(...rows.slice().reverse().map(([date,n])=>{
     const line=document.createElement('div'), value=document.createElement('span');
     line.className='event'; value.textContent=n+' events'; line.append(date,value);return line;
   }));
 }
 new MutationObserver(changes=>{
   if(changes.some(c=>[...c.addedNodes].some(n=>n.nodeName==='BUTTON'))) draw();
 }).observe(bars,{childList:true});
 new ResizeObserver(draw).observe(bars);
 function view(){
   const show=location.hash==='#analytics';
   byId('garage').hidden=show; byId('report').hidden=!show;
   document.querySelector('.grid').classList.toggle('analysis',show);
   document.querySelector('main').classList.toggle('analysis',show);
   document.querySelector('h1').textContent=show?'Analytics':'Garage overview';
   document.querySelectorAll('nav a').forEach(a=>a.toggleAttribute('aria-current',a.hash===(show?'#analytics':'#overview')));
   draw();
 }
 byId('csv').onclick=()=>{
   const a=document.createElement('a');
   a.href=URL.createObjectURL(new Blob(['date,events\r\n'+rows.join('\r\n')],{type:'text/csv'}));
   a.download='garagepilot-daily.csv';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
 };
 window.addEventListener('hashchange',view);view();
})();
