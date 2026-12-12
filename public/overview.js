const metrics=document.querySelector('#metrics'), message=document.querySelector('#message');
let generation=0;
function clear(){generation++;metrics.replaceChildren();message.textContent='';}
async function refresh(){clear();const current=generation;message.textContent='Loading…';try{const r=await fetch('/api/admin/overview',{cache:'no-store'});if(current!==generation)return;if(r.status===401){location.replace('/admin.html');return}if(r.status===403)throw Error('Dashboard permission required');if(!r.ok)throw Error('Dashboard unavailable');const data=await r.json();if(current!==generation||document.hidden)return;for(const [key,value] of Object.entries(data)){const card=document.createElement('article'),heading=document.createElement('h3'),p=document.createElement('p');heading.textContent=key==='simulated_payment_cents'?'Total simulated payments':key.replaceAll('_',' ');p.textContent=key==='simulated_payment_cents'?new Intl.NumberFormat('en-US',{style:'currency',currency:'USD'}).format(value/100):typeof value==='object'?Object.entries(value).map(([k,v])=>`${k}: ${v}`).join(' · ')||'No records':String(value);card.append(heading,p);metrics.append(card)}message.textContent='Updated '+new Date().toLocaleTimeString()}catch(e){if(current===generation)message.textContent=e.message}}
document.querySelector('#refresh').onclick=refresh;
window.addEventListener('pagehide',clear);
window.addEventListener('pageshow',e=>{if(e.persisted)refresh()});
document.addEventListener('visibilitychange',()=>{if(document.hidden)clear();else refresh()});
window.addEventListener('storage',e=>{if(e.key==='ht_staff_logout')refresh()});
refresh();
