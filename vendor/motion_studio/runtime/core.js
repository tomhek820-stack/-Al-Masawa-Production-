'use strict';
/* Motion Engine runtime core: helpers, easing, cues, animation presets. Pure function of time t. */
(function(){
const IN=window.__INPUT__;
const ENG=window.ENG={els:{},macros:{},anims:{in:{},out:{},loop:{}},icons:{},util:{},IN};
const cl=(x,a=0,b=1)=>x<a?a:x>b?b:x;
const E={lin:x=>x,out:x=>1-Math.pow(1-x,3),in:x=>x*x*x,io:x=>x<.5?4*x*x*x:1-Math.pow(-2*x+2,3)/2,
 back:x=>{const c=1.70158;return 1+(c+1)*Math.pow(x-1,3)+c*Math.pow(x-1,2)},
 el:x=>x<=0?0:x>=1?1:Math.pow(2,-10*x)*Math.sin((x*10-.75)*2.0943951)+1};
const P=(t,a,d,f)=>(f||E.out)(cl((t-a)/d));
const lerp=(a,b,k)=>a+(b-a)*k;
function mk(p,c,css,h){const d=document.createElement('div');if(c)d.className=c;if(css)Object.assign(d.style,css);if(h!=null)d.innerHTML=h;p.appendChild(d);return d;}
const colors=IN.theme.colors;
const col=x=>(x&&colors[x])||x;
const alpha=(c,a)=>{c=col(c);return(c&&c[0]==='#'&&c.length===7)?c+Math.round(a*255).toString(16).padStart(2,'0'):c;};
function T(e,x,y,s,r,o){e.style.transform=`translate(${x.toFixed(2)}px,${y.toFixed(2)}px) translate(-50%,-50%) rotate(${r.toFixed(2)}deg) scale(${s})`;e.style.opacity=o;e.style.visibility=o<.01?'hidden':'visible';}
/* ---- cues: seconds from scene start | "S" "E" | "L3" "L3e" | "W3.2" "W3.2e", each with optional +/-offset ---- */
const TS=IN.timing;
const strip=s=>s.replace(/[\u064B-\u065F\u0670\u0640]/g,'').replace(/[\u2026.:\u060C!?\u061F]/g,' ').replace(/\s+/g,' ').trim();
const WORDS=IN.lines.map(s=>(IN.captions&&IN.captions.diacritics?s.replace(/[\u2026.:\u060C]/g,' ').replace(/\s+/g,' ').trim():strip(s)).split(' '));
const WT=WORDS.map((ws,i)=>{const [s,e]=TS[i];const w=ws.map(x=>x.length+.6),tot=w.reduce((a,b)=>a+b,0);let c=0;return w.map(x=>{const a=s+(e-s)*c/tot;c+=x;return [a,s+(e-s)*c/tot];});});
const CUE_RE=/^(?:(S|E)|([LW])(\d+)(?:\.(\d+))?(e)?)((?:[+-]\d*\.?\d+)*)$/;
function cue(c,sc,dflt){
 if(c==null)c=dflt==null?0:dflt;
 if(typeof c==='number')return sc.start+c;
 const m=String(c).match(CUE_RE);if(!m)throw new Error('cue غير صالح: '+c);
 let base;
 if(m[1]==='S')base=sc.start;else if(m[1]==='E')base=sc.end;
 else{const li=+m[3]-1;if(!TS[li])throw new Error('cue يشير إلى سطر غير موجود: '+c);
  if(m[2]==='L')base=m[5]?TS[li][1]:TS[li][0];
  else{const w=WT[li][+m[4]||0];if(!w)throw new Error('cue يشير إلى كلمة غير موجودة: '+c);base=m[5]?w[1]:w[0];}}
 return base+(m[6]?(m[6].match(/[+-]\d*\.?\d+/g)||[]).reduce((a,b)=>a+parseFloat(b),0):0);
}
/* ---- animation presets ---- */
const Z=(o)=>Object.assign({dx:0,dy:0,s:1,r:0,o:1},o);
const AI=ENG.anims.in,AO=ENG.anims.out,AL=ENG.anims.loop;
AI.none=p=>Z({o:p>0?1:0});
AI.fade=p=>Z({o:E.out(p)});
AI.pop=p=>Z({s:E.back(p),o:cl(p*5)});
AI.elastic=p=>Z({s:E.el(p),o:cl(p*5)});
AI.zoom=p=>Z({s:.6+.4*E.out(p),o:cl(p*3)});
AI['slide-up']=p=>Z({dy:(1-E.out(p))*100,o:cl(p*3)});
AI['slide-down']=p=>Z({dy:-(1-E.out(p))*100,o:cl(p*3)});
AI['slide-left']=p=>Z({dx:-(1-E.out(p))*140,o:cl(p*3)});
AI['slide-right']=p=>Z({dx:(1-E.out(p))*140,o:cl(p*3)});
AI.spin=p=>Z({s:E.back(p),r:(1-E.out(p))*-120,o:cl(p*4)});
AI.type=p=>Z({o:p>0?1:0});
AI.draw=p=>Z({o:p>0?1:0});
AO.fade=q=>Z({o:1-q});
AO['slide-up']=q=>Z({dy:-q*90,o:1-q});
AO['slide-down']=q=>Z({dy:q*90,o:1-q});
AO['slide-left']=q=>Z({dx:-q*140,o:1-q});
AO['slide-right']=q=>Z({dx:q*140,o:1-q});
AO.shrink=q=>Z({s:1-.7*q,o:1-q});
AO.none=q=>Z({o:q>=1?0:1});
AL.float=(tl,o)=>Z({dy:Math.sin(tl*(o.speed||2))*(o.amp||8)});
AL.pulse=(tl,o)=>Z({s:1+(o.amp||.05)*Math.sin(tl*(o.speed||3))});
AL.spin=(tl,o)=>Z({r:tl*(o.speed||40)});
AL.wiggle=(tl,o)=>Z({r:Math.sin(tl*(o.speed||4))*(o.amp||4)});
AL.orbit=(tl,o)=>{const a=tl*(o.speed||.7)+(o.phase||0);return Z({dx:Math.cos(a)*(o.r||250),dy:Math.sin(a)*(o.r||250)*(o.squash||1)});};
const cameraMotion=(progress,zoom=0.025,drift=8,style='push',direction=1)=>{
 const p=cl(progress),e=E.io(p),wave=Math.sin(p*Math.PI),dir=direction<0?-1:1;
 if(style==='pan-left')return{scale:1+zoom*.35*e,x:-dir*drift*2*(e-.5),y:wave*drift*.45};
 if(style==='pan-right')return{scale:1+zoom*.35*e,x:dir*drift*2*(e-.5),y:wave*drift*.45};
 if(style==='pullback')return{scale:1+zoom*(1-e),x:0,y:wave*drift*.6};
 if(style==='float')return{scale:1+zoom*.35*wave,x:Math.sin(p*2*Math.PI)*drift*.7,y:wave*drift};
 return{scale:1+zoom*e,x:0,y:wave*drift};
};
const depthParallax=(depth,camera={})=>{
 const factors={far:.55,mid:.9,near:1.25},f=factors[depth]??factors.mid;
 const zoom=(Number(camera.scale)||1)-1;
 return{x:(Number(camera.x)||0)*(f-1),y:(Number(camera.y)||0)*(f-1),scale:1+zoom*(f-1)};
};
const sceneTransition=(progress,style='wipe-left')=>{
 const p=cl(progress),v=(100*(1-E.io(p))).toFixed(2)+'%';
 if(p>=1)return'inset(0)';
 if(style==='wipe-right')return'inset(0 0 0 '+v+')';
 if(style==='wipe-up')return'inset(0 0 '+v+' 0)';
 if(style==='wipe-down')return'inset('+v+' 0 0 0)';
 return'inset(0 '+v+' 0 0)';
};
const flowPoint=(from,to,progress)=>{const k=cl(Number(progress)||0);return{x:lerp(Number(from[0])||0,Number(to[0])||0,k),y:lerp(Number(from[1])||0,Number(to[1])||0,k)};};
const depthParticle=(index,t,width,height,layer=0)=>{
 const z=Math.max(0,Math.min(2,layer)),seed=index+1;
 const bx=((Math.sin(seed*127.1+z*311.7)*43758.5453)%1+1)%1;
 const by=((Math.sin(seed*269.5+z*183.3)*24634.6345)%1+1)%1;
 const speed=[.010,.022,.038][z],drift=[5,11,19][z];
 const x=bx*width+Math.sin(t*(.35+z*.22)+seed*1.7)*drift;
 const y=((by*height+t*height*speed)%(height+24)+height+24)%(height+24)-12;
 return{x,y,radius:[.9,1.55,2.35][z],alpha:[.10,.16,.22][z]*(.72+.28*Math.sin(t*.8+seed)),layer:z};
};
Object.assign(ENG.util,{cl,E,P,lerp,mk,col,alpha,T,cue,TS,WORDS,WT,strip,Z,cameraMotion,depthParticle,sceneTransition,depthParallax,flowPoint});
/* ---- element construction: wraps every element with entrance / exit / loop animation ---- */
function build(spec,parent,sc){
 const def=ENG.els[spec.type];if(!def)throw new Error('نوع عنصر غير معروف: "'+spec.type+'"');
 const defaults={image:'far',phone:'mid',card:'mid',terminal:'mid',code:'mid',orb:'near',icon:'near',stamp:'near',burst:'near',highlight:'near'};
 const depth=spec.depth===false?null:(spec.depth||defaults[spec.type]||null);
 let elementParent=parent,depthNode=null;
 if(depth&&parent===sc.g){
  if(!['far','mid','near'].includes(depth))throw new Error('عمق عنصر غير معروف: '+depth);
  depthNode=mk(parent,'',{position:'absolute',left:'50%',top:'50%',width:'0',height:'0',transformOrigin:'center center',pointerEvents:'none'});
  elementParent=depthNode;
  sc.depthNodes.push({node:depthNode,depth});
 }
 const r=def.build(spec,elementParent,sc)||{};const node=r.node;
 const at=cue(spec.at,sc,0)+(spec.delay||0),dur=spec.dur??def.dur??.5;
 const inA=spec.in||def.in||'pop',outA=spec.out||'fade';
 if(!AI[inA])throw new Error('حركة دخول غير معروفة: '+inA);if(!AO[outA])throw new Error('حركة خروج غير معروفة: '+outA);
 const until=spec.until!=null?cue(spec.until,sc):Infinity,outDur=spec.outDur??.35;
 const lp=typeof spec.loop==='string'?{name:spec.loop}:(spec.loop||null);
 if(lp&&!AL[lp.name])throw new Error('حركة متكررة غير معروفة: '+lp.name);
 const bx=spec.x||0,by=spec.y||0,bs=spec.scale??1,br=spec.rot||0,bo=spec.opacity??1;
 sc.upd.push(t=>{
  const tl=t-at,p=cl(tl/dur),q=Number.isFinite(until)?cl((t-until)/outDur):0;
  const a=AI[inA](p);let x=bx+a.dx,y=by+a.dy,s=bs*a.s,rot=br+a.r,o=a.o*bo;
  if(q>0){const b=AO[outA](q);x+=b.dx;y+=b.dy;s*=b.s;o*=b.o;}
  if(lp&&tl>0){const l=AL[lp.name](tl,lp);x+=l.dx;y+=l.dy;s*=l.s;rot+=l.r;}
  if(t<at)o=0;
  T(node,x,y,s,rot,o);
  if(r.upd&&o>0)r.upd(t,Math.max(0,tl),p);
 });
 return r;
}
function buildKids(list,parent,sc){(list||[]).forEach(s=>build(s,parent,sc));}
ENG.build=build;ENG.buildKids=buildKids;
})();
