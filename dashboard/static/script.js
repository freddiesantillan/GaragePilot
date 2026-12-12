const el = id => document.getElementById(id);
const controls = document.querySelectorAll('[data-action]');
let data, busy = false;

function chart() {
  if (!data) return;
  const counts = new Map(data.days);
  const days = [];
  for (let i = Number(el('range').value)-1; i >= 0; i--) {
    const date = new Date();
    date.setDate(date.getDate()-i);
    const key = date.toLocaleDateString('sv-SE');
    days.push([key, counts.get(key) || 0]);
  }
  const max = Math.max(1,...days.map(day => day[1]));
  el('bars').replaceChildren();
  for (const [date,count] of days) {
    const bar = document.createElement('button');
    const fill = document.createElement('span');
    fill.style.height = Math.max(2,100*count/max)+'%';
    bar.title = date+' · '+count+' events';
    bar.setAttribute('aria-label',bar.title);
    bar.onclick = bar.onfocus = bar.onmouseenter = () => el('detail').textContent = bar.title;
    bar.append(fill);
    el('bars').append(bar);
    el('detail').textContent = bar.title;
  }
}
el('range').onchange = chart;

async function update(action) {
  if (busy) return;
  busy = true;
  controls.forEach(button => button.disabled = true);
  try {
    const response = await fetch('/api/state',action ? {
      method:'POST',headers:{'Content-Type':'application/json','X-GaragePilot':'simulation'},
      body:JSON.stringify({action})
    } : {cache:'no-store'});
    if (!response.ok) throw Error();
    const next = await response.json();
    const redraw = !data || JSON.stringify(next.days)!==JSON.stringify(data.days);
    data = next;
    el('sync').textContent = '● Connected';
    el('presence').textContent = data.away ? 'Away' : 'Home';
    el('position').textContent = data.opened ? 'Open' : 'Closed';
    el('door').classList.toggle('open', Boolean(data.opened));
    document.querySelectorAll('strong').forEach((node,i)=>node.textContent=data.counts[i]);
    el('history').textContent = data.recent.length ? '' : 'Try Arrive to record an event.';
    for (const [date,message] of data.recent) {
      const row = document.createElement('div');
      row.className = 'event';
      const time = document.createElement('time');
      time.textContent = date;
      row.append(message,time);
      el('history').append(row);
    }
    if (redraw) chart();
    controls.forEach(button => button.disabled = button.dataset.action === (data.opened?'open':'close'));
  } catch {
    el('sync').textContent = 'Update failed · retrying';
  } finally { busy = false; }
}
controls.forEach(button => button.onclick = () => update(button.dataset.action));
update();
setInterval(()=>update(),5000);
