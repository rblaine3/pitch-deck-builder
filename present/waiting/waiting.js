/* Waiting-page animations for the deck builder. No dependencies.
     const w = DeckWait.mount(element, 'reading', {base:'waiting/img/'});
     w.set('plan');   // change scene
     w.stop();        // take it off the page
   Steps: gather, reading, plan, styles, building, checking. Each one plays a list of scenes in turn (LISTS, near the end).
   Options: base (folder of the pictures), small (no caption, for the side panel), only (loop this one scene), at (freeze on a second, for screenshots). */
(()=>{
const CSS=`
.dw{position:relative;width:100%;color:var(--ink,#16181b);font-family:"Instrument Sans",-apple-system,"Helvetica Neue",Arial,sans-serif}
.dw .dw-st{position:relative;width:100%;aspect-ratio:16/9}
/* wider than the scene and soft at the edges, so a tool leaving the desk never looks chopped off */
.dw .dw-cl{position:absolute;inset:0 -12%;overflow:hidden;-webkit-mask:linear-gradient(transparent,#000 4%,#000 94%,transparent),linear-gradient(90deg,transparent,#000 5%,#000 95%,transparent);-webkit-mask-composite:source-in;mask:linear-gradient(transparent,#000 4%,#000 94%,transparent),linear-gradient(90deg,transparent,#000 5%,#000 95%,transparent);mask-composite:intersect}
.dw .dw-in{position:absolute;left:9.6774%;top:0;width:1600px;height:900px;transform-origin:0 0}
.dw-in *{box-sizing:border-box;margin:0;padding:0}
.dw-in>*{position:absolute;left:0;top:0;will-change:transform}
.dw-cap{position:relative;height:calc(var(--cap,26px)*1.3);margin-top:calc(var(--cap,26px)*.35);text-align:center;font:750 var(--cap,26px)/1.3 'Bricolage Grotesque','Instrument Sans',sans-serif;letter-spacing:-.022em}
.dw-cap span{position:absolute;inset:0;transition:opacity .35s}
.dw.small .dw-cap{display:none}
.dw-s{width:800px;height:450px;background:#fff;color:#16181b;overflow:hidden;border-radius:3px;box-shadow:0 1px 3px rgba(10,12,14,.2),0 14px 34px rgba(10,12,14,.22)}
.dw-s>*{position:absolute}.dw-s img{display:block;object-fit:cover}
.dw-s h4{left:44px;top:38px;font-size:46px;line-height:1.02;font-weight:700;letter-spacing:-.035em}
.dw-s i{display:block;background:#c9cdd1;border-radius:3px}
.dw-ink{left:0;top:0;width:100%;height:100%;overflow:visible;pointer-events:none}
.dw-ink{fill:none;stroke:#e0301e;stroke-width:6;stroke-linecap:round;stroke-linejoin:round}
.dw-nt{color:#bd2010;font-weight:700;font-size:38px;letter-spacing:-.02em;white-space:nowrap}
.dw-pr{filter:drop-shadow(0 10px 9px rgba(8,10,12,.3))}
.dw-pr img{display:block;width:100%}
.dw-lens{border-radius:50%;overflow:hidden;background:var(--well,#d6d8da)}
.dw-lens>div{position:absolute;left:0;top:0;width:1600px;height:900px;transform-origin:0 0}.dw-lens>div>*{position:absolute;left:0;top:0}
.dw-tape{width:120px;height:38px;background:rgba(232,217,178,.93);box-shadow:0 1px 2px rgba(0,0,0,.18);clip-path:polygon(0 0,3% 18%,0 34%,3% 52%,0 70%,3% 86%,0 100%,100% 100%,97% 84%,100% 66%,97% 48%,100% 30%,97% 14%,100% 0)}
.dw-no{font-size:42px;font-weight:700;color:#e0301e}
`;
/* ---- small kit: every scene is a function of the clock, so any moment can be drawn again exactly ---- */
const C=(v,a=0,b=1)=>Math.max(a,Math.min(b,v));
const io=k=>k<.5?4*k*k*k:1-(-2*k+2)**3/2, out=k=>1-(1-k)**3, back=k=>1+2.2*(k-1)**3+1.2*(k-1)**2, lin=k=>k, inn=k=>k*k*k;
const seg=(t,a,b,e=io)=>e(C((t-a)/(b-a)));
/* key(t,[[time,[x,y,rot,scale,opacity],ease],...]) */
const key=(t,f)=>{if(t<=f[0][0])return f[0][1].slice();for(let i=1;i<f.length;i++)if(t<=f[i][0]){const a=f[i-1],b=f[i],k=seg(t,a[0],b[0],b[2]||io);return a[1].map((v,j)=>v+(b[1][j]-v)*k)}return f[f.length-1][1].slice()};
const pose=(el,[x,y,r=0,s=1,o=1])=>{el.style.transform=`translate(${x}px,${y}px) translate(-50%,-50%) rotate(${r}deg) scale(${s})`;el.style.opacity=o;el.style.visibility=o<=0?'hidden':''};
const on=([x,y,r=0,s=1],lx,ly)=>{const a=r*Math.PI/180,u=(lx-400)*s,v=(ly-225)*s;return[x+u*Math.cos(a)-v*Math.sin(a),y+u*Math.sin(a)+v*Math.cos(a)]};
const mix=(a,b,k)=>a.map((v,i)=>v+(b[i]-v)*k);
let B='';
const el=(p,c,h='',st='')=>{const d=document.createElement('div');d.className=c;d.innerHTML=h;d.style.cssText=st;p.appendChild(d);return d};
const src=n=>typeof B==='string'?B+n+'.webp':B[n],im=(n,st='')=>`<img src="${src(n)}" alt="" draggable="false" style="${st}">`;
const slide=(p,h,st='')=>el(p,'dw-s',h+'<svg class="dw-ink" viewBox="0 0 800 450"></svg>',st);
/* a mark with several strokes (an arrow, an X) is drawn one stroke after another, the way a hand does it */
const path=(s,d,w)=>{const N='http://www.w3.org/2000/svg',g=document.createElementNS(N,'g');if(w)g.style.strokeWidth=w;s.querySelector(':scope>.dw-ink').appendChild(g);
 const P=d.split(/(?=M)/).map(x=>{const p=document.createElementNS(N,'path');p.setAttribute('d',x.trim());g.appendChild(p);return p});let L,T;const len=()=>{if(!L){L=P.map(p=>p.getTotalLength());T=L.reduce((a,b)=>a+b,0)}};
 return{p:g,k(v){len();g.style.opacity=v>0?1:0;let r=v*T;P.forEach((p,i)=>{const n=C(r,0,L[i]);r-=L[i];p.style.strokeDasharray=`${n} ${L[i]+50}`;p.style.visibility=n>0?'':'hidden'})},
  at(v){len();let r=C(v)*T,i=0;while(i<P.length-1&&r>L[i])r-=L[i++];const q=P[i].getPointAtLength(r);return[q.x,q.y]}}};
const prop=(p,n,w)=>el(p,'dw-pr',im(n),`width:${w}px`);
const pencil=p=>{const e=prop(p,'pencil',430);e.style.transformOrigin='0 50%';return(x,y,r=-48)=>{e.style.transform=`translate(${x}px,${y}px) translate(0,-50%) rotate(${r}deg)`}};
/* the pencil: [from,to,k=>[x,y],writing]. Between jobs it hops to where the next one starts */
const pen=(move,t,jobs)=>{let a=jobs[0];for(let i=0;i<jobs.length;i++){const j=jobs[i];if(t<j[0]){const n=j,gap=n[0]-a[1],d=Math.min(gap,.6),away=n[2](0)[1]>1100,k=away?seg(t,a[1],a[1]+d):seg(t,n[0]-d,n[0]),q=mix(a[2](1),n[2](0),k);return move(q[0],q[1]-70*Math.sin(Math.PI*k),-48+6*Math.sin(Math.PI*k))}if(t<=j[1]){const k=(t-j[0])/(j[1]-j[0]),q=j[2](k);return move(q[0],q[1],-48+(j[3]?5*Math.sin(t*17):0))}a=j}const q=a[2](1);move(q[0],q[1])};
const rest=(x,y)=>()=>[x,y];
/* a glass that really magnifies the slide under it */
const loupe=(p,list)=>{const R=176,m=1.55,ln=el(p,'dw-lens','<div></div>',`width:${R*2}px;height:${R*2}px`),w=ln.firstChild,cl=list.map(s=>{const c=s.cloneNode(true);c.querySelectorAll('.dw-ink').forEach(x=>x.remove());w.appendChild(c);return c}),g=prop(p,'loupe',640);
 return(x,y,r=0)=>{ln.style.transform=`translate(${x-R}px,${y-R}px)`;w.style.transform=`translate(${R}px,${R}px) scale(${m}) translate(${-x}px,${-y}px)`;cl.forEach((c,i)=>{c.style.transform=list[i].style.transform;c.style.opacity=list[i].style.opacity;c.style.visibility=list[i].style.visibility});g.style.transformOrigin=`${LX*640}px ${LY*640}px`;g.style.transform=`translate(${x-LX*640}px,${y-LY*640}px) rotate(${r}deg)`}};
const LX=.3005,LY=.3005,WY=0.5625,RH=0.0625;
/* a sheet over the whole desk for marks that belong to no slide, and words written on from left to right */
const over=p=>{const s=document.createElementNS('http://www.w3.org/2000/svg','svg');s.setAttribute('class','dw-ink');s.setAttribute('viewBox','0 0 1600 900');s.style.cssText='width:1600px;height:900px';p.appendChild(s);return{querySelector:()=>s}};
const wr=(e,t,a,d=.35,x=0,r=-3)=>{const k=seg(t,a,a+d,lin);e.style.transform=`translate(${x}px,0) rotate(${r}deg)`;e.style.clipPath=`inset(-10% ${100-k*100}% -20% 0)`;e.style.opacity=k>0?1:0};

/* ---- the made-up deck: a lemonade stand raising a round ---- */
const bars=(w,n,x,y,g=26,h=11)=>Array.from({length:n},(_,i)=>`<i style="left:${x}px;top:${y+i*g}px;width:${w*[1,.94,.98,.9,1,.96,.88,.97,.62][i%9]}px;height:${h}px"></i>`).join('');
const chart=(x,y,w,h,c='#b9bec3',hi='#f5c518')=>[.1,.16,.22,.35,.52,.74,1].map((v,i)=>`<i style="left:${x+i*w/7}px;top:${y+h-v*h}px;width:${w/7*.7}px;height:${v*h}px;background:${i>4?hi:c};border-radius:2px"></i>`).join('');
let D;const deck=()=>({
 wall:`<h4 style="font-size:36px">Synergizing the beverage experience</h4>${bars(700,9,46,108,34,14)}`,
 chart:`<h4>41 stands, up from 3</h4>${chart(48,130,700,270)}`,
 buried:`<h4>Our growth journey</h4>${chart(48,120,700,220,'#b9bec3','#b9bec3')}<b style="left:48px;top:373px;font-size:16px;font-weight:500;white-space:nowrap">41 stands, up from 3</b>${bars(440,2,262,377,17,7)}`,
 team:`<h4>The founders</h4>${im('lemon','left:150px;top:118px;width:230px;height:230px')}${im('lime','left:420px;top:118px;width:230px;height:230px')}<b style="left:150px;top:362px;font-size:24px">Lemon, CEO</b><b style="left:420px;top:362px;font-size:24px">Lime, CTO</b>`,
 cart:`${im('cart','right:0;top:0;width:430px;height:450px')}<h4 style="width:300px;top:120px;font-size:54px">Lemonade that finds you</h4>`,
 glass:`<h4>The product</h4>${bars(300,5,46,130,34,14)}${im('glass','right:90px;top:60px;height:350px;width:auto')}`,
 ask:`<h4>We’re raising 200 lemons</h4>${bars(420,3,46,130,38,16)}<b style="left:40px;bottom:40px;font-size:120px;line-height:1;letter-spacing:-.05em;color:#f0b800">200</b>`,
 why:`<h4>Nobody walks to a lemonade stand</h4><b style="left:40px;top:165px;font-size:170px;line-height:1;letter-spacing:-.06em;color:#f0b800">0.2 mi</b><span style="left:48px;top:360px;font-size:26px">is as far as anyone goes when it’s hot</span>`,
 clip:`<h4 style="font-size:36px">Our values</h4>${[0,1,2,3,4,5].map(i=>`<i style="left:${60+i%3*240}px;top:${120+(i/3|0)*150}px;width:190px;height:90px;border-radius:45px"></i>`).join('')}`
});
const X0=2420;
const S={

/* ---- 1. nothing but a website, or getting the pictures out ---- */
gather:{dur:11.2,still:8.4,beats:[[0,'Let’s look through your website'],[2,'Cut out the pictures, logo and colors worth using'],[8.5,'And keep them for your slides']],make(r){
 const web=el(r,'dw-s',`<i style="left:0;top:0;width:100%;height:44px;background:#e9ebed;border-radius:0"></i>${[0,1,2].map(i=>`<i style="left:${18+i*22}px;top:16px;width:12px;height:12px;border-radius:50%;background:#b9bec3"></i>`).join('')}<span style="left:110px;top:9px;font-size:18px;color:#4a5158">lemonadethatfindsyou.com</span>${bars(330,5,40,150,30,13)}<b style="left:40px;top:340px;background:#16181b;color:#fff;font-size:20px;padding:10px 20px;border-radius:8px">Find me lemonade</b>`,'height:560px');
 const hole=(x,y,w,h)=>{const d=document.createElement('div');d.style.cssText=`left:${x}px;top:${y}px;width:${w}px;height:${h}px;background:repeating-linear-gradient(45deg,#e4e6e8 0 8px,#eef0f1 8px 16px)`;web.appendChild(d)};hole(410,100,340,400);hole(40,78,152,48);
 const logo=el(r,'','<b style="font-size:34px;letter-spacing:-.04em;color:#16181b;white-space:nowrap;background:#ffd21f;padding:4px 14px;display:block;box-shadow:0 2px 5px rgba(0,0,0,.12)">Squeeze</b>');
 const pic=el(r,'',im('cart','width:340px;height:400px;object-fit:cover;display:block;box-shadow:0 2px 6px rgba(0,0,0,.2)'));
 const dots=['#ffd21f','#9fd0ee','#16181b'].map(c=>el(r,'','',`width:92px;height:124px;background:linear-gradient(${c} 74%,#fff 74%);border-radius:4px;box-shadow:0 2px 8px rgba(0,0,0,.22)`));
 const sc=prop(r,'scissors',300),W=[560,440,0,1,1],wx=160,wy=160;   // page's top-left corner on the desk
 return t=>{const o=seg(t,8.7,9.5,inn),i=seg(t,0,.8,out),yy=900*(1-i);pose(web,[W[0]-o*1400,W[1]+yy,-1.5*(1-i)-o*6,1]);
  const px=wx+410+170,py=wy+100+200;
  // the scissors run along the top and down the side of the picture
  const a=[wx+400,wy+100],b=[wx+750,wy+100],c=[wx+750,wy+500],q=key(t,[[1,[1900,100,0]],[2,[b[0]+130,b[1],0]],[4,[a[0]+150,a[1],0]],[4.4,[c[0],a[1]+10,-90]],[5.8,[c[0],c[1]-60,-90]],[6.5,[1800,1150,-40],inn]]);
  const snip=t>2&&t<5.8?.55+.45*Math.abs(Math.cos(t*9)):1;sc.style.transform=`translate(${q[0]}px,${q[1]}px) translate(-50%,-50%) rotate(${q[2]}deg) scaleY(${snip})`;
  pose(pic,key(t,[[0,[px,py+900,0,1]],[.8,[px,py,0,1],out],[5.9,[px,py,0,1]],[6.9,[1230,330,5,.98],back],[8.9,[1230,330,5,.98]],[9.6,[800,330,5,.98]],[10.5,[800,330,5,.98]],[11.2,[800,330-1100,5,.98],inn]]));
  pose(logo,key(t,[[0,[wx+40+84,wy+102+900,0,1]],[.8,[wx+124,wy+102,0,1],out],[6.8,[wx+124,wy+102,0,1]],[7.6,[1160,610,-4,1.5],back],[8.9,[1160,610,-4,1.5]],[9.6,[730,610,-4,1.5]],[10.5,[730,610,-4,1.5]],[11.2,[730,-490,-4,1.5],inn]]));
  dots.forEach((d,n)=>{const f=[[1250,180],[1130,300],[wx+115,wy+362]][n];pose(d,key(t,[[7.2+n*.2,[...f,0,.1,0]],[7.25+n*.2,[...f,0,.2,1]],[7.8+n*.2,[1120+n*112,760,-5+n*5,1,1],back],[8.9,[1120+n*112,760,-5+n*5,1,1]],[9.6,[690+n*112,760,-5+n*5,1,1]],[10.5,[690+n*112,760,-5+n*5,1,1]],[11.2,[690+n*112,760-1100,-5+n*5,1,1],inn]]))})}}},

/* ---- 2. reading the deck ---- */
reading:{dur:14,still:9.05,beats:[[0,'Let’s flip through it once, like an investor would'],[4.7,'Then look closely at the parts that matter'],[9.4,'And mark up what works and what doesn’t']],make(r){
 const P=[800,440,0,1.45],a=slide(r,D.wall),b=slide(r,D.buried),c=slide(r,D.team);
 const strike=path(a,'M40,116 C220,104 420,126 744,108 C520,136 260,140 52,158 C260,150 520,168 730,172 C500,196 240,204 46,226 C260,214 520,236 716,240 C500,262 240,272 50,296 C260,284 480,300 700,306',8),huh=el(a,'dw-nt','huh?','left:600px;top:372px;font-size:54px;background:#fff;padding:0 12px');
 const ring=path(b,'M190,362 C120,352 34,358 34,386 C36,414 240,414 244,386 C246,360 160,354 96,361'),first=el(b,'dw-nt','say this first','left:162px;top:168px'),arrow=path(b,'M132,352 C142,280 126,190 135,110 M112,138 C122,130 130,120 135,108 C141,120 150,129 161,136');
 const tick=path(c,'M676,178 L712,218 L778,108',11),good=el(c,'dw-nt','I’d meet them','left:500px;top:44px'),und=path(c,'M500,94 C580,86 680,88 752,92');
 const lp=loupe(r,[b]),move=pencil(r),show=(e,t,a,d=.35)=>{const k=seg(t,a,a+d,lin);e.style.transform='rotate(-3deg)';e.style.clipPath=`inset(-10% ${100-k*100}% -20% 0)`;e.style.opacity=k>0?1:0};
 const trip=(t,i,o,rr)=>key(t,[[i,[X0,P[1]+40,8,P[3]]],[i+.8,P.slice(0,2).concat(rr,P[3]),out],[o,P.slice(0,2).concat(rr,P[3])],[o+.7,[-980,P[1]+60,-12,P[3]],inn]]);
 return t=>{const pa=trip(t,0,4.5,-.8),pb=trip(t,4.6,9.2,.7),pc=trip(t,9.3,13.3,-.5);pose(a,pa);pose(b,pb);pose(c,pc);
  strike.k(seg(t,2.6,3.6,lin));show(huh,t,3.8,.4);ring.k(seg(t,7.2,7.75,lin));arrow.k(seg(t,7.85,8.5,lin));show(first,t,8.6);und.k(seg(t,11.9,12.2,lin));show(good,t,11.45);tick.k(seg(t,10.6,11,lin));
  const l=key(t,[[4.9,[1950,1150,14]],[5.6,[1080,400,4]],[6.4,[395,666,-4]],[6.8,[395,666,-4]],[7.3,[1950,1100,14],inn]]);lp(...l);
  const skim=k=>{const n=k*4,row=Math.min(3,n|0),f=n-row;return on(pa,60+f*660,124+row*68)};
  pen(move,t,[[0,.5,rest(1500,1150)],[1,2.4,skim],[2.6,3.6,k=>on(pa,...strike.at(k)),1],[3.8,4.2,k=>on(pa,612+k*140,418+9*Math.sin(k*19)),1],[4.6,5.6,rest(1500,1180)],[7.2,7.75,k=>on(pb,...ring.at(k)),1],[7.85,8.5,k=>on(pb,...arrow.at(k)),1],[8.6,8.95,k=>on(pb,166+k*236,206+7*Math.sin(k*30)),1],[9.5,10,rest(1500,1180)],[10.6,11,k=>on(pc,...tick.at(k)),1],[11.45,11.8,k=>on(pc,504+k*246,82+7*Math.sin(k*30)),1],[11.9,12.2,k=>on(pc,...und.at(k)),1],[13,14,rest(1500,1150)]])}}},

/* ---- 3. planning: out, in order, then what's missing ---- */
plan:{dur:14,still:12.3,beats:[[0,'First, let’s take out what isn’t helping'],[4.5,'Then put the rest in the order investors ask'],[7.7,'And add the slides you’re missing']],make(r){
 const s=.44,at=i=>[265+i%4*357,262+(i/4|0)*330],q=['wall','team','cart','clip','chart','glass'],from=[0,1,2,3,5,6],to=[,6,0,,4,2],mess=[-5,4,-3,6,3,-6];
 const slot=[1,3,5,7].slice(0,0),cs=q.map(n=>slide(r,D[n])),x=[0,3].map(i=>path(cs[i],'M60,50 C250,170 520,290 740,410 M730,40 C520,170 260,290 70,412',16));
 const balls=[0,1].map(()=>prop(r,'ball',170)),holes=[1,3,6].map(i=>{const d=el(r,'','<svg width="360" height="206" viewBox="0 0 360 206" style="overflow:visible"><path d="M6,8 C120,2 240,4 354,6 C358,70 356,140 353,200 C240,204 120,203 7,200 C3,130 4,70 6,8" fill="none" stroke="#e0301e" stroke-width="4" stroke-dasharray="12 11" stroke-linecap="round"/></svg>');return[d,i]});
 const nu=['why','ask','team'].slice(0,2).map(n=>slide(r,D[n])),extra=slide(r,`<h4>What it costs to make</h4><b style="left:40px;top:150px;font-size:150px;letter-spacing:-.06em;line-height:1;color:#f0b800">11¢</b><span style="left:48px;top:330px;font-size:28px">sold for $3</span>`),add=[nu[0],extra,nu[1]],tapes=add.map(()=>el(r,'dw-tape',''));
 const dst={2:0,5:2,4:4,1:5},nos=[0,1,2,3,4,5,6].map(i=>el(r,'dw-no',i+1)),move=pencil(r),end=[1,3,6],out1=[0,3];
 return t=>{const g=seg(t,12.9,13.7),hub=[800,440];
  cs.forEach((c,i)=>{const p=at(from[i]),d=seg(t,.1*i,.6+.1*i,out),cut=out1.indexOf(i);let z=[...mix([800,1200],p,d),mess[i]*d,s,1];
   if(cut>=0){const a=3+cut*.35,k=seg(t,a,a+.35,lin);z=[p[0],p[1],mess[i]+k*70,s*(1-.75*k),k>.8?0:1];if(d<1)z=[...mix([800,1200],p,d),mess[i]*d,s,1]}
   else if(t>4.6){const e=at(dst[i]),a=4.7+[0,.55,0,0,.9,.3][i],k=seg(t,a,a+1),f=mix(p,e,k);z=[f[0],f[1]-90*Math.sin(Math.PI*k),mess[i]*(1-k),s*(1+.12*Math.sin(Math.PI*k)),1]}
   if(g>0&&cut<0)z=[...mix(z.slice(0,2),hub,g),z[2]+(i-3)*3*g,s,1];if(t>13.7)z[1]+=900*seg(t,13.65,14,inn);pose(c,z)});
  x[0].k(seg(t,1.4,1.9,lin));x[1].k(seg(t,2.2,2.7,lin));
  balls.forEach((b,n)=>{const p=at(from[out1[n]]),a=3.2+n*.35,k=seg(t,a+.25,a+1.15,lin);pose(b,[p[0]+k*(n?700:1500),p[1]-520*Math.sin(Math.PI*k*.8)+k*k*(n?100:200)-k*420,k*620,t<a?0:seg(t,a,a+.2,back)*(1+k*.5),t<a||k>=1?0:1])});
  holes.forEach(([d,i],n)=>pose(d,[...at(i),0,1,seg(t,7.5+n*.15,7.8+n*.15)*(1-seg(t,8.7+n*.55,8.8+n*.55))]));
  add.forEach((c,n)=>{const p=at(end[n]),a=8.2+n*.55,k=seg(t,a,a+.55,out);let z=[p[0],p[1]-(1-k)*200,(1-k)*14+[-1.2,1,-.8][n],s*(1+(1-k)*.7),C((t-a)*8)];if(g>0)z=[...mix(z.slice(0,2),hub,g),z[2]+n*4*g,s,1];if(t>13.7)z[1]+=900*seg(t,13.65,14,inn);pose(c,z);
   const tk=seg(t,a+.55,a+.75,out);pose(tapes[n],[p[0],p[1]-110,[-3,2,-2][n],1.5-.5*tk,g>0?0:tk])});
  nos.forEach((n,i)=>{const p=at(i);pose(n,[p[0]-166,p[1]+132,0,seg(t,10.38+i*.22,10.6+i*.22,back),t>10.38+i*.22?1-seg(t,12.6,12.9):0])});
  const w=(i,k,h)=>{const p=[...at(from[i]),mess[i],s];return on(p,...h.at(k))};
  pen(move,t,[[0,.5,rest(1400,1180)],[1.4,1.9,k=>w(0,k,x[0]),1],[2.2,2.7,k=>w(3,k,x[1]),1],[3.5,9.9,rest(1400,1250)],...nos.map((_,i)=>[10.3+i*.22,10.42+i*.22,rest(at(i)[0]-158,at(i)[1]+140)]),[12,14,rest(1500,1250)]])}}},

/* ---- 4. one slide, repainted ---- */
styles:{dur:14.5,still:12.9,beats:[[0,'Let’s try your slide in new colors'],[3.2,'Then in new type'],[5.7,'With new pictures'],[8.2,'And in a whole new layout'],[10.9,'You pick the one you like']],make(r){
 const cart=im('cart','right:0;top:0;width:410px;height:450px'),gl=(st)=>im('glass',st+';width:auto'),T='Lemonade that finds you',ser="font-family:'Instrument Serif',Georgia,serif;font-weight:400;letter-spacing:-.025em",P=[800,440,0,1.4];
 const looks=[`${cart}<h4 style="width:310px;top:130px;font-size:50px">${T}</h4>`,
  `<i style="inset:0;background:#ffd21f;border-radius:0"></i>${cart}<h4 style="width:310px;top:130px;font-size:50px">${T}</h4>`,
  `<i style="inset:0;background:#ffd21f;border-radius:0"></i>${cart}<h4 style="width:360px;top:88px;font-size:84px;line-height:.92;${ser}">${T}</h4>`,
  `<i style="inset:0;background:#ffd21f;border-radius:0"></i><i style="right:0;top:0;width:370px;height:450px;background:#e0492f;border-radius:0"></i>${gl('right:72px;top:34px;height:390px')}<h4 style="width:330px;top:88px;font-size:84px;line-height:.92;${ser}">${T}</h4>`,
  `<i style="inset:0;background:#14352a;border-radius:0"></i><h4 style="left:44px;top:66px;font-size:176px;line-height:.92;color:#ffd21f;white-space:nowrap;${ser}">Lemonade</h4><h4 style="left:52px;top:262px;font-size:104px;line-height:1;color:#ffd21f;white-space:nowrap;${ser}">that finds you</h4>${gl('left:606px;top:120px;height:300px')}`];
 const base=el(r,'dw-s','');const ly=looks.map(h=>el(base,'',h,'position:absolute;inset:0;overflow:hidden;background:#fff'));ly.forEach(l=>[...l.children].forEach(c=>c.style.position='absolute'));
 const ring=path({querySelector:()=>{let s=r.querySelector('.dw-top');if(!s){s=document.createElementNS('http://www.w3.org/2000/svg','svg');s.setAttribute('class','dw-ink dw-top');s.setAttribute('viewBox','0 0 1600 900');s.style.cssText='position:absolute;width:1600px;height:900px';r.appendChild(s)}return s}},'M880,268 C680,246 506,290 506,440 C506,606 680,628 812,624 C990,618 1096,584 1094,430 C1092,296 960,254 770,274',10);
 const ro=prop(r,'roller',690),tint=document.createElement('div');tint.style.cssText=`position:absolute;inset:0;clip-path:inset(8.6% 78.6% 0 0);mix-blend-mode:multiply;-webkit-mask:url("${src('roller')}") 0 0/100% 100%;mask:url("${src('roller')}") 0 0/100% 100%`;ro.appendChild(tint);
 const move=pencil(r),go=[1,3.5,6,8.5],dr=1.5,col=[[255,210,31],[255,210,31],[224,73,47],[34,84,66]],two=[2,3].map(i=>{const d=el(r,'dw-s','');const l=el(d,'',looks[i],'position:absolute;inset:0;overflow:hidden;background:#fff');[...l.children].forEach(c=>c.style.position='absolute');return d});
 return t=>{const p=key(t,[[0,[800,1400,3,1.4]],[.8,P,out],[10.5,P],[11.2,[800,445,0,.6]],[13.6,[800,445,0,.6]],[14.5,[800,-400,-3,.6],inn]]);pose(base,p);two.forEach((d,i)=>{const x=i?1330:270,a=10.8+i*.15;pose(d,key(t,[[a,[x,1300,i?8:-8,.6]],[a+.6,[x,445,0,.6],out],[13.6,[x,445,0,.6]],[14.5,[x,-400,i?3:-3,.6],inn]]))});
  const L=240,R=1360;let x=1900,c=col[0],fl=1;ly.forEach((l,i)=>{if(i){const k=seg(t,go[i-1],go[i-1]+dr),ltr=i%2===1,f=ltr?C(k*1.16-.08):C(k*1.16-.08);l.style.clipPath=ltr?`inset(0 ${100-f*100}% 0 0)`:`inset(0 0 0 ${100-f*100}%)`}});
  for(let i=0;i<4;i++){const a=go[i],ltr=i%2===0,s0=ltr?L-90:R+90,s1=ltr?R+90:L-90;if(t>=a-.5){const k=seg(t,a,a+dr);x=s0+(s1-s0)*k;c=i?mix(col[i-1],col[i],seg(t,a-.5,a-.1)):col[0]}if(i&&t>=a-.4)fl=Math.cos(Math.PI*(ltr?1-seg(t,a-.4,a-.02):seg(t,a-.4,a-.02)))}
  if(t<go[0])x=mix([-900],[L-90],seg(t,.2,go[0],out))[0];if(t>go[3]+dr)x=mix([L-90],[-1000],seg(t,go[3]+dr,go[3]+dr+.6,inn))[0];
  tint.style.background=`rgb(${c})`;ro.style.transformOrigin='10.8% 50%';ro.style.transform=`translate(${x-.108*690}px,${72}px) rotate(${.6*Math.sin(t*9)}deg) scaleX(${fl})`;
  ring.k(seg(t,12,12.7,lin));ring.p.style.opacity=t>12?1-seg(t,13.4,13.6):0;pen(move,t,[[0,10.8,rest(1300,1250)],[12,12.7,k=>ring.at(k),1],[13.2,14.5,rest(1500,1300)]])}}},

/* ---- 5. building: cut, stick, draw ---- */
building:{dur:15.2,still:6.5,beats:[[0,'Let’s cut your pictures to fit'],[3.6,'Put the words on'],[7.6,'Draw the charts from your numbers'],[13.2,'One slide at a time, until it’s a deck']],make(r){
 const pile=[0,1].map(i=>slide(r,i?D.why:D.team)),P=[900,450,0,1.3],a=slide(r,'<i style="right:0;top:0;width:430px;height:450px;background:#eceef0;border-radius:0"></i>'),b=slide(r,'');
 const pic=el(r,'',`<div style="position:relative;width:559px;height:585px;overflow:hidden">${im('cart','width:100%;height:100%;object-fit:cover;display:block')}</div>`),edge=el(r,'',`<div style="width:111px;height:585px;overflow:hidden">${im('cart','width:780px;max-width:none;height:585px;display:block')}</div>`),
  words=['Lemonade','that','finds you'].map(w=>el(r,'',`<b style="display:block;font-size:80px;line-height:1.08;letter-spacing:-.045em;color:#16181b;white-space:nowrap">${w}</b>`)),head=el(r,'','<b style="display:block;font-size:66px;letter-spacing:-.04em;color:#16181b;white-space:nowrap">41 stands, up from 3</b>'),
  tp=[0,1].map(()=>el(r,'dw-tape','')),roll=prop(r,'tape',210);
 const ax=path(b,'M60,400 C280,398 520,401 752,399',4),ln=path(b,'M70,386 C200,378 290,366 380,330 C500,282 600,220 736,130',9),dot=el(b,'','',"left:722px;top:116px;width:28px;height:28px;border-radius:50%;background:#f0b800"),lab=el(b,'dw-nt','41','left:640px;top:84px;color:#16181b;font-size:56px');
 r.append(b,head);const sc=prop(r,'scissors',320),move=pencil(r);
 const gone=(t,o,n)=>key(t,[[o,P],[o+.9,[190,272+n*70,[-5,4][n],.4]]]);
 return t=>{const bye=1000*seg(t,14.5,15.2,inn);pile.forEach((s,i)=>pose(s,[190,[152,208][i]+(1-seg(t,0,.7,out))*-500-bye,[3,-4][i],.4]));
  const pa=t<7?key(t,[[0,[X0,480,6,1.3]],[.8,P,out]]):gone(t,7,0),pb=t<13.2?key(t,[[7.4,[X0,480,6,1.3]],[8.2,P,out]]):gone(t,13.2,1);pa[1]-=bye;pb[1]-=bye;pose(a,pa);pose(b,pb);
  const rel=(p,dx,dy,rr=0)=>[...on(p,400+dx,225+dy),p[2]+rr,p[3]/1.3,1];
  // picture: arrives too wide, gets trimmed, lands
  const home=rel(pa,185,0),arr=key(t,[[.5,[470,-500,-8,.92,1]],[1.2,[480,440,-3,.92,1],out],[2.9,[480,440,-3,.92,1]],[3.6,home,back]]);pose(pic,t<3.6?arr:home);
  pic.firstChild.style.clipPath='';const cutK=seg(t,1.6,2.7,lin),e0=[480-.92*334,440+18,-3,.92,1];pose(edge,t<2.7?[e0[0],e0[1]+(t<1.2?arr[1]-440:0),-3,.92,t<.5?0:1]:key(t,[[2.7,e0],[3.4,[-200,1150,-60,.92,1],inn]]));
  const sx=480-.92*280,q=key(t,[[1,[150,1250,90]],[1.6,[sx+14,840,90]],[2.7,[sx-14,250,90]],[3.3,[200,-400,70],inn]]);sc.style.transform=`translate(${q[0]}px,${q[1]}px) translate(-50%,-50%) rotate(${q[2]}deg) scaleY(${t>1.6&&t<2.7?.55+.45*Math.abs(Math.cos(t*11)):1})`;
  // tape
  const T=[[on(pa,382,14),-38],[on(pa,786,16),38]];tp.forEach((e,i)=>{const k=seg(t,3.9+i*.45,4.1+i*.45,out);pose(e,[...T[i][0],T[i][1]+pa[2],(1.5-.5*k)*pa[3]/1.3,k])});
  const tr=key(t,[[3.3,[1900,60,0]],[3.9,[on(pa,382,14)[0]+60,90,-320]],[4.35,[on(pa,786,16)[0]+30,90,0]],[5,[1950,60,300],inn]]);pose(roll,[tr[0],tr[1],tr[2],1]);
  words.forEach((w,i)=>{const h=rel(pa,0,0),k=seg(t,4.9+i*.32,5.3+i*.32,out),o=on(pa,44,[128,196,264][i]);w.style.transformOrigin='0 50%';w.style.transform=`translate(${o[0]}px,${o[1]-(1-k)*160}px) translate(0,-50%) rotate(${pa[2]+(1-k)*-9}deg) scale(${(1+(1-k)*.5)*pa[3]/1.3*.83})`;w.style.opacity=C((t-4.9-i*.32)*8)});
  // chart
  ax.k(seg(t,8.6,9.1,lin));ln.k(seg(t,9.5,11,lin));const dk=seg(t,11,11.3,back);dot.style.transform=`scale(${dk})`;lab.style.transform=`scale(${seg(t,11.2,11.5,back)})`;lab.style.opacity=t>11.2?1:0;
  const hk=seg(t,11.8,12.3,out),ho=on(pb,44,62);head.style.transformOrigin='0 50%';head.style.transform=`translate(${ho[0]}px,${ho[1]-(1-hk)*180}px) translate(0,-50%) rotate(${pb[2]+(1-hk)*-7}deg) scale(${(1+(1-hk)*.4)*pb[3]/1.3})`;head.style.opacity=C((t-11.8)*8);
  pen(move,t,[[0,7.8,rest(1500,1250)],[8.6,9.1,k=>on(pb,...ax.at(k)),1],[9.5,11,k=>on(pb,...ln.at(k)),1],[12,15.2,rest(1550,1250)]])}}},

/* ---- 6. checking its own slides ---- */
checking:{dur:12,still:3.3,beats:[[0,'Now the red pen goes over our own slides'],[4,'We fix whatever it finds'],[8.6,'Then it’s yours']],make(r){
 const P=[800,440,0,1.45],s=slide(r,`<h4 style="top:100px;font-size:58px;line-height:1.08;width:340px">Lemonade <span class="bad">taht</span><span class="ok" style="display:none">that</span><br>finds you</h4><div class="ph" style="right:0;top:0;width:390px;height:450px">${im('cart','width:100%;height:100%')}</div>`);
 const ph=s.querySelector('.ph'),bad=s.querySelector('.bad'),ok=s.querySelector('.ok'),x=path(s,'M44,196 C70,190 110,204 152,190 M48,206 C80,198 120,210 150,200',7),ring=path(s,'M640,16 C500,-6 396,60 398,220 C400,420 500,446 610,440 C760,432 790,330 786,210 C782,70 700,10 590,24',7),tick=path(s,'M56,366 L92,404 L166,316',13);
 const lp=loupe(r,[s]),move=pencil(r);
 return t=>{const p=key(t,[[0,[X0,480,7,1.45]],[.8,P,out],[11,P],[12,[-980,480,-10,1.45],inn]]);pose(s,p);const f=t>5;bad.style.display=f?'none':'';ok.style.display=f?'':'none';ok.style.transform=`scale(${seg(t,5,5.4,back)})`;ok.style.display=f?'inline-block':'none';
  const st=seg(t,7.2,7.8,back);ph.style.transform=`rotate(${5*(1-st)}deg) translate(${-14*(1-st)}px,${10*(1-st)}px)`;
  x.k(seg(t,4.2,4.6,lin));x.p.style.opacity=t>4.2&&t<5.1?1:0;ring.k(seg(t,5.9,6.7,lin));ring.p.style.opacity=t>5.9?1-seg(t,7.3,7.7):0;tick.k(seg(t,8.8,9.3,lin));
  lp(...key(t,[[.6,[1950,1100,14]],[1.5,[1130,300,4]],[2.5,[960,600,2]],[3.3,[370,400,-5]],[3.8,[370,400,-5]],[4.5,[-500,1200,-14],inn]]),0);
  pen(move,t,[[0,3.5,rest(1500,1200)],[4.2,4.6,k=>on(p,...x.at(k)),1],[5,5.3,rest(640,760)],[5.9,6.7,k=>on(p,...ring.at(k)),1],[7.1,7.9,rest(1380,760)],[8.8,9.3,k=>on(p,...tick.at(k)),1],[10.2,12,rest(1500,1250)]])}}},

/* ==== more scenes, so a long wait never shows the same one twice in a row ==== */

/* ---- reading: can it be read from across the room? ---- */
squint:{dur:13,still:8.6,beats:[[0,'Let’s step back and squint at every slide'],[3,'If it turns into mush, nobody will remember it'],[6.9,'One big idea still comes through']],make(r){
 const P=[800,430,0,1.45],F=[800,400,0,.62],a=slide(r,D.wall),b=slide(r,D.why),o=over(r),x=path(o,'M560,270 C720,350 880,450 1040,540 M1040,262 C900,350 720,440 562,546',12),tk=path(o,'M1100,400 L1150,456 L1250,318',15),n1=el(r,'dw-nt','what was that?','left:630px;top:630px;font-size:54px'),n2=el(r,'dw-nt','got it','left:1106px;top:490px;font-size:54px'),move=pencil(r);
 const go=(s,t,i,f,bk,e)=>{const q=key(t,[[i,[X0,470,7,1.45]],[i+.8,P,out],[f,P],[f+.9,F],[bk,F],[bk+.7,bk+.7<e?P:F],[e,bk+.7<e?P:F],[e+.7,[-980,470,-10,bk+.7<e?1.45:.62],inn]]);pose(s,q);s.style.filter=`blur(${6*seg(t,f,f+.9)*(1-seg(t,bk,bk+.6))}px)`};
 return t=>{go(a,t,0,1.4,99,5.7);go(b,t,5.9,7.1,10.4,12.2);x.k(seg(t,3,3.7,lin));const g=-1800*seg(t,5.7,6.3,inn);x.p.style.transform=`translate(${g}px,0)`;wr(n1,t,3.95,.5,g);tk.k(seg(t,8.5,8.9,lin));tk.p.style.opacity=t>8.5?1-seg(t,10.2,10.4):0;wr(n2,t,9.1,.35);n2.style.opacity=t>9.1?1-seg(t,10.2,10.4):0;
  pen(move,t,[[0,2.3,rest(1500,1200)],[3,3.7,k=>x.at(k),1],[3.95,4.45,k=>[640+k*350,674+8*Math.sin(k*30)],1],[5.4,7.6,rest(1500,1200)],[8.5,8.9,k=>tk.at(k),1],[9.1,9.45,k=>[1112+k*130,534+7*Math.sin(k*20)],1],[10.3,13,rest(1500,1250)]])}}},

/* ---- reading: how long does each slide take? ---- */
timer:{dur:14.5,still:10.6,beats:[[0,'An investor gives each slide a few seconds'],[3.4,'So let’s time them'],[7.2,'Too slow to get? Let’s rewrite it']],make(r){
 const P=[590,440,0,1.22],ss=['cart','chart','wall'].map(n=>slide(r,D[n])),T=[[0,3.4],[3.5,6.9],[7,13.4]],w=prop(r,'watch',440),hand=document.createElement('div');hand.style.cssText='position:absolute;left:50%;top:'+WY*100+'%;width:8px;height:118px;margin:-104px 0 0 -4px;border-radius:4px;background:#16181b;transform-origin:50% 104px';w.appendChild(hand);const hub=document.createElement('div');hub.style.cssText=`position:absolute;left:50%;top:${WY*100}%;width:24px;height:24px;margin:-12px;border-radius:50%;background:#16181b`;w.appendChild(hub);
 const o=over(r),tk=[0,1].map(()=>path(o,'M1120,742 L1160,786 L1240,680',14)),ring=path(ss[2],'M404,96 C180,90 34,120 32,256 C30,400 200,432 410,430 C640,428 772,390 770,254 C768,120 600,84 360,102',8),sec=['2 sec','3 sec','still reading…'].map((x,i)=>el(r,'dw-nt',x,`left:${i>1?1076:1262}px;top:${i>1?700:696}px;font-size:${i>1?58:54}px`)),move=pencil(r);
 return t=>{ss.forEach((s,i)=>pose(s,key(t,[[T[i][0],[X0,470,7,1.22]],[T[i][0]+.7,P,out],[T[i][1],P],[T[i][1]+.65,[-900,470,-10,1.22],inn]])));
  const i=t<3.5?0:t<7?1:2,a=T[i][0]+.8,stop=[1.1,1.5,4.2][i],e=C(t-a,0,stop),turn=e*[150,120,260][i],zero=seg(t,T[i][1]-.1,T[i][1]+.5);hand.style.transform=`rotate(${turn*(i<2?1-zero:1)}deg)`;hand.style.background=hub.style.background=i===2&&t>9?'#e0301e':'#16181b';
  const sh=i===2&&t>9.6&&t<12?5*Math.sin(t*46):0,q=key(t,[[0,[1330,-400,0]],[.7,[1330,370,0],back],[13.4,[1330,370,0]],[14.1,[1330,-400,0],inn]]);pose(w,[q[0],q[1],sh,1]);
  tk.forEach((k,n)=>{const b=T[n][0]+2.05+n*.35;k.k(seg(t,b,b+.35,lin));k.p.style.opacity=t>b?1-seg(t,T[n][1]-.05,T[n][1]+.15):0;wr(sec[n],t,b+.45,.3);sec[n].style.opacity=t>b+.45?1-seg(t,T[n][1]-.05,T[n][1]+.15):0});
  wr(sec[2],t,9.5,.6);sec[2].style.opacity=t>9.5?1-seg(t,13.1,13.4):0;ring.k(seg(t,10.7,11.6,lin));
  const tick=n=>{const b=T[n][0]+2.05+n*.35;return[[b,b+.35,k=>tk[n].at(k),1],[b+.45,b+.75,k=>[1270+k*140,738+7*Math.sin(k*22)],1]]};
  pen(move,t,[[0,1.4,rest(1500,1200)],...tick(0),[3.9,4.8,rest(1500,1200)],...tick(1),[7.6,8.8,rest(1500,1200)],[9.5,10.1,k=>[1086+k*380,748+8*Math.sin(k*34)],1],[10.7,11.6,k=>on(P,...ring.at(k)),1],[12.6,14.5,rest(1500,1250)]])}}},

/* ---- reading: do the numbers agree with each other? ---- */
numbers:{dur:13.5,still:9.6,beats:[[0,'Let’s check your numbers against each other'],[4.6,'41 here, 38 there. An investor will catch that'],[8.4,'So we’ll ask you which one is right']],make(r){
 const L=[412,490,-1.5,.94],R=[1190,490,1.2,.94],a=slide(r,D.chart),b=slide(r,`<h4>38 stands and counting</h4>${bars(330,6,46,140,34,14)}${im('cart','right:40px;top:130px;width:330px;height:270px')}`);
 const c='M110,40 C92,18 40,20 32,54 C26,92 60,102 84,98 C116,92 122,56 96,28',ra=path(a,c,7),rb=path(b,c,7),o=over(r),ln=path(o,'M112,262 C220,90 720,80 862,252',6),q=el(r,'dw-nt','which one?','left:392px;top:30px;font-size:64px;padding:0 16px'),lp=loupe(r,[a,b]),move=pencil(r);
 return t=>{const g=seg(t,12.6,13.3,inn),pa=key(t,[[0,[L[0]-1300,...L.slice(1)]],[.8,L,out]]),pb=key(t,[[.2,[R[0]+1300,...R.slice(1)]],[1,R,out]]);pa[1]+=g*1000;pb[1]+=g*1000;pose(a,pa);pose(b,pb);
  const A=on(L,74,60),Z=on(R,74,60);lp(...key(t,[[.9,[700,1200,10]],[1.7,[A[0]+120,A[1]+20,0]],[2.5,[A[0]+20,A[1],0]],[3.1,[A[0]+20,A[1],0]],[3.9,[Z[0]+30,Z[1],0]],[4.6,[Z[0]+30,Z[1],0]],[5.3,[1500,1250,10],inn]]));
  ra.k(seg(t,5.6,6.1,lin));rb.k(seg(t,6.5,7,lin));ln.k(seg(t,7.3,8,lin));ln.p.style.opacity=t>7.3?1-seg(t,12.4,12.6):0;wr(q,t,8.5,.5);q.style.opacity=t>8.5?1-seg(t,12.4,12.6):0;
  pen(move,t,[[0,4.8,rest(1500,1250)],[5.6,6.1,k=>on(L,...ra.at(k)),1],[6.5,7,k=>on(R,...rb.at(k)),1],[7.3,8,k=>ln.at(1-k),1],[8.5,9,k=>[410+k*300,80+9*Math.sin(k*28)],1],[10.6,13.5,rest(1500,1250)]])}}},

/* ---- plan: the titles alone should tell the story ---- */
titles:{dur:14.5,still:11.8,beats:[[0,'Let’s read only your titles, top to bottom'],[5.2,'They should tell the whole story on their own'],[7.4,'This one says nothing, so let’s rewrite it']],make(r){
 const N=['why','cart','buried','team','ask'],X=['Nobody walks to a lemonade stand','So our stand comes to you','Our growth journey','Two founders who ran all 41','We’re raising 200 lemons'],Y=i=>122+i*164,s=.31;
 const ss=N.map(n=>slide(r,D[n])),nu=slide(r,D.chart),tx=X.map(x=>el(r,'',`<b style="display:block;font-size:62px;letter-spacing:-.035em;line-height:1.1;white-space:nowrap;color:var(--ink,#16181b)">${x}</b>`)),done=el(r,'','<b style="display:block;font-size:62px;letter-spacing:-.035em;line-height:1.1;white-space:nowrap;color:var(--ink,#16181b)">41 stands, up from 3</b>');
 const o=over(r),st=path(o,`M420,${Y(2)+8} C560,${Y(2)-14} 760,${Y(2)+20} 986,${Y(2)-4}`,11),hw=el(r,'dw-nt','41 stands, up from 3',`left:1010px;top:${Y(2)-38}px;font-size:52px`),move=pencil(r),put=(e,x,y,k=1,o=1)=>{e.style.transform=`translate(${x}px,${y}px) translate(0,-50%)`;e.style.clipPath=`inset(-20% ${100-k*100}% -20% 0)`;e.style.opacity=o};
 return t=>{const g=-1700*seg(t,13.5,14.4,inn);ss.forEach((e,i)=>{const p=key(t,[[i*.12,[270,1300,10,s]],[.7+i*.12,[270,Y(i),[-1.5,1,-1,1.4,-.8][i],s],out]]);p[0]+=g;const f=i===2?seg(t,11.2,11.8):0;pose(e,[...p,1-f])});pose(nu,[270+g,Y(2)-120*(1-seg(t,11.2,11.8,out)),-1+8*(1-seg(t,11.2,11.8,out)),s,seg(t,11.2,11.4)]);
  tx.forEach((e,i)=>put(e,430+g,Y(i),seg(t,1.3+i*.75,1.85+i*.75,lin),i===2?1-seg(t,10.6,10.9):1));put(done,430+g,Y(2),1,seg(t,10.9,11.2));
  st.k(seg(t,7.6,8.1,lin));st.p.style.opacity=t>7.6?1-seg(t,10.6,10.9):0;wr(hw,t,8.6,1.2);hw.style.opacity=t>8.6?1-seg(t,10.6,10.9):0;
  pen(move,t,[[0,.8,rest(1500,1250)],...X.map((_,i)=>[1.3+i*.75,1.85+i*.75,k=>[440+k*[860,660,500,700,620][i],Y(i)+34]]),[5.7,6.8,rest(1400,1000)],[7.6,8.1,k=>st.at(k),1],[8.6,9.8,k=>[1020+k*500,Y(2)+8+10*Math.sin(k*46)],1],[10.8,14.5,rest(1500,1250)]])}}},

/* ---- plan: every question an investor has needs a slide ---- */
sticky:{dur:15,still:13.2,beats:[[0,'Let’s write down what an investor will ask'],[5.2,'And match each question to a slide that answers it'],[9.4,'No answer? That’s a slide you’re missing']],make(r){
 const s=.42,sx=i=>265+i*357,Q=['Who has this<br>problem?','Is it<br>growing?','Why you<br>two?','Do you make<br>money?'],ord=[1,3,0,2],cs=['why','chart','team'].map(n=>slide(r,D[n])),hole=el(r,'','<svg width="360" height="206" viewBox="0 0 360 206" style="overflow:visible"><path d="M6,8 C120,2 240,4 354,6 C358,70 356,140 353,200 C240,204 120,203 7,200 C3,130 4,70 6,8" fill="none" stroke="#e0301e" stroke-width="4" stroke-dasharray="12 11" stroke-linecap="round"/></svg>'),
  nu=slide(r,`<h4>We make money on every glass</h4><b style="left:40px;top:150px;font-size:150px;letter-spacing:-.06em;line-height:1;color:#f0b800">$2.89</b><span style="left:48px;top:330px;font-size:28px">sold for $3, costs 11¢ to make</span>`);
 const ns=ord.map(q=>{const d=el(r,'','',`width:250px;height:236px;background:linear-gradient(168deg,#ffe36b,#ffd630);box-shadow:0 2px 3px rgba(0,0,0,.14),0 14px 20px -8px rgba(8,10,12,.34);border-radius:2px 2px 26px 2px/2px 2px 10px 2px`);const b=el(d,'dw-nt',Q[q],'position:absolute;left:20px;top:52px;font-size:36px;line-height:1.15;color:#16181b');return{d,b,q}}),tp=el(r,'dw-tape',''),move=pencil(r);
 return t=>{const bye=1100*seg(t,14.2,14.9,inn);cs.forEach((c,i)=>pose(c,[...key(t,[[i*.1,[sx(i),1300,9,s]],[.7+i*.1,[sx(i),650,[-1.5,1,-1][i],s],out]])].map((v,j)=>j===1?v+bye:v)));pose(hole,[sx(3),650+bye,0,1,seg(t,.8,1.2)*(1-seg(t,12,12.2))]);
  ns.forEach(({d,b,q},i)=>{const a=1+i*.95,h=[sx(i),236,[-3,2,-2,3][i],1],to=[sx(q)+104,506,[5,-4,6,3][q],.62],g=[5.4,0,6.4,7.4][ord.indexOf(q)]||0,b0=q===3?9.6:5.4+[0,1.1,2.2][q],z=key(t,[[a,[h[0],-260,12,1]],[a+.35,h,out],[b0,h],[b0+.75,q===3?[sx(3)+104,506,4,.62]:to]]);z[1]+=bye;if(t>b0&&t<b0+.75)z[1]-=70*Math.sin(Math.PI*seg(t,b0,b0+.75));pose(d,z);wr(b,t,a+.4,.5,0,0)});
  const k=seg(t,11.4,12,out);pose(nu,[sx(3),650-(1-k)*260+bye,(1-k)*12+1,s*(1+(1-k)*.7),C((t-11.4)*8)]);pose(tp,[sx(3)-70,558+bye,-4,1.5-.5*seg(t,12.1,12.3,out),seg(t,12.1,12.2)]);
  pen(move,t,[[0,1,rest(1500,1250)],...ns.map((_,i)=>[1.4+i*.95,1.9+i*.95,k=>[sx(i)-96+(k*2%1)*180,206+(k*2|0)*42+6*Math.sin(k*50)],1]),[5.2,15,rest(1500,1250)]])}}},

/* ---- plan: two thin slides become one good one ---- */
merge:{dur:13,still:10.2,beats:[[0,'These two slides say half a thing each'],[3,'Let’s cut out the good half of both'],[7.2,'And put them together']],make(r){
 const gl=`<i style="inset:0;background:#fff;border-radius:0"></i><i style="right:0;top:0;width:400px;height:450px;background:#ffd21f;border-radius:0"></i>${bars(300,7,46,60,48,16)}${im('glass','right:106px;top:38px;height:376px;width:auto')}`,ti=`<h4 style="width:340px;top:112px;font-size:58px">Lemonade that finds you</h4><i style="left:420px;top:60px;width:330px;height:330px;background:#e4e7e9"></i><span style="left:505px;top:210px;font-size:24px;color:#4a5158">photo to come</span>`;
 const half=(h,right)=>{const w=el(r,'dw-pr','','width:400px;height:450px'),c=el(w,'','',`position:absolute;inset:0;overflow:hidden;background:#fff`),s=el(c,'dw-s',h,`position:absolute;left:${right?-400:0}px;top:0;box-shadow:none;border-radius:0`);return w};
 const A=[half(ti,0),half(ti,1)],Z=[half(gl,0),half(gl,1)],tp=[0,1].map(()=>el(r,'dw-tape','')),sc=prop(r,'scissors',310),S=.92,seam=(e,k)=>e.style.clipPath=k?'inset(-50px -50px -50px 0)':'',ax=412,zx=1188,o=over(r),tk=path(o,'M1150,640 L1206,700 L1330,540',16),move=pencil(r);
 return t=>{const off=1000*seg(t,12.2,12.9,inn),lift=seg(t,7.2,8.2),join=(x,d)=>key(t,[[7.2,[x,440,0,S]],[8.2,[800+d*200*1.3,440,0,1.3],back]]);
  const inA=1200*(1-seg(t,0,.8,out)),inZ=1200*(1-seg(t,.25,1.05,out)),fall=(a,x,d)=>key(t,[[a,[x,440,0,S]],[a+1,[x+d*160,1300,d*38,S],inn]]);
  seam(A[1],t<4.6);seam(Z[1],t<6.2);const ka=join(ax-200*S,-1),kz=join(zx+200*S,1);pose(A[0],[ka[0]-inA,ka[1]-off,ka[2],ka[3]]);pose(Z[1],[kz[0]+inZ,kz[1]-off,kz[2],kz[3]]);const da=fall(4.7,ax+200*S,1),dz=fall(6.3,zx-200*S,-1);pose(A[1],[da[0]-inA,da[1],da[2],S,t>5.8?0:1]);pose(Z[0],[dz[0]+inZ,dz[1],dz[2],S,t>7.4?0:1]);
  const q=key(t,[[2.4,[ax,1250,90]],[3.2,[ax,820,90]],[4.6,[ax,130,90]],[5,[zx,130,90]],[5.01,[zx,130,-90]],[5.1,[zx,60,-90]],[6.2,[zx,760,-90]],[6.9,[zx+100,1250,-90],inn]]),cut=t>3.2&&t<4.6||t>5.1&&t<6.2;sc.style.transform=`translate(${q[0]}px,${q[1]}px) translate(-50%,-50%) rotate(${q[2]}deg) scaleY(${cut?.55+.45*Math.abs(Math.cos(t*10)):1})`;
  tp.forEach((e,i)=>{const k=seg(t,8.5+i*.4,8.7+i*.4,out);pose(e,[800,(i?690:190)-off,[-4,3][i],1.6-.5*k,k])});tk.k(seg(t,9.8,10.3,lin));tk.p.style.transform=`translate(0,${-off}px)`;
  pen(move,t,[[0,9,rest(1500,1250)],[9.8,10.3,k=>tk.at(k),1],[11.2,13,rest(1500,1250)]])}}},

/* ---- styles: which of your colors can be read ---- */
swatches:{dur:14.5,still:10.8,beats:[[0,'Let’s pull the colors out of your logo'],[3.6,'And try your words on each one'],[6.6,'If it’s hard to read, it’s out'],[10.6,'These are the ones that work']],make(r){
 const V=[['#ffd21f','#16181b',1],['#ffffff','#ffe274',0],['#14352a','#ffd21f',1],['#9fd0ee','#c9e6f6',0]],X=i=>262+i*359,logo=el(r,'',`<b style="display:block;font-size:74px;letter-spacing:-.045em;line-height:1;white-space:nowrap;background:#ffd21f;color:#16181b;padding:16px 30px 20px;box-shadow:0 3px 9px rgba(0,0,0,.2)">Squeeze</b>`);
 const cs=V.map(([g,c])=>el(r,'',`<b style="position:absolute;left:26px;top:34px;font-size:52px;line-height:1.02;letter-spacing:-.04em;color:${c}">Lemonade<br>that finds<br>you</b><i style="position:absolute;left:26px;right:26px;bottom:34px;height:12px;border-radius:3px;background:${c}"></i><i style="position:absolute;left:26px;right:90px;bottom:60px;height:12px;border-radius:3px;background:${c}"></i>`,`width:318px;height:420px;background:${g};border-radius:5px;box-shadow:0 2px 4px rgba(8,10,12,.2),0 16px 26px -10px rgba(8,10,12,.34)`));
 const o=over(r),bad=[1,3].map(i=>path(o,`M${X(i)-130},380 C${X(i)-40},470 ${X(i)+50},580 ${X(i)+130},700 M${X(i)+126},372 C${X(i)+40},480 ${X(i)-50},590 ${X(i)-128},706`,13)),balls=bad.map(()=>prop(r,'ball',250)),move=pencil(r);
 return t=>{const g=seg(t,13.6,14.3,inn);pose(logo,key(t,[[0,[800,-200,-4,1.5]],[.7,[800,300,-3,1.5],back],[2.4,[800,300,-3,1.5]],[3.2,[800,130,-3,.95]],[13.6,[800,130,-3,.95]],[14.2,[800,-200,-3,.95],inn]]));
  cs.forEach((c,i)=>{const a=1.2+i*.28,words=c.firstChild,bi=[1,3].indexOf(i),cr=bi<0?0:seg(t,9+bi*.45,9.4+bi*.45),to=i===0?560:i===2?1040:X(i),z=key(t,[[a,[800,300,0,.1,0]],[a+.05,[800,300,0,.15,1]],[a+.9,[X(i),545,[-2,1.5,-1.5,2][i],1,1],back],[10.4,[X(i),545,[-2,1.5,-1.5,2][i],1,1]],[11.2,[to,520,[-2,0,2][i]||0,1.16,1]]]);if(bi>=0){z[2]+=cr*80;z[3]*=1-.6*cr;z[4]=cr>.8?0:z[4]}z[1]+=g*900;pose(c,z);const w=seg(t,3.7+i*.45,4.1+i*.45);[...c.children].forEach(e=>e.style.opacity=w)});
  bad.forEach((b,n)=>{const a=7+n*.8;b.k(seg(t,a,a+.55,lin));b.p.style.opacity=t>a?1-seg(t,9+n*.45,9.2+n*.45):0;const k=seg(t,9.35+n*.45,10.35+n*.45,lin),x=X([1,3][n]);pose(balls[n],[x+k*300,545-420*Math.sin(Math.PI*k*.7)+k*k*900,k*500,1,t>9.3+n*.45&&k<1?1:0])});
  pen(move,t,[[0,6.2,rest(1500,1250)],[7,7.55,k=>bad[0].at(k),1],[7.8,8.35,k=>bad[1].at(k),1],[9,14.5,rest(1500,1250)]])}}},

/* ---- styles: the same words in five voices ---- */
type:{dur:14,still:10.9,beats:[[0,'The same words, set in different type'],[7,'Shrink them to see which still read'],[10,'And keep the one that sounds like you']],make(r){
 const F=[["'Instrument Sans',sans-serif",700,104,'-.045em','#fff','#16181b'],["'Instrument Serif',Georgia,serif",400,136,'-.03em','#ffd21f','#16181b'],["'Courier New',monospace",700,82,'-.06em','#eef0f1','#16181b'],["'Snell Roundhand','Brush Script MT',cursive",400,116,'0','#9fd0ee','#16181b'],["'Arial Black',Impact,sans-serif",900,88,'-.06em','#14352a','#ffd21f']],P=[800,440,0,1.4];
 const cs=F.map(([f,w,z,l,g,c])=>slide(r,`<i style="inset:0;background:${g};border-radius:0"></i><b style="left:48px;top:50%;transform:translateY(-50%);font:${w} ${z}px/.98 ${f};letter-spacing:${l};color:${c}">Lemonade<br>that finds<br>you</b>`)),o=over(r),ring=path(o,'M520,290 C400,276 300,330 304,440 C308,566 420,600 560,594 C700,588 776,540 770,430 C764,320 640,276 440,300',11),move=pencil(r);
 return t=>{const g=seg(t,13.2,13.9,inn);cs.forEach((c,i)=>{const a=.2+i*1.3,r0=[-1.5,1.2,-1,1.6,-.6][i],row=[i<3?[267+i*533]:[],0],sm=[[267,255],[537,440],[800,255],[1333,255],[1066,625]][i],gx=[267,537,1063,267,800][i],z=key(t,[[a,[X0,420+i*10,14,1.4]],[a+.7,[P[0]+[0,14,-12,10,-6][i],P[1]+[0,-8,10,-4,6][i],r0,1.4],out],[7.1+i*.06,[P[0]+[0,14,-12,10,-6][i],P[1]+[0,-8,10,-4,6][i],r0,1.4]],[8+i*.06,[[270,537,1330,1063,800][i],[440,440,440,440,440][i],0,.31]]]);z[1]+=g*900;if(i===1){const k=seg(t,9.1,9.7,back);z[3]+=.26*k}pose(c,z);c.style.opacity=i!==1?1-.0*t:1;
   if(t>7&&i!==1){const push=seg(t,9.1,9.7,back);z[0]+=[-100,0,97,102,103][i]*push;pose(c,z)}});
  ring.k(seg(t,10.3,11.1,lin));ring.p.style.opacity=t>10.3?1-seg(t,13,13.2):0;pen(move,t,[[0,9.2,rest(1500,1250)],[10.3,11.1,k=>ring.at(k),1],[12,14,rest(1500,1250)]])}}},

/* ---- styles and building: finding pictures ---- */
photos:{dur:15,still:12.6,beats:[[0,'Let’s look for pictures that could work'],[6.2,'Toss the blurry and the boring ones'],[10.6,'And keep the ones that say something']],make(r){
 const W=270,ph=[['cart',''],['cart','filter:blur(7px) saturate(.6)'],['glass','object-fit:contain;background:#ffd21f;padding:14px'],['clip',''],['lemon','']],X=i=>210+i*295,pr=ph.map(([n,st])=>el(r,'',n==='clip'?`<div style="width:238px;height:238px;background:#dfe3e6;display:grid;place-items:center;font-size:27px;font-weight:600;color:#4a5158;text-align:center;line-height:1.2">Two people<br>shaking hands</div>`:`<div style="width:238px;height:238px;overflow:hidden">${im(n,'display:block;width:238px;height:238px;object-fit:cover;'+st)}</div>`,`width:${W}px;height:316px;padding:16px 16px 0;background:#fff;border-radius:3px;box-shadow:0 2px 4px rgba(8,10,12,.18),0 14px 24px -8px rgba(8,10,12,.34)`));
 const cam=prop(r,'camera',390),fl=el(r,'','','width:1600px;height:900px;background:#fff;opacity:0'),o=over(r),bad=[1,3].map(i=>path(o,`M${X(i)-110},560 C${X(i)-30},630 ${X(i)+40},720 ${X(i)+112},800 M${X(i)+108},556 C${X(i)+30},640 ${X(i)-40},720 ${X(i)-110},806`,12)),balls=bad.map(()=>prop(r,'ball',210)),move=pencil(r);
 return t=>{const g=seg(t,14.1,14.8,inn),cy=key(t,[[0,[800,-300]],[.6,[800,222],back],[6,[800,222]],[6.7,[800,-320],inn]]);let kick=0,f=0;
  pr.forEach((e,i)=>{const a=.9+i*1,bi=[1,3].indexOf(i),cr=bi<0?0:seg(t,9+bi*.4,9.4+bi*.4),n=[0,0,1,0,2][i],end=[420+n*380,470,[-4,2,-1][n]+(n===2?5:0),1.42];kick+=t>a&&t<a+.25?Math.sin(Math.PI*(t-a)/.25):0;f=Math.max(f,t>a&&t<a+.22?1-(t-a)/.22:0);
   let z=key(t,[[a,[800,250,0,.8]],[a+.45,[800,430,0,.8],lin],[a+1,[X(i),680,[-4,3,-2,4,-3][i],1],out],[10.5,[X(i),680,[-4,3,-2,4,-3][i],1]],[11.4,bi<0?end:[X(i),680,0,1],back]]);if(bi>=0){z[2]+=cr*70;z[3]*=1-.6*cr}z[1]+=g*1000;pose(e,[...z,t<a?0:cr>.8?0:1]);e.style.clipPath=t<a+.45?`inset(${C(100*(1-(t-a)/.45)-10,0,100)}% -20% -20% -20%)`:''});
  pose(cam,[cy[0],cy[1]-10*kick,2*kick,1]);fl.style.opacity=f*.35;
  bad.forEach((b,n)=>{const a=7+n*.8;b.k(seg(t,a,a+.5,lin));b.p.style.opacity=t>a?1-seg(t,9+n*.4,9.2+n*.4):0;const k=seg(t,9.35+n*.4,10.3+n*.4,lin);pose(balls[n],[X([1,3][n])+k*260,680-460*Math.sin(Math.PI*k*.75)+k*k*800,k*520,1,t>9.3+n*.4&&k<1?1:0])});
  pen(move,t,[[0,6.2,rest(1500,1250)],[7,7.5,k=>bad[0].at(k),1],[7.8,8.3,k=>bad[1].at(k),1],[9,15,rest(1500,1250)]])}}},

/* ---- building: rub out what can be said out loud ---- */
trim:{dur:14,still:12,beats:[[0,'This slide says too much'],[2.2,'Let’s rub out what you can say out loud'],[8,'And make what’s left big']],make(r){
 const P=[800,440,0,1.45],rows=8,y=i=>112+i*38,s=slide(r,`<h4 style="font-size:40px">How our stands make money</h4>${Array.from({length:rows},(_,i)=>i===4?'':`<i class="rw" data-i="${i}" style="left:46px;top:${y(i)}px;width:${700*[.98,.92,1,.95,1,.9,.99,.7][i]}px;height:15px"></i>`).join('')}<b class="ky" style="left:46px;top:${y(4)-6}px;font-size:24px;white-space:nowrap">Each stand makes $40 a day</b><b class="bg" style="left:38px;top:122px;font-size:210px;letter-spacing:-.06em;line-height:1;color:#f0b800">$40</b><span class="sb" style="left:48px;top:350px;font-size:34px;font-weight:600">a day, from every stand</span>`),rw=[...s.querySelectorAll('.rw')],ky=s.querySelector('.ky'),big=s.querySelector('.bg'),sb=s.querySelector('.sb'),und=path(s,`M46,${y(4)+28} C140,${y(4)+22} 260,${y(4)+32} 372,${y(4)+25}`,6);
 const cr=Array.from({length:22},(_,i)=>el(r,'','',`width:${8+i%4*4}px;height:${5+i%3*2}px;border-radius:4px;background:#e79aa0`)),er=prop(r,'eraser',330),move=pencil(r),pas=[[2.9,3.9,[0,1]],[4,5,[2,3]],[5.3,6.5,[5,6,7]]];
 const at=t=>{for(let i=0;i<3;i++){const[a,b,q]=pas[i],m=y(q[0])+(q.length-1)*19+7;if(t<a){const k=i?seg(t,pas[i-1][1],a):seg(t,2.2,a,out),f=i?on(P,i%2?770:20,y(pas[i-1][2][0])+26):[1900,200],g=on(P,i%2?770:20,m);return mix(f,g,k)}if(t<=b){const k=(t-a)/(b-a);return on(P,i%2?770-k*750:20+k*750,m+15*Math.sin(t*34))}}return mix(on(P,770,y(6)+7),[1950,1000],seg(t,6.5,7.2,inn))};
 return t=>{pose(s,key(t,[[0,[X0,480,7,1.45]],[.8,P,out],[13,P],[13.8,[-980,480,-10,1.45],inn]]));
  rw.forEach(e=>{const i=+e.dataset.i,n=pas.findIndex(p=>p[2].includes(i)),k=C((t-pas[n][0])/(pas[n][1]-pas[n][0]))*1.06;e.style.clipPath=n%2?`inset(0 ${k*100}% 0 0)`:`inset(0 0 0 ${k*100}%)`});
  und.k(seg(t,7.3,7.8,lin));const f=seg(t,8.3,8.7);ky.style.opacity=1-f;und.p.style.opacity=t>7.3?1-f:0;big.style.transformOrigin='0 60%';big.style.transform=`scale(${.2+.8*seg(t,8.4,9.1,back)})`;big.style.opacity=seg(t,8.4,8.6);sb.style.opacity=seg(t,9.2,9.6);sb.style.transform=`translateY(${20*(1-seg(t,9.2,9.6,out))}px)`;
  const q=at(t);pose(er,[q[0],q[1],-14+5*Math.sin(t*34)*(t>2.9&&t<6.5?1:0),1]);cr.forEach((c,i)=>{const b=3+i*.16,k=seg(t,b,b+.6,out),o=at(b);pose(c,[o[0]+(i%5-2)*34*k,o[1]+60*k+i%3*10,i*50,1,t<b?0:1-seg(t,7.4,7.9)])});
  pen(move,t,[[0,6.6,rest(1500,1250)],[7.3,7.8,k=>on(P,...und.at(k)),1],[8.8,14,rest(1500,1250)]])}}},

/* ---- building: straight edges, even gaps ---- */
align:{dur:13.5,still:10.6,beats:[[0,'Everything starts out a little crooked'],[2.4,'So let’s line it all up'],[8.4,'Same edges, same gaps, on every slide']],make(r){
 const P=[800,440,0,1.45],s=slide(r,''),it=[['<b style="font-size:46px;letter-spacing:-.035em;white-space:nowrap">Three ways to find us</b>',44,40,[26,10,2.2]],...[0,1,2].map(i=>[`<div style="width:220px;height:200px;overflow:hidden;${i===1?'background:#ffd21f':''}">${im(['cart','glass','lime'][i],`display:block;width:220px;height:200px;object-fit:${i===1?'contain':'cover'}`)}</div>`,44+i*246,124,[[-14,26,-4],[20,-18,5],[-22,14,-3.5]][i]]),...[0,1,2].map(i=>[`<b style="font-size:27px;white-space:nowrap">${['At the beach','At your office','At the game'][i]}</b>`,44+i*246,344,[[24,14,3],[-12,30,-4],[18,4,2]][i]])].map(([h,x,y,j])=>({e:el(s,'',h),x,y,j}));
 const ru=prop(r,'ruler',1500),g=path(s,'M44,20 L44,432 M30,124 L784,124 M30,344 L784,344',2.5),tk=path(s,'M640,40 L668,72 L724,6',11),move=pencil(r);
 return t=>{const p=key(t,[[0,[X0,480,7,1.45]],[.8,P,out],[12.5,P],[13.3,[-980,480,-10,1.45],inn]]);pose(s,p);
  const kx=[seg(t,3.4,3.7,back)],kt=seg(t,5.3,5.6,back),kb=seg(t,7,7.3,back);it.forEach((o,i)=>{const a=i===0?kx[0]:i<4?kt:kb,h=i%3===1&&i?Math.max(a,.0):a,x=i===1||i===4?Math.max(kx[0],0):a;o.e.style.transform=`translate(${o.x+o.j[0]*(1-x)}px,${o.y+o.j[1]*(1-(i===0?Math.max(kx[0],0):a))}px) rotate(${o.j[2]*(1-a)}deg)`});
  const L=on(P,44,0)[0],T=on(P,0,124)[1],B=on(P,0,344)[1],h=RH*1500/2,q=key(t,[[2.2,[-500,440,-90]],[3.4,[L-h,440,-90],out],[4.2,[L-h,440,-90]],[4.7,[300,1300,-20]],[5.3,[800,T+h,0],out],[6,[800,T+h,0]],[6.9,[800,B+h,0]],[7.7,[800,B+h,0]],[8.4,[800,1250,6],inn]]);pose(ru,[...q,1]);
  g.k(seg(t,8.5,9.3,lin));g.p.style.opacity=t>8.5?1-seg(t,9.6,10):0;tk.k(seg(t,10.1,10.5,lin));pen(move,t,[[0,9,rest(1500,1250)],[10.1,10.5,k=>on(P,...tk.at(k)),1],[11.4,13.5,rest(1500,1250)]])}}},

/* ---- checking: where did every number come from ---- */
stamp:{dur:14,still:11.4,beats:[[0,'Every number has to come from somewhere'],[2,'Your deck, your website, or you'],[8.2,'Can’t find it? We’ll ask you, not guess']],make(r){
 const X=i=>288+i*512,s=.6,cost=`<h4>We make money on every glass</h4><b style="left:40px;top:150px;font-size:150px;letter-spacing:-.06em;line-height:1;color:#f0b800">$2.89</b><span style="left:48px;top:330px;font-size:28px">sold for $3, costs 11¢ to make</span>`,cs=[D.chart,D.why,cost].map(h=>slide(r,h)),tilt=[-1.5,1,-1],mk=['From your deck','From your site'].map(x=>el(r,'',`<b style="display:block;white-space:nowrap;font-size:38px;letter-spacing:-.01em;color:#e0301e;border:5px solid #e0301e;border-radius:9px;padding:7px 18px 9px;background:rgba(255,255,255,.9)">${x}</b>`)),st=prop(r,'stamp',250);
 const ring=path(cs[2],'M250,140 C90,120 24,170 28,232 C34,320 200,326 330,318 C470,308 520,270 506,210 C490,140 340,124 180,146',11),q=el(r,'dw-nt','where’s this from?',`left:${X(2)-196}px;top:640px;font-size:48px`),move=pencil(r);
 return t=>{const g=1000*seg(t,13,13.8,inn);cs.forEach((c,i)=>{const z=key(t,[[i*.15,[X(i),1300,10,s]],[.8+i*.15,[X(i),400,tilt[i],s],out]]);z[1]-=g;pose(c,z)});
  const h=[3,5.2],my=600,f=[[0,[1900,-200,10]]];h.forEach((b,i)=>f.push([b-.55,[X(i),260,-4]],[b,[X(i),my-118,-4],inn],[b+.2,[X(i),my-118,-4]],[b+.6,[X(i),240,3],out]));f.push([6.6,[1000,-300,10],inn]);pose(st,key(t,f));
  mk.forEach((m,i)=>{const k=t>h[i]?1:0;pose(m,[X(i),my-g,-4,1+.06*(1-seg(t,h[i]+.2,h[i]+.45)),k])});cs.forEach((c,i)=>{if(i<2&&t>h[i]&&t<h[i]+.25)c.style.transform+=` translate(0,${8*Math.sin(Math.PI*(t-h[i])/.25)}px)`});
  ring.k(seg(t,8.3,9.1,lin));wr(q,t,9.5,.9,0);q.style.opacity=t>9.5?1-seg(t,12.8,13):0;pen(move,t,[[0,7.4,rest(1500,1250)],[8.3,9.1,k=>on([X(2),400,tilt[2],s],...ring.at(k)),1],[9.5,10.4,k=>[X(2)-184+k*370,682+9*Math.sin(k*40)],1],[11.4,14,rest(1500,1250)]])}}},

/* ---- styles: six ideas for a cover ---- */
covers:{dur:14.5,still:11.6,beats:[[0,'Your cover gets about two seconds'],[2.2,'So let’s try six different ideas'],[8.6,'Each one a real idea, not a new color'],[11,'And you pick']],make(r){
 const se="font-family:'Instrument Serif',Georgia,serif;font-weight:400;letter-spacing:-.03em",bg=(c,h='')=>`<i style="inset:0;background:${c};border-radius:0"></i>${h}`,H=[
  `${im('cart','left:0;top:0;width:800px;height:450px')}<h4 style="left:590px;top:36px;width:200px;font-size:40px">Lemonade that finds you</h4>`,
  bg('#ffd21f',`${im('glass','left:300px;top:-40px;height:640px;width:auto')}<h4 style="left:36px;top:150px;font-size:62px">Thirsty?</h4>`),
  bg('#14352a',`<b style="left:30px;top:36px;font-size:300px;line-height:1;letter-spacing:-.07em;color:#ffd21f">0.2</b><span style="left:44px;top:350px;font-size:38px;color:#fff;font-weight:600">miles is too far for lemonade</span>`),
  bg('#8b857c',`${im('lemon','right:0;top:0;width:450px;height:450px')}<h4 style="left:36px;top:130px;width:330px;font-size:58px;color:#fff">Meet your new CEO</h4>`),
  bg('#e0492f',`<h4 style="left:34px;top:34px;font-size:196px;line-height:.86;color:#fff;${se}">Lemon<br>aid</h4>`),
  bg('#9fd0ee',Array.from({length:41},(_,i)=>im('lemon',`left:${24+i%11*69}px;top:${30+(i/11|0)*76}px;width:56px;height:56px;border-radius:50%`)).join('')+`<h4 style="left:26px;top:350px;font-size:56px">41 stands and counting</h4>`)];
 const s=.57,at=i=>[290+i%3*510,262+(i/3|0)*320],cs=H.map(h=>slide(r,h)),o=over(r),p=at(1),ring=path(o,`M${p[0]+60},${p[1]-150} C${p[0]-140},${p[1]-176} ${p[0]-272},${p[1]-90} ${p[0]-262},${p[1]+16} C${p[0]-246},${p[1]+140} ${p[0]-40},${p[1]+156} ${p[0]+90},${p[1]+146} C${p[0]+240},${p[1]+130} ${p[0]+276},${p[1]+40} ${p[0]+256},${p[1]-50} C${p[0]+234},${p[1]-140} ${p[0]+60},${p[1]-176} ${p[0]-70},${p[1]-140}`,11),move=pencil(r);
 return t=>{cs.forEach((c,i)=>{const a=.2+i*1.35,q=at(i),big=[800,430,[-1.5,1.2,-1,1.4,-1.2,.8][i],1.4],e=[...q,[-1,.8,-.6,.7,-.9,1][i],s],z=key(t,[[a,[X0,480,9,1.4]],[a+.5,big,out],[a+1.2,big],[a+1.8,e]]);c.style.zIndex=t>a&&t<a+1.8?2:1;if(i===1){const k=seg(t,11.9,12.4,back);z[3]+=.05*k}z[1]+=1000*seg(t,13.6+i*.04,14.3+i*.04,inn);pose(c,z)});o.querySelector().style.zIndex=3;
  ring.k(seg(t,11.1,11.9,lin));ring.p.style.opacity=t>11.1?1-seg(t,13.4,13.6):0;pen(move,t,[[0,10,rest(1500,1250)],[11.1,11.9,k=>ring.at(k),1],[12.8,14.5,rest(1500,1250)]]);r.lastChild.style.zIndex=4}}},

/* ---- styles: the slide that stays up during questions ---- */
ending:{dur:14,still:10.4,beats:[[0,'Most decks end on this'],[3.6,'But the last slide stays up while they ask questions'],[8,'So it says the one thing to remember']],make(r){
 const P=[800,450,0,1.3],a=slide(r,`<h4 style="left:0;width:800px;text-align:center;top:150px;font-size:84px">Thank you!</h4><span style="left:0;width:800px;text-align:center;top:262px;font-size:36px;color:#4a5158">Any questions?</span>`),b=slide(r,`<i style="inset:0;background:#ffd21f;border-radius:0"></i>${im('glass','right:64px;top:34px;height:390px;width:auto')}<h4 style="width:480px;top:56px;font-size:72px">Lemonade that finds you</h4><b style="left:46px;top:300px;font-size:30px">Raising 200 lemons for 100 stands</b><span style="left:46px;top:352px;font-size:25px">hello@lemonadethatfindsyou.com</span>`);
 const x=path(a,'M150,120 C330,190 500,260 660,340 M654,112 C490,200 320,280 146,346',12),ball=prop(r,'ball',330),Q=[['Who buys first?',196,190,-5],['What’s it cost?',1408,160,4],['Why now?',176,690,4],['Who else does this?',1366,730,-4]].map(([q,x,y,d])=>({e:el(r,'',`<b style="display:block;white-space:nowrap;font-size:38px;letter-spacing:-.02em;color:#16181b;background:#fff;border-radius:26px;padding:13px 26px 16px;box-shadow:0 2px 4px rgba(8,10,12,.16),0 12px 20px -8px rgba(8,10,12,.32)">${q}</b>`),x,y,d})),move=pencil(r);
 return t=>{const pa=key(t,[[0,[X0,480,7,1.3]],[.8,P,out]]),cr=seg(t,2.9,3.4);pa[2]+=cr*60;pa[3]*=1-.65*cr;pose(a,[...pa,cr>.8?0:1]);x.k(seg(t,1.7,2.4,lin));const k=seg(t,3.35,4.3,lin);pose(ball,[800+k*900,450-520*Math.sin(Math.PI*k*.75)+k*k*700,k*560,1,t>3.3&&k<1?1:0]);
  const pb=key(t,[[4,[X0,480,7,1.3]],[4.8,P,out],[13,P],[13.7,[800,-420,-3,1.3],inn]]);pose(b,pb);Q.forEach(({e,x,y,d},i)=>{const a=5.4+i*.8,z=1-seg(t,12.4+i*.08,12.7+i*.08);pose(e,[x,y,d+1.2*Math.sin(t*1.7+i),seg(t,a,a+.4,back)*z,t>a&&z>0?1:0])});
  pen(move,t,[[0,.9,rest(1500,1250)],[1.7,2.4,k=>on(P,...x.at(k)),1],[3,14,rest(1500,1250)]])}}}
};
/* what plays for each line in the panel: the first one explains it, the rest follow in turn, then it starts over */
const LISTS={gather:['gather','photos','swatches'],reading:['reading','squint','timer','numbers'],
 answers:['sticky','numbers'],order:['plan','merge'],write:['titles','trim'],plan:['plan','titles','sticky','merge'],
 pick:['photos','swatches'],looks:['styles','type','align'],covers:['covers','type'],ending:['ending','trim'],styles:['styles','swatches','type','photos'],
 setup:['type','swatches','align'],build:['building','trim','photos','merge'],building:['building','trim','align','photos'],checking:['checking','stamp','squint','numbers']};

const slow=matchMedia('(prefers-reduced-motion: reduce)');
function mount(host,name='reading',o={}){
 if(!document.getElementById('dw-css')){const s=document.createElement('style');s.id='dw-css';s.textContent=CSS;document.head.appendChild(s);const f=document.createElement('link');f.rel='stylesheet';f.href='https://fonts.googleapis.com/css2?family=Instrument+Serif&display=swap';document.head.appendChild(f)}
 const root=document.createElement('div');root.className='dw'+(o.small?' small':'');root.setAttribute('role','img');root.innerHTML='<div class="dw-st"><div class="dw-cl"><div class="dw-in" aria-hidden="true"></div></div></div><div class="dw-cap" aria-hidden="true"></div>';host.appendChild(root);
 const st=root.firstChild,box=st.firstChild.firstChild,cap=root.lastChild;let list=[],li=0,sc,draw,t0=0,raf=0,dead=false,at=o.at,last=-1;
 const size=()=>box.style.transform=`scale(${st.clientWidth/1600})`,ro=new ResizeObserver(size);ro.observe(st);size();
 const show=t=>{draw(t);let b=0;sc.beats.forEach((x,i)=>{if(t>=x[0])b=i});if(b!==last){last=b;[...cap.children].forEach((c,i)=>c.style.opacity=i===b?1:0)}};
 const loop=n=>{if(dead)return;raf=requestAnimationFrame(loop);if(at!=null||slow.matches)return;const e=(n-t0)/1000;if(e<sc.dur)return show(Math.max(0,e));if(list.length<2||e>sc.dur+5)t0=n;else{li=(li+1)%list.length;play(list[li]);t0=n}show(0)};
 const play=n=>{sc=S[n];if(box.animate&&at==null&&!slow.matches)box.animate([{opacity:0},{opacity:1}],250);B=o.base||'img/';D=deck();box.innerHTML='';last=-1;cap.innerHTML=sc.beats.map(b=>`<span style="opacity:0">${b[1]}</span>`).join('');root.setAttribute('aria-label',sc.beats.map(b=>b[1]).join('. '));draw=sc.make(box);t0=performance.now();show(at??(slow.matches?sc.still:0))};
 /* set(step) plays that step's whole list; asking for the step already playing does nothing */
 const set=n=>{if(!(S[n]||LISTS[n])||n===set.n)return;set.n=n;list=o.only?[n]:LISTS[n]||[n];li=0;play(list[0])};
 set(name);raf=requestAnimationFrame(loop);
 return{el:root,set,seek(t){at=t;if(t==null)t0=performance.now();else show(t)},stop(){dead=true;cancelAnimationFrame(raf);ro.disconnect();root.remove()}}}
window.DeckWait={mount,lists:LISTS,scenes:Object.fromEntries(Object.entries(S).map(([k,v])=>[k,{dur:v.dur,beats:v.beats}]))};
})();
