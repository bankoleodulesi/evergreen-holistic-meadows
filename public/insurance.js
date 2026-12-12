'use strict';
const search=document.getElementById('provider-search'), list=document.getElementById('provider-list'), count=document.getElementById('provider-count');
let rows=[];
function render(){list.replaceChildren();const filtered=rows.filter(r=>r.name.toLowerCase().includes(search.value.trim().toLowerCase()));for(const r of filtered){const li=document.createElement('li');li.textContent=r.name+' — '+(r.status==='confirmed'?'Facility-confirmed participation; benefits vary':'Unverified');list.append(li);}count.textContent=filtered.length+' options';}
search.addEventListener('input',render);fetch('/api/providers').then(r=>{if(!r.ok)throw Error();return r.json()}).then(r=>{rows=r;render()}).catch(()=>{count.textContent='Directory unavailable. Contact the facility.'});
