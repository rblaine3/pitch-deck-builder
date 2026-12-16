(()=>{const all=[...document.querySelectorAll('img.slide')],v=document.querySelector('.viewer'),vi=v.querySelector('img'),c=v.querySelector('.count');let i=-1;
const show=k=>{i=(k+all.length)%all.length;vi.src=all[i].src;vi.alt=all[i].alt;c.textContent=(i+1)+' of '+all.length;v.hidden=false};
all.forEach((im,k)=>im.addEventListener('click',()=>show(k)));v.addEventListener('click',()=>{v.hidden=true});
document.addEventListener('keydown',e=>{if(v.hidden)return;if(e.key==='Escape')v.hidden=true;if(e.key==='ArrowRight'||e.key===' '){e.preventDefault();show(i+1)}if(e.key==='ArrowLeft')show(i-1)});})();
