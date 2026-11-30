'use strict';
/* Storyboard -> timeline. Exposes window.seek(t), __lint(t), __registry(), __scenes(), __errors, __ready */
(function(){
const U=ENG.util,{cl,E,P,lerp,mk,col,cue,TS,WORDS,WT,T}=U,IN=ENG.IN,SB=IN.storyboard,TH=IN.theme;
const FM={'9:16':{W:1080,H:1920,hy:290,hs:84,hw:960,cy:1660,cs:60,cw:960,sy:905,k:1,wm:[960,130]},
 '16:9':{W:1920,H:1080,hy:105,hs:66,hw:1700,cy:975,cs:46,cw:1600,sy:525,k:.78,wm:[1820,70]},
 '1:1':{W:1080,H:1080,hy:110,hs:62,hw:960,cy:985,cs:44,cw:960,sy:530,k:.76,wm:[990,70]}};
const fmt=SB.meta.format||'9:16',L=FM[fmt];if(!L)throw new Error('format غير مدعوم: '+fmt);
window.__errors=[];const ERR=m=>window.__errors.push(m);
const root=document.getElementById('root'),de=document.documentElement;
de.dir=IN.dir||'rtl';de.style.setProperty('--font',TH.font);de.style.setProperty('--mono',TH.mono);
for(const [k,v] of Object.entries(TH.colors))de.style.setProperty('--'+k,v);
Object.assign(root.style,{width:L.W+'px',height:L.H+'px',background:`linear-gradient(180deg,${col('bg1')} 0%,${col('bg2')} 60%,${col('bg3')} 100%)`});
const cv=document.getElementById('bg');cv.width=L.W;cv.height=L.H;const g2=cv.getContext('2d');
document.getElementById('userfonts').textContent=IN.fontCss||'';
window.__ready=(async()=>{try{await Promise.all((IN.fontFamilies||[]).map(f=>document.fonts.load(`700 40px "${f}"`)));await document.fonts.ready;}catch(e){}return true;})();
const stage=mk(root,'',{position:'absolute',left:(L.W/2-540)+'px',top:(L.sy-500)+'px',width:'1080px',height:'1000px',transform:`scale(${L.k})`,transformOrigin:'540px 500px'});
const TOP=mk(root,'');
const hex2rgb=h=>{h=col(h);return[parseInt(h.slice(1,3),16),parseInt(h.slice(3,5),16),parseInt(h.slice(5,7),16)];};
/* ---- scenes ---- */
const raw=SB.scenes,NS=raw.length;
const scenes=raw.map((s,i)=>{const a=s.lines[0],b=s.lines[s.lines.length-1];return{spec:s,i,id:s.id||('scene'+(i+1)),a,b,start:Math.max(0,TS[a-1][0]-(s.pre??.35))};});
scenes.forEach((o,i)=>{o.end=i+1<NS?Math.max(o.start+.5,scenes[i+1].start+(o.spec.overlap??.3)):IN.duration;});
scenes.forEach(sc=>{sc.g=mk(stage,'',{position:'absolute',left:'0',top:'0',width:'1080px',height:'1000px',transformOrigin:'540px 500px'});sc.upd=[];sc.depthNodes=[];sc.cue=(c,d)=>cue(c,sc,d);
 const accents=TH.accents||['c1'];sc.accent=sc.spec.accent||accents[sc.i%accents.length];
 let list=[];const s=sc.spec;
 try{if(s.kind){if(!ENG.macros[s.kind])throw new Error('kind غير معروف: "'+s.kind+'"');list=list.concat(ENG.macros[s.kind](s,sc));}}catch(e){ERR(`مشهد "${sc.id}": ${e.message}`);}
 list=list.concat(s.elements||[]);
 list.forEach((el,k)=>{try{ENG.build(el,sc.g,sc);}catch(e){ERR(`مشهد "${sc.id}" عنصر #${k+1} (${el&&el.type||el&&el.kind||'?'}): ${e.message}`);}});});
/* ---- background ---- */
const KEYS=scenes.map(sc=>[sc.start,hex2rgb(sc.accent)]);if(KEYS.length&&KEYS[0][0]>0)KEYS.unshift([0,KEYS[0][1]]);
function accentAt(t){for(let i=KEYS.length-1;i>=0;i--)if(t>=KEYS[i][0]){const a=KEYS[i][1];if(i===0)return a;const p=KEYS[i-1][1],k=P(t,KEYS[i][0]-.1,.9,E.io);return a.map((v,j)=>Math.round(lerp(p[j],v,k)));}return KEYS[0][1];}
const dot=hex2rgb('dot');
function drawBG(t){const g=g2;g.clearRect(0,0,L.W,L.H);const [r,gg,b]=accentAt(t),cx=L.W/2,cy=L.sy+Math.sin(t*.4)*50;const rg=g.createRadialGradient(cx,cy,0,cx,cy,Math.max(L.W,L.H)*.5);rg.addColorStop(0,`rgba(${r},${gg},${b},.30)`);rg.addColorStop(1,'rgba(0,0,0,0)');g.fillStyle=rg;g.fillRect(0,0,L.W,L.H);
 /* Three deterministic depth planes: distant dust, mid-field motes, near particles. */
 for(let layer=0;layer<3;layer++){for(let i=0;i<18;i++){const p=ENG.util.depthParticle(i,t,L.W,L.H,layer);g.fillStyle=`rgba(${r},${gg},${b},${p.alpha.toFixed(3)})`;g.beginPath();g.arc(p.x,p.y,p.radius,0,6.2832);g.fill();}}
 for(let x=0;x<=L.W;x+=60)for(let y=0;y<=L.H;y+=60){const d=Math.hypot(x-cx,y-cy),w=.5+.5*Math.sin(d*.012-t*1.6),a=.04+.15*w*Math.max(0,1-d/(Math.max(L.W,L.H)*.6));g.fillStyle=`rgba(${dot[0]},${dot[1]},${dot[2]},${a.toFixed(3)})`;g.beginPath();g.arc(x,y,2.2,0,6.2832);g.fill();}}
/* ---- captions ---- */
const capMode=(IN.captions&&IN.captions.mode)||'karaoke';
const cap=mk(TOP,'a0 cap',{width:L.cw+'px',fontSize:L.cs+'px'});let capIdx=-2,capSp=[];
function updCap(t){let idx=-1;if(capMode!=='off')for(let i=0;i<TS.length;i++)if(t>=TS[i][0]-.1&&t<=TS[i][1]+.45){idx=i;break;}
 if(idx!==capIdx){capIdx=idx;cap.innerHTML=idx<0?'':'<div class="capin">'+WORDS[idx].map(w=>`<span>${w}</span>`).join(' ')+'</div>';capSp=[...cap.querySelectorAll('span')];}
 if(idx<0){T(cap,L.W/2,L.cy,1,0,0);return;}
 T(cap,L.W/2,L.cy,1,0,Math.min(cl((t-(TS[idx][0]-.1))/.15),cl((TS[idx][1]+.45-t)/.2)));
 capSp.forEach((s,k)=>{const w=WT[idx][k],st=capMode==='line'?'p':(t<w[0]?'n':(t<w[1]?'c':'p'));if(s.dataset.s!==st){s.dataset.s=st;s.style.color=st==='n'?col('tx')+'6B':(st==='c'?col('c3'):col('tx'));}});}
/* ---- headlines ---- */
const HL=[];scenes.forEach(sc=>{const s=sc.spec;if(s.headline===false)HL.push([sc.start+.05,'']);else if(typeof s.headline==='string')HL.push([sc.cue(s.headlineAt,.2),s.headline]);(s.headlines||[]).forEach(h=>HL.push([sc.cue(h.at,.2),h.text]));});
HL.sort((a,b)=>a[0]-b[0]);
const hl=mk(TOP,'a0 hl',{width:L.hw+'px',fontSize:L.hs+'px'});let hlIdx=-2;
function updHL(t){let i=-1;for(let k=0;k<HL.length;k++)if(t>=HL[k][0])i=k;if(i<0||!HL[i][1]){T(hl,L.W/2,L.hy,1,0,0);hlIdx=-2;return;}
 if(i!==hlIdx){hlIdx=i;hl.textContent=HL[i][1];}const nxt=i+1<HL.length?HL[i+1][0]:1e9,k=t-HL[i][0],e=E.out(cl(k/.45));T(hl,L.W/2,L.hy+(1-e)*36,1,0,Math.min(e,cl((nxt-t)/.25)));}
/* ---- watermark logo ---- */
let wm=null;const lg=SB.meta.logo;if(lg&&lg.src&&IN.assets[lg.src]){const a=IN.assets[lg.src],w=lg.size||120,h=Math.round(w*a.h/a.w);
 const pos=lg.corner==='tl'?[L.W-L.wm[0],L.wm[1]]:(lg.corner==='bl'?[L.W-L.wm[0],L.H-L.wm[1]]:(lg.corner==='br'?[L.wm[0],L.H-L.wm[1]]:[L.wm[0],L.wm[1]]));
 wm=mk(TOP,'a0',{width:w+'px',height:h+'px',backgroundImage:`url("${a.url}")`,backgroundSize:'contain',backgroundRepeat:'no-repeat',backgroundPosition:'center'});T(wm,pos[0],pos[1],1,0,lg.opacity??.85);}
/* ---- seek ---- */
window.seek=function(t){drawBG(t);
 scenes.forEach(sc=>{const vis=t>=sc.start-.001&&t<=sc.end+.001;sc.g.style.display=vis?'block':'none';if(!vis)return;
  const fi=sc.start<=.01?0:.25,fo=sc.i===NS-1?0:.3;const o=Math.min(fi?cl((t-sc.start)/fi):1,fo?cl((sc.end-t)/fo):1);sc.g.style.opacity=o;
  const cameraStyles={comparison:'push',error:'push',data:'pan-left',terminal:'pan-right',network:'float',ai_model:'pullback',app_ui:'pan-left',device:'pan-right',security:'push',workflow:'float'};
  const cameraStyle=sc.spec.cameraStyle||cameraStyles[sc.spec.semantic?.category]||(sc.i%2?'pan-left':'pan-right');
  const camera=ENG.util.cameraMotion((t-sc.start)/Math.max(.001,sc.end-sc.start),sc.spec.cameraZoom??.025,sc.spec.cameraDrift??8,cameraStyle,sc.i%2?-1:1);
  sc.g.style.transform='translate('+camera.x.toFixed(2)+'px,'+camera.y.toFixed(2)+'px) scale('+camera.scale.toFixed(4)+')';
  sc.depthNodes.forEach(layer=>{const d=ENG.util.depthParallax(layer.depth,camera);layer.node.style.transform=`translate(${d.x.toFixed(2)}px,${d.y.toFixed(2)}px) scale(${d.scale.toFixed(4)})`;});
  const transitionStyles={data:'wipe-left',terminal:'wipe-up',app_ui:'wipe-right',workflow:'wipe-down',network:'wipe-left',comparison:'wipe-right'};
  const transitionStyle=sc.spec.transitionStyle||transitionStyles[sc.spec.semantic?.category]||(sc.i%2?'wipe-left':'wipe-right');
  sc.g.style.clipPath=sc.i===0?'inset(0)':ENG.util.sceneTransition((t-sc.start)/.32,transitionStyle);
  sc.upd.forEach(f=>{try{f(t);}catch(e){if(window.__errors.length<20)window.__errors.push('runtime '+sc.id+': '+e.message);}});});
 updCap(t);updHL(t);};
window.__scenes=()=>scenes.map(s=>({id:s.id,start:s.start,end:s.end,lines:[s.a,s.b]}));
window.__registry=()=>({elements:Object.keys(ENG.els),macros:Object.keys(ENG.macros),icons:Object.keys(ENG.icons),formats:Object.keys(FM),anims:{in:Object.keys(ENG.anims.in),out:Object.keys(ENG.anims.out),loop:Object.keys(ENG.anims.loop)}});
/* ---- lint: layout problems at time t ---- */
window.__lint=function(t){window.seek(t);const out=[],rr=n=>n.getBoundingClientRect(),capR=capIdx>=0?rr(cap.querySelector('.capin')):null,hlR=(hlIdx>=0)?rr(hl):null;const M=24;
 scenes.forEach(sc=>{if(sc.g.style.display==='none')return;[...sc.g.children].forEach(n=>{
  let op=1,p=n;while(p&&p!==sc.g.parentNode){op*=parseFloat(getComputedStyle(p).opacity||1);p=p.parentNode;}if(op<.5||getComputedStyle(n).visibility==='hidden')return;
  const r=rr(n),k=n.dataset.k||'deco';if(k==='deco'||k==='shape')return;if(r.width<2||r.height<2)return;
  if(r.left<M-1||r.top<M-1||r.right>L.W-M+1||r.bottom>L.H-M+1)out.push({t,scene:sc.id,issue:'خارج حدود الإطار',kind:k});
  if(capR&&r.bottom>capR.top+4&&r.top<capR.bottom-4&&r.right>capR.left&&r.left<capR.right&&k!=='bg')out.push({t,scene:sc.id,issue:'يتداخل مع الترجمة',kind:k});
  if(hlR&&r.top<hlR.bottom-4&&r.bottom>hlR.top+4&&r.right>hlR.left&&r.left<hlR.right)out.push({t,scene:sc.id,issue:'يتداخل مع العنوان',kind:k});
  if(k==='text'){const fs=parseFloat(getComputedStyle(n).fontSize)*L.k;if(fs<30)out.push({t,scene:sc.id,issue:'نص صغير جدًا ('+Math.round(fs)+'px)',kind:k});}});});
 return out;};
})();
