/* Plays the waiting animations inside the studio page. It sits on top: it wraps draw() and go(), never writes into a region the
   page draws itself, and if anything here fails the page carries on exactly as before.
   It always has the main area, for as long as the step runs. On the plan it has the whole area until the plan is done, then the slides take its place in one go. */
(()=>{
if(!window.DeckWait||typeof draw!=='function'||typeof go!=='function')return;
const css=document.createElement('style');css.textContent=`
.dwbig{position:absolute;z-index:3;display:grid;place-items:center;overflow:hidden;border-radius:18px;background:var(--well);container-type:size;animation:dwin .4s ease-out}
[data-dw=plan] #outline{overflow:hidden}[data-dw=plan] #outline>*{visibility:hidden}
.dwbig>.dw{--cap:clamp(19px,min(3.7cqw,5.4cqh),38px);width:min(94cqw,calc((100cqh - var(--cap)*1.65 - 26px)*16/9))}.dwbig .dw-cap span{white-space:nowrap}@media(max-width:900px){.dwbig>.dw{--cap:clamp(13px,4.1cqw,24px)}}
@keyframes dwin{from{opacity:0}}`;document.head.appendChild(css);
const n=x=>(x||[]).length,shown=e=>e&&e.offsetWidth>0&&e.offsetHeight>0;
/* which animation, and whether there is already something real to look at */
function want(){
 if(!S.started||S.deck||isHeld()||S.original&&S.original.error)return null;
 const m=S.making||{},own=S.sofar||{};if(down>2)return null;         // the page lost its server: nothing is running that we know of
 if(view==='slide')return!(S.read||{}).done&&follow===true&&waits()?'reading':null;                     // until the first slide is marked up, or they open one themselves
 if(view==='plan'){if(S.approved)return null;if(S.planNote)return'plan';if(S.story||!S.reply)return null;return n(live().plan)?'write':(live().steps||[]).some(x=>/order|new plan/.test(x.text))?'order':'answers'}
 if(view==='looks'){if(!document.getElementById('dwspot'))return null;const o=S.options;return S.lookNote?'styles':o?(loaded('cover')?'ending':'covers'):n(own.styles)||live().styles||n(m.looks)?'looks':'pick'}
 if(view==='work'){if(S.questions&&!S.answers&&!S.story)return null;
  if(S.choice){const l=S.draft||[],d=some(l).length,all=n((S.approved||S.story||{}).slides);if(drawHero.i!=null&&(d||n(m.looks)))return null;
   if(d&&ownOn(heroAt(l)+1).notes.some(x=>!x.fixed))return null;                                    // my own red pen, on the real slide
   return d?ownList()||all&&d>=all?'checking':'build':n(m.looks)?'build':'setup'}
  return S.approved?'styles':stage()==='reading'?'gather':'plan'}
 return null}
const MID={slide:['#v-slide .mid1'],plan:['#outline'],looks:['#dwspot'],work:['#v-work .hero']};
let w=null,box=null,at='';
const out9=document.getElementById('outline'),off=()=>{if(at==='plan'&&view==='plan'&&!matchMedia('(prefers-reduced-motion: reduce)').matches)out9.animate([{opacity:0},{opacity:1}],{duration:350,easing:'ease-out'});delete document.body.dataset.dw;if(w)w.stop();if(box)box.remove();w=box=null;at=''};
function place(t,v){const a=t.getBoundingClientRect(),b=v.getBoundingClientRect(),small=innerWidth<=900,out=view==='plan',g=out?16:0,l=out&&!small?24:g;
 const h=Math.min(a.height,small?innerWidth*.72:b.bottom-a.top)-(g?8+16:0);if(out)out9.scrollTop=0;
 box.style.cssText=`left:${a.left-b.left+v.scrollLeft+l}px;top:${a.top-b.top+v.scrollTop+(g?8:0)}px;width:${a.width-l-g}px;height:${Math.max(h,small?innerWidth*.6:240)}px`}
function wait(){const name=want();if(!name)return off();const v=document.getElementById('v-'+view),t=MID[view].map(q=>document.querySelector(q)).find(shown);if(!t)return off();
 if(view!==at||!box.isConnected){off();at=view;box=document.createElement('div');box.className='dwbig';v.appendChild(box);document.body.dataset.dw=view;place(t,v);w=DeckWait.mount(box,name,{base:'/waiting/img/'})}
 else{w.set(name);place(t,v)}}
const safe=()=>{try{wait()}catch(e){try{off()}catch(x){}console.warn('waiting animation',e)}};
const draw0=draw,go0=go;window.draw=function(){const r=draw0.apply(this,arguments);safe();return r};window.go=function(){const r=go0.apply(this,arguments);safe();return r};
const one0=drawOne;window.drawOne=function(){const r=one0.apply(this,arguments);safe();return r};setInterval(safe,2000);
addEventListener('resize',()=>requestAnimationFrame(safe));safe();
})();
