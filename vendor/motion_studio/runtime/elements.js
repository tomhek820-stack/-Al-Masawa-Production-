'use strict';
/* Element library. Every element: build(spec,parentNode,scene) -> {node, upd?(t,timeSinceAt,entranceProgress)} */
(function(){
const U=ENG.util,{cl,E,P,lerp,mk,col,alpha,ico}=U,els=ENG.els,IN=ENG.IN;
const N=(p,css,h,cls)=>mk(p,'a'+(cls?' '+cls:''),css,h);
const RTL=IN.dir!=='ltr';
function asset(src){const a=IN.assets[src];if(!a)throw new Error('ملف غير موجود في assets: '+src);return a;}
ENG.asset=asset;
els.text={build(s,p){const n=N(p,{fontSize:(s.size||56)+'px',color:col(s.color||'tx'),fontWeight:s.weight||700,textAlign:s.align||'center',lineHeight:1.3,whiteSpace:s.w?'normal':'nowrap',width:s.w?s.w+'px':'auto'},'','t');
 if(s.mono)n.classList.add('mono');if(s.dir)n.style.direction=s.dir;
 if(s.bg)Object.assign(n.style,{background:s.bgAlpha!=null?alpha(s.bg,s.bgAlpha):col(s.bg),padding:s.pad||'14px 40px',borderRadius:(s.radius||40)+'px',border:s.border?`3px solid ${col(s.border)}`:'none'});
 n.dataset.k='text';const txt=String(s.text??'');n.textContent=txt;const typed=s.in==='type',cps=s.cps||14;
 return{node:n,upd(t,tl){if(typed){const k=Math.floor(tl*cps);n.textContent=txt.slice(0,k)+((k<txt.length+3&&Math.floor(tl*2)%2)?'|':'');}}};}};
els.icon={build(s,p){const size=s.size||120,pad=s.pad??(s.bg?Math.round(size*.45):0),box=size+pad*2,c=s.color||'tx';
 const n=N(p,{width:box+'px',height:box+'px'});n.dataset.k='icon';
 if(s.bg==='circle')Object.assign(n.style,{borderRadius:'50%',background:alpha(c,.18),border:'3px solid '+col(c)});
 else if(s.bg==='card'){n.classList.add('card');n.style.borderRadius=(s.radius||Math.round(box*.3))+'px';}
 n.innerHTML=`<div style="position:absolute;left:${pad}px;top:${pad}px">${ico(s.name,col(c),size,s.stroke||7)}</div>`;return{node:n};}};
els.shape={build(s,p){const n=N(p,{width:(s.w||200)+'px',height:(s.h||20)+'px',borderRadius:s.shape==='circle'?'50%':(s.radius??12)+'px',background:s.fill?col(s.fill):'transparent',border:s.border?`${s.bw||4}px ${s.dashed?'dashed':'solid'} ${col(s.border)}`:'none'});if(s.shadow)n.style.boxShadow=`0 0 ${s.shadow}px ${alpha(s.fill||s.border||'c1',.7)}`;n.dataset.k='shape';return{node:n};}};
els.glow={build(s,p){const z=s.size||600;return{node:Object.assign(N(p,{width:z+'px',height:z+'px',borderRadius:'50%',background:`radial-gradient(circle,${alpha(s.color||'c1',s.strength??.4)},${alpha(s.color||'c1',0)} 65%)`}),{})};}};
els.card={build(s,p,sc){const n=N(p,{width:(s.w||600)+'px',height:(s.h||400)+'px',borderRadius:(s.radius||44)+'px'},'','card');if(s.fill)n.style.background=col(s.fill);if(s.border)n.style.border=`3px solid ${col(s.border)}`;n.dataset.k='card';ENG.buildKids(s.children,n,sc);return{node:n};}};
els.phone={build(s,p,sc){const n=N(p,{width:'400px',height:'800px'},'<div class="screen"></div><div class="notch"></div>','phone');const scr=n.querySelector('.screen');if(s.screenBg)scr.style.background=col(s.screenBg);n.dataset.k='phone';ENG.buildKids(s.children,scr,sc);return{node:n};}};
els.orb={build(s,p){const z=s.size||160,c=s.color||'c1',n=N(p,{width:z+'px',height:z+'px'},'<div class="glow"></div><div class="body"></div><div class="eye l"></div><div class="eye r"></div>','orb');
 n.querySelector('.glow').style.background=`radial-gradient(circle,${alpha(c,.38)},${alpha(c,0)} 62%)`;
 n.querySelector('.body').style.background=`radial-gradient(circle at 35% 30%,#ffffffd0 0%,${col(c)} 42%,${col('orb2')} 100%)`;n.querySelector('.body').style.boxShadow=`0 0 60px ${alpha(c,.5)}`;
 const eyes=n.querySelectorAll('.eye'),gl=n.querySelector('.glow'),ph=s.phase||0;
 return{node:n,upd(t){const k=(t+ph)%3.4,sy=k<.14?Math.max(.1,Math.abs(k-.07)/.07):1;eyes[0].style.transform=eyes[1].style.transform=`scaleY(${sy})`;gl.style.transform=`scale(${1+.07*Math.sin(t*3+ph)})`;}};},in:'elastic'};
els.image={build(s,p,sc){const a=asset(s.src),fr=s.frame||'none';let w=s.w||(fr==='phone'?368:760),h=s.h||(fr==='phone'?768:Math.round(w*a.h/a.w));
 let n,view,ov;
 if(fr==='phone'){n=N(p,{width:'400px',height:'800px'},'<div class="screen"></div><div class="notch"></div>','phone');view=n.querySelector('.screen');ov=view;}
 else if(fr==='browser'){n=N(p,{width:w+'px',height:(h+56)+'px',borderRadius:'28px'},'','card');n.style.padding='0';n.insertAdjacentHTML('afterbegin',`<div style="position:absolute;left:0;right:0;top:0;height:56px;background:${alpha('tx',.08)};border-radius:28px 28px 0 0"><i style="position:absolute;left:22px;top:20px;width:16px;height:16px;border-radius:50%;background:${col('c4')}"></i><i style="position:absolute;left:48px;top:20px;width:16px;height:16px;border-radius:50%;background:${col('c3')}"></i><i style="position:absolute;left:74px;top:20px;width:16px;height:16px;border-radius:50%;background:${col('c2')}"></i></div>`);
  view=mk(n,'',{position:'absolute',left:'0',top:'56px',width:w+'px',height:h+'px',overflow:'hidden',borderRadius:'0 0 26px 26px'});ov=N(n,{width:w+'px',height:h+'px',marginTop:'28px'});}
 else{n=N(p,{width:w+'px',height:h+'px',borderRadius:(s.radius||28)+'px',boxShadow:'0 30px 70px rgba(0,0,0,.45)'});view=mk(n,'',{position:'absolute',inset:'0',overflow:'hidden',borderRadius:(s.radius||28)+'px'});ov=N(n,{width:w+'px',height:h+'px'});}
 const img=mk(view,'',{position:'absolute',left:'0',top:'0',width:'100%',height:'100%',backgroundImage:`url("${a.url}")`,backgroundSize:s.fit==='contain'?'contain':'cover',backgroundPosition:'center',backgroundRepeat:'no-repeat'});
 n.dataset.k='image';ENG.buildKids(s.children,ov,sc);const z=s.zoom||null;
 return{node:n,upd(t,tl){if(z){const at=sc.cue(s.at,0),end=s.zoomUntil!=null?sc.cue(s.zoomUntil):sc.end,k=cl((t-at)/Math.max(.1,end-at)),zz=lerp(z.from??1,z.to??1.12,E.io(k));img.style.transform=`translate(${(z.fx||0)*k}px,${(z.fy||0)*k}px) scale(${zz})`;}}};}};
els.highlight={build(s,p){const c=s.color||'c3',n=N(p,{width:(s.w||200)+'px',height:(s.h||100)+'px',border:`5px solid ${col(c)}`,borderRadius:(s.radius||22)+'px',boxShadow:`0 0 30px ${alpha(c,.6)}`});
 if(s.label){const l=mk(n,'t',{position:'absolute',left:'50%',top:'-62px',transform:'translateX(-50%)',whiteSpace:'nowrap',fontSize:(s.size||30)+'px',background:col(c),color:col('ink'),padding:'6px 22px',borderRadius:'30px'},s.label);}
 n.dataset.k='highlight';return{node:n,upd(t,tl){n.style.boxShadow=`0 0 ${20+14*Math.sin(tl*5)}px ${alpha(c,.7)}`;}};}};
/* ---- code / terminal ---- */
const KW=/^(fun|val|var|return|if|else|for|while|class|def|import|from|fn|let|const|function|new|override|public|private|void|int|string|true|false|null|None|True|False|in|is|and|or|not|async|await|try|catch|except|object|interface|package|git|npm|pip|echo)$/;
function tokenize(src){const re=/(\/\/.*|#.*)|("(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\.)*')|(\b\d+(?:\.\d+)?\b)|([A-Za-z_][A-Za-z_0-9]*)(?=\()|([A-Za-z_][A-Za-z_0-9]*)|(\s+)|(.)/g;const out=[];let m;
 while((m=re.exec(src))){const t=m[0];let c='tx';if(m[1])c='mu';else if(m[2])c='c2';else if(m[3])c='c3';else if(m[4])c='c3';else if(m[5]&&KW.test(t))c='c1';out.push([t,c]);}return out;}
const esc=x=>x.replace(/&/g,'&amp;').replace(/</g,'&lt;');
els.code={build(s,p){const w=s.w||800,h=s.h||520,size=s.size||30,src=(s.lines||[]).join('\n'),toks=tokenize(src),cps=s.cps||40;
 const n=N(p,{width:w+'px',height:h+'px',borderRadius:'44px',overflow:'hidden'},`<i style="position:absolute;left:30px;top:26px;width:18px;height:18px;border-radius:50%;background:${col('c4')}"></i><i style="position:absolute;left:58px;top:26px;width:18px;height:18px;border-radius:50%;background:${col('c3')}"></i><i style="position:absolute;left:86px;top:26px;width:18px;height:18px;border-radius:50%;background:${col('c2')}"></i><div class="mono" style="position:absolute;right:30px;top:20px;font-size:24px;color:${col('mu')}">${esc(s.filename||'')}</div><div style="position:absolute;left:0;right:0;top:70px;height:2px;background:rgba(255,255,255,.1)"></div>`,'card');
 const body=mk(n,'mono',{position:'absolute',left:'44px',top:'104px',fontSize:size+'px',lineHeight:Math.round(size*2.1)+'px'});n.dataset.k='code';
 return{node:n,upd(t,tl){let left=Math.floor(tl*cps),o='';for(const [x,c] of toks){if(left<=0)break;const part=x.slice(0,left);left-=part.length;o+=`<span style="color:${col(c)}">${esc(part)}</span>`;}
  if(Math.floor(tl*2)%2===0&&tl<src.length/cps+1.5)o+=`<span style="color:${col('c3')}">\u258C</span>`;body.innerHTML=o;}};}};
els.terminal={build(s,p){const w=s.w||800,h=s.h||520,size=s.size||30,cps=s.cps||32,gap=s.gap??.2,lines=(s.lines||[]).map(l=>typeof l==='string'?{t:l}:l);
 let cur=0;const sched=lines.map(l=>{const typedL=l.t.startsWith('$');const st=cur,d=typedL?l.t.length/cps:0;cur+=d+gap;return{st,d,typed:typedL};});
 const n=N(p,{width:w+'px',height:h+'px',borderRadius:'44px',background:'#070B22',overflow:'hidden'},`<i style="position:absolute;left:30px;top:26px;width:18px;height:18px;border-radius:50%;background:${col('c4')}"></i><i style="position:absolute;left:58px;top:26px;width:18px;height:18px;border-radius:50%;background:${col('c3')}"></i><i style="position:absolute;left:86px;top:26px;width:18px;height:18px;border-radius:50%;background:${col('c2')}"></i><div style="position:absolute;left:0;right:0;top:70px;height:2px;background:rgba(255,255,255,.1)"></div>`,'card');n.style.background='#070B22';n.dataset.k='terminal';
 const body=mk(n,'mono',{position:'absolute',left:'44px',top:'104px',fontSize:size+'px',lineHeight:Math.round(size*2)+'px'});
 return{node:n,upd(t,tl){let o='';lines.forEach((l,i)=>{const sd=sched[i];if(tl<sd.st)return;let txt=l.t;if(sd.typed)txt=txt.slice(0,Math.floor((tl-sd.st)*cps));
  let c=l.color||(sd.typed?'tx':(/success|ok\b|done|passed|✓|نجح|تم/i.test(l.t)?'c2':(/error|fail|خطأ/i.test(l.t)?'c4':'mu')));
  o+=(i?'\n':'')+(sd.typed?`<span style="color:${col('c2')}">$</span><span style="color:${col(c)}">${esc(txt.slice(1))}</span>`:`<span style="color:${col(c)}">${esc(txt)}</span>`);});body.innerHTML=o;}};}};
/* ---- data visuals ---- */
els.gauge={build(s,p){const z=s.size||420,k=z/300,c=s.color||'c2';const n=N(p,{width:z+'px',height:170*k+'px'},`<svg width="${z}" height="${170*k}" viewBox="0 0 300 170" fill="none" stroke-linecap="round"><path d="M30 150A120 120 0 0 1 270 150" stroke="${alpha('tx',.15)}" stroke-width="22"/><path class="g" d="M30 150A120 120 0 0 1 270 150" stroke="${col(c)}" stroke-width="22" stroke-dasharray="377" stroke-dashoffset="377"/></svg><div class="t" style="position:absolute;left:0;right:0;top:${70*k}px;text-align:center;font-size:${58*k}px;direction:ltr">0</div>`);
 const g=n.querySelector('.g'),tx=n.querySelector('.t');n.dataset.k='gauge';
 return{node:n,upd(t,tl){const v=s.value??.64,f=E.out(cl(tl/(s.fillDur||1.2))),lv=(s.live&&tl>1.4)?.04*Math.sin(tl*1.7):0,val=cl(v*f+lv);g.style.strokeDashoffset=377*(1-val);tx.textContent=(s.prefix||'')+Math.round(val*100)+(s.suffix??'%');}};}};
els.bars={build(s,p){const items=s.items||[],w=s.w||560,gap=s.gap||80,n=N(p,{width:w+'px',height:items.length*gap+'px'});n.dataset.k='bars';
 const rows=items.map((it,i)=>{const r=mk(n,'',{position:'absolute',left:'0',top:(i*gap)+'px',width:w+'px',height:gap+'px'},`<div class="t" style="position:absolute;right:0;top:0;font-size:${s.size||26}px;color:${col('tx')}">${it.label||''}</div><div class="tr" style="position:absolute;left:0;right:0;top:${(s.size||26)+18}px;height:16px;border-radius:8px;background:${alpha('tx',.14)}"></div><div class="fl" style="position:absolute;right:0;top:${(s.size||26)+18}px;height:16px;width:0;border-radius:8px;background:${col(it.color||'c1')}"></div>`);return r.querySelector('.fl');});
 return{node:n,upd(t,tl){rows.forEach((f,i)=>f.style.width=(w*(items[i].value??.5)*E.out(cl((tl-i*.25)/.9)))+'px');}};}};
els.counter={build(s,p){const n=N(p,{fontSize:(s.size||120)+'px',color:col(s.color||'c3'),whiteSpace:'nowrap',direction:'ltr'},'','t');n.dataset.k='text';
 return{node:n,upd(t,tl){const v=lerp(s.from||0,s.to??100,E.out(cl(tl/(s.countDur||1.4))));n.textContent=(s.prefix||'')+v.toFixed(s.decimals||0)+(s.suffix||'');}};}};
els.ring={build(s,p){const z=s.size||300,c=s.color||'c2',r=z/2-10,L=2*Math.PI*r;const n=N(p,{width:z+'px',height:z+'px'},`<svg width="${z}" height="${z}" viewBox="0 0 ${z} ${z}" fill="none"><circle cx="${z/2}" cy="${z/2}" r="${r}" stroke="${alpha('tx',.14)}" stroke-width="14"/><circle class="pr" cx="${z/2}" cy="${z/2}" r="${r}" stroke="${col(c)}" stroke-width="14" stroke-linecap="round" stroke-dasharray="${L}" stroke-dashoffset="${L}" transform="rotate(-90 ${z/2} ${z/2})"/></svg><div class="ck" style="position:absolute;left:${z*.3}px;top:${z*.3}px;opacity:0">${ico('check',col(c),z*.4,11)}</div>`);
 const pr=n.querySelector('.pr'),ck=n.querySelector('.ck');return{node:n,upd(t,tl){const k=E.io(cl(tl/(s.fillDur||1.1)));pr.style.strokeDashoffset=L*(1-k*(s.value??1));ck.style.opacity=k>=1?1:0;}};},dur:.4};
/* ---- drawing primitives ---- */
els.line={build(s,p){const [x1,y1]=s.from||[-200,0],[x2,y2]=s.to||[200,0],L=Math.hypot(x2-x1,y2-y1),c=s.color||'tx';
 const n=N(p,{width:'1080px',height:'1000px'},`<svg width="1080" height="1000" viewBox="-540 -500 1080 1000" fill="none" stroke-linecap="round">${s.dashed===false?'':`<path d="M${x1} ${y1}L${x2} ${y2}" stroke="${alpha(c,.22)}" stroke-width="${s.width||8}" stroke-dasharray="4 18"/>`}<path class="d" d="M${x1} ${y1}L${x2} ${y2}" stroke="${col(c)}" stroke-width="${s.width||8}" stroke-dasharray="${L}" stroke-dashoffset="${L}"/></svg>`);
 const d=n.querySelector('.d');return{node:n,upd(t,tl,pp){d.style.strokeDashoffset=L*(1-E.io(pp));}};},in:'draw',dur:.8};
els.flow={build(s,p,sc){const from=s.from||[-240,0],to=s.to||[240,0],duration=Math.max(.35,s.flowDur||1.8),start=sc.cue(s.flowAt??'S+0.35',0),count=Math.max(1,Math.min(4,s.packets||2)),c=s.color||'c2';
 const n=N(p,{width:'1080px',height:'1000px',pointerEvents:'none'},`<svg width="1080" height="1000" viewBox="-540 -500 1080 1000" fill="none"><path d="M${from[0]} ${from[1]}L${to[0]} ${to[1]}" stroke="${alpha(c,.28)}" stroke-width="9" stroke-linecap="round" stroke-dasharray="5 22"/>${Array.from({length:count},()=>`<circle class="packet" cx="${from[0]}" cy="${from[1]}" r="13" fill="${col(c)}" stroke="${col('tx')}" stroke-width="3"/>`).join('')}</svg>`);
 const dots=[...n.querySelectorAll('.packet')];n.dataset.k='flow';
 return{node:n,upd(t){dots.forEach((dot,i)=>{const elapsed=t-start-i*.32,cycle=duration+.42;let k=elapsed/cycle;if(s.loop===false)k=cl(k);else k=((k%1)+1)%1;const pt=ENG.util.flowPoint(from,to,k);dot.setAttribute('cx',pt.x);dot.setAttribute('cy',pt.y);dot.style.opacity=elapsed<0||s.loop===false&&elapsed>cycle?0:1;});}};},in:'fade',dur:.35};
els.stamp={build(s,p){const z=s.size||300,c=s.color||(s.kind==='check'?'c2':'c4');const d=s.kind==='check'?'M20 54L42 76 82 26':'M18 18L82 82M82 18L18 82';const n=N(p,{width:z+'px',height:z+'px'},`<svg width="${z}" height="${z}" viewBox="0 0 100 100" fill="none" stroke="${col(c)}" stroke-width="${s.width||10}" stroke-linecap="round" stroke-linejoin="round"><path class="d" d="${d}" stroke-dasharray="120" stroke-dashoffset="120"/></svg>`);
 const d1=n.querySelector('.d');return{node:n,upd(t,tl,pp){d1.style.strokeDashoffset=120*(1-E.out(pp));}};},in:'draw',dur:.5};
els.arrow={build(s,p){const dir=s.dir||'down',c=s.color||'c1',rot={down:0,up:180,left:90,right:-90}[dir];const n=N(p,{width:'160px',height:'200px'},[0,1,2].map(()=>`<div class="a" style="width:110px;height:66px"><svg viewBox="0 0 100 60" width="110" height="66" fill="none" stroke="${col(c)}" stroke-width="9" stroke-linecap="round" stroke-linejoin="round"><path d="M15 12l35 34 35-34"/></svg></div>`).join(''));n.style.transform='';
 const ch=[...n.children];return{node:n,upd(t,tl){ch.forEach((e,i)=>{const k=((tl*1.2)+i*.33)%1;const off=(k-.5)*150;const r=rot*Math.PI/180;e.style.transform=`translate(${(-Math.sin(r)*off).toFixed(1)}px,${(Math.cos(r)*off).toFixed(1)}px) translate(-50%,-50%) rotate(${rot}deg)`;e.style.opacity=Math.sin(Math.PI*k);});}};},in:'fade'};
els.burst={build(s,p){const cnt=s.count||10,c=s.color||'c3',R0=s.r0||120,R1=s.r1||320,n=N(p,{width:'2px',height:'2px'});const sp=[];for(let i=0;i<cnt;i++)sp.push(mk(n,'a',{width:(s.size||48)+'px',height:(s.size||48)+'px'},ico('spark',col(i%2?'tx':c),s.size||48)));
 return{node:n,upd(t,tl){sp.forEach((e,i)=>{const k=cl((tl-(i%3)*.08)/1.1),a=i/cnt*6.2832+.4,r=R0+E.out(k)*(R1-R0);e.style.transform=`translate(${Math.cos(a)*r}px,${Math.sin(a)*r}px) translate(-50%,-50%) rotate(${k*180}deg) scale(${.4+.6*Math.sin(Math.PI*k)})`;e.style.opacity=Math.sin(Math.PI*k);});}};},in:'none'};
els.logo={build(s,p){let n;if(s.src){const a=asset(s.src),w=s.size||260,h=Math.round(w*a.h/a.w);n=N(p,{width:w+'px',height:h+'px',backgroundImage:`url("${a.url}")`,backgroundSize:'contain',backgroundRepeat:'no-repeat',backgroundPosition:'center'});}
 else n=N(p,{fontSize:(s.fontSize||84)+'px',color:col(s.color||'tx'),whiteSpace:'nowrap'},s.text||IN.storyboard.meta.title||'','t');n.dataset.k='logo';return{node:n};},in:'elastic'};
/* ---- chat-like ---- */
els.bubble={build(s,p,sc){const w=s.w||420,h=s.h||110,c=s.color||'c1',side=s.side||'right';const n=N(p,{width:w+'px',height:h+'px',borderRadius:side==='right'?'40px 40px 8px 40px':'40px 40px 40px 8px',background:col(c),overflow:'hidden'});n.dataset.k='card';
 const dots=[0,1,2].map(i=>mk(n,'a',{width:'20px',height:'20px',borderRadius:'50%',background:'#fff'}));
 const body=mk(n,'t',{position:'absolute',inset:'0',display:'flex',alignItems:'center',justifyContent:'center',padding:'0 28px',fontSize:(s.size||40)+'px',color:col('ink'),textAlign:'center',lineHeight:1.25},s.text||'');
 const bars=(s.lines||[]).map((wd,i)=>mk(n,'',{position:'absolute',right:'34px',top:(h*.3+i*38)+'px',width:wd+'px',height:'16px',borderRadius:'8px',background:'rgba(255,255,255,.88)'}));
 const du=s.dotsUntil!=null?sc.cue(s.dotsUntil):null;
 return{node:n,upd(t,tl){const showDots=du!=null&&t<du;dots.forEach((d,i)=>{d.style.visibility=showDots?'visible':'hidden';d.style.transform=`translate(${(i-1)*55-10}px,${Math.sin(t*7+i)*8-10}px)`;d.style.left='50%';d.style.top='50%';});body.style.opacity=showDots?0:1;bars.forEach(b=>b.style.opacity=showDots?0:1);}};}};
els.input={build(s,p,sc){const w=s.w||900,h=s.h||160,txt=s.text||'',cps=s.cps||13;const n=N(p,{width:w+'px',height:h+'px',borderRadius:h/2+'px'},'','card');n.dataset.k='card';
 const t=mk(n,'t',{position:'absolute',right:'44px',top:'0',height:h+'px',lineHeight:h+'px',fontSize:(s.size||42)+'px',whiteSpace:'nowrap'});
 const b=mk(n,'',{position:'absolute',left:h*.18+'px',top:h*.18+'px',width:h*.64+'px',height:h*.64+'px',borderRadius:'50%',background:col('c1')},`<div style="position:absolute;left:${h*.15}px;top:${h*.15}px">${ico('send',col('ink'),h*.34,8)}</div>`);
 const ta=s.typeAt!=null?sc.cue(s.typeAt):null,sa=s.sendAt!=null?sc.cue(s.sendAt):null;
 return{node:n,upd(tt,tl){const k=ta==null?0:Math.max(0,tt-ta);const cnt=Math.floor(k*cps);t.textContent=(ta==null||tt<ta)?(Math.floor(tt*2)%2?'|':''):txt.slice(0,cnt)+((sa==null||tt<sa)&&Math.floor(tt*2)%2?'|':'');if(sa!=null)b.style.transform=`scale(${1-.15*Math.sin(Math.PI*cl((tt-sa)/.3))})`;}};}};
els.grid={build(s,p,sc){const cols=s.cols||4,rows=s.rows||6,z=s.size||62,gx=s.gapX||82,gy=s.gapY||98,tint=(s.colors||['#3C4DA8','#2E7DA6','#6E49A8','#3A8F7B','#A8653D','#A84767']);
 const n=N(p,{width:cols*gx+'px',height:rows*gy+'px'});const mg=s.mergeAt!=null?sc.cue(s.mergeAt):null,taps=(s.taps||[]).map(x=>({i:x.i,a:sc.cue(x.at)}));
 const cells=[];for(let r=0;r<rows;r++)for(let c=0;c<cols;c++){const i=r*cols+c;const e=mk(n,'a',{width:z+'px',height:z+'px',borderRadius:z*.29+'px',background:tint[i%tint.length]},`<div style="position:absolute;left:${z*.29}px;top:${z*.29}px;width:${z*.42}px;height:${z*.42}px;border-radius:50%;background:rgba(255,255,255,.28)"></div>`);cells.push({e,x:(c-(cols-1)/2)*gx,y:(r-(rows-1)/2)*gy,i});}
 const rips=taps.map(()=>mk(n,'a',{width:z+8+'px',height:z+8+'px',borderRadius:'50%',border:`4px solid ${col('c1')}`}));
 return{node:n,upd(t){cells.forEach(o=>{let m=mg==null?0:P(t,mg+o.i*.012,.85,E.in),sc2=1;taps.forEach(tp=>{if(tp.i===o.i){const d=t-tp.a;if(d>0&&d<.3)sc2*=1-.12*Math.sin(d/.3*Math.PI);}});o.e.style.transform=`translate(${lerp(o.x,0,m)}px,${lerp(o.y,0,m)}px) translate(-50%,-50%) scale(${sc2*(1-.8*m)})`;o.e.style.opacity=1-m;});
  taps.forEach((tp,k)=>{const d=t-tp.a,o=cells[tp.i];if(d>0&&d<.55){rips[k].style.visibility='visible';rips[k].style.transform=`translate(${o.x}px,${o.y}px) translate(-50%,-50%) scale(${.5+1.2*d/.55})`;rips[k].style.opacity=1-d/.55;}else rips[k].style.visibility='hidden';});}};},in:'none'};
/* ---- list: steps | pipeline | chips ---- */
els.list={build(s,p,sc){const mode=s.mode||'steps',items=(s.items||[]).map(i=>typeof i==='string'?{text:i}:i),n_=items.length;
 const w=s.w||(mode==='pipeline'?860:820),rh=s.rowH||(mode==='pipeline'?150:112),gap=s.gap??(mode==='pipeline'?28:24),size=s.size||(mode==='pipeline'?38:40);
 const n=N(p,{width:w+'px',height:(n_*rh+(n_-1)*gap)+'px'});n.dataset.k='list';
 const A=RTL?'right':'left',B=RTL?'left':'right',a0=sc.cue(s.at,0),stg=s.stagger??.5;
 const ra=items.map((it,i)=>it.at!=null?sc.cue(it.at):a0+i*stg);
 const rows=items.map((it,i)=>{const c=it.color||(mode==='steps'?'c1':['c1','c3','c2','c4'][i%4]);const r=mk(n,'a card',{width:w+'px',height:rh+'px',borderRadius:(mode==='chips'?rh/2:40)+'px'});let h='';
  if(mode==='steps')h+=`<div style="position:absolute;${A}:${rh*.17}px;top:${rh*.17}px;width:${rh*.66}px;height:${rh*.66}px;border-radius:50%;background:${col(c)};color:${col('ink')};font-weight:700;font-size:${rh*.42}px;text-align:center;line-height:${rh*.66}px">${i+1}</div>`;
  else if(mode==='pipeline')h+=`<div style="position:absolute;${A}:22px;top:${rh/2-40}px;width:80px;height:80px;border-radius:50%;background:${alpha(c,.14)};border:3px solid ${col(c)}"></div><div style="position:absolute;${A}:36px;top:${rh/2-26}px">${it.icon?ico(it.icon,col(c),52,6):''}</div><div class="pb" style="position:absolute;${B}:30px;bottom:16px;height:8px;width:0;border-radius:4px;background:${col(c)}"></div>`;
  else if(it.icon)h+=`<div style="position:absolute;${A}:24px;top:${rh/2-26}px">${ico(it.icon,col(c),52,6)}</div>`;
  const textOffset=mode==='chips'&&!it.icon?28:(mode==='pipeline'?118:(rh*.17*2+rh*.66));
  const textWidth=Math.max(180,w-textOffset-42);
  const textSize=(it.text||'').length>25?Math.max(30,size-7):size;
  h+=`<div class="t" style="position:absolute;${A}:${textOffset}px;top:0;height:${rh}px;line-height:${rh}px;width:${textWidth}px;font-size:${textSize}px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;text-align:${RTL?'right':'left'}">${it.text||''}</div>`;
  h+=`<div class="dn" style="position:absolute;${B}:${rh*.2}px;top:${rh*.2}px;width:${rh*.6}px;height:${rh*.6}px;border-radius:50%;background:${col('c2')};opacity:0">${ico('check',col('ink'),rh*.6,11)}</div>`;
  r.innerHTML=h;r._c=c;r._dn=r.querySelector('.dn');r._pb=r.querySelector('.pb');return r;});
 return{node:n,upd(t){rows.forEach((r,i)=>{const a=ra[i],m=E.back(cl((t-a)/.45)),y=-((n_*rh+(n_-1)*gap)/2)+rh/2+i*(rh+gap);const nxt=i+1<n_?ra[i+1]:sc.end;let o=cl((t-a)*4),x=(1-m)*(RTL?140:-140);
   if(mode==='pipeline'){const act=t>=a&&t<nxt,done=t>=nxt&&i+1<n_;r.style.boxShadow=act?`0 0 0 4px ${col(r._c)},0 0 40px ${alpha(r._c,.55)}`:'';r._pb.style.width=(cl((t-a)/Math.max(.3,nxt-a))*(w-60))+'px';r._dn.style.opacity=done?1:0;o*=done?.7:1;}
   else r._dn.style.opacity=(mode==='steps'&&t>a+.6)?1:0;
   r.style.transform=`translate(${x}px,${y}px) translate(-50%,-50%) scale(${.9+.1*m})`;r.style.opacity=o;r.style.visibility=o<.01?'hidden':'visible';});}};},in:'none'};
})();
