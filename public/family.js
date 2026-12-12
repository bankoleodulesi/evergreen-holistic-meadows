async function call(path,data,target){try{const r=await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const d=await r.json();target.textContent=r.ok?JSON.stringify(d,null,2):d.error;}catch{target.textContent='Service unavailable';}}
document.querySelector('#requests').onclick=()=>call('/api/family/requests',{},document.querySelector('#tracking'));
document.querySelector('#care').onsubmit=e=>{e.preventDefault();const d=Object.fromEntries(new FormData(e.target));e.target.reset();call('/api/family/read',d,document.querySelector('#updates'));};
