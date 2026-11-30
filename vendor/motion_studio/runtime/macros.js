'use strict';
/* Macros: high-level scene patterns that expand into elements. Scene spec fields are the macro props. */
(function(){
const M=ENG.macros,RTL=ENG.IN.dir!=='ltr';
M['big-text']=s=>[
 ...(s.icon?[{type:'icon',name:s.icon,size:s.iconSize||220,bg:'circle',color:s.color||'c1',y:s.text?-130:0,at:'S+0.1',in:'elastic',loop:'float'}]:[]),
 ...(s.text?[{type:'text',text:s.text,size:s.size||80,w:900,y:s.icon?190:0,at:'S+0.35',in:'slide-up'}]:[])];
M.steps=s=>[{type:'list',mode:'steps',items:s.items,at:s.at||'S+0.2',stagger:s.stagger,y:s.y||0}];
M.pipeline=s=>[{type:'list',mode:'pipeline',items:s.items,at:s.at||'S+0.2',stagger:s.stagger,y:s.y||0}];
M.chips=s=>[{type:'list',mode:'chips',items:s.items,at:s.at||'S+0.2',stagger:s.stagger,y:s.y||0}];
M.compare=s=>{const bad=s.bad||{},good=s.good||{};
 const card=(o,y,c)=>({type:'card',w:780,h:300,y,radius:56,at:o.at,children:[{type:'icon',name:o.icon||'x',size:110,color:c,y:-50,in:'none'},{type:'text',text:o.text||'',size:50,y:80,in:'none'}]});
 return[card({...bad,at:bad.at||'S+0.1'},-210,'c3'),{type:'shape',w:780,h:300,y:-210,radius:56,fill:'bg1',opacity:.55,at:s.strikeAt||'S+1',in:'fade'},
  /* Keep the rejection mark on the icon zone; a full-card stamp obscures the explanatory label. */
  {type:'stamp',kind:'x',size:150,y:-260,at:s.strikeAt||'S+1'},
  card({...good,at:good.at||'S+2'},190,'c2'),{type:'stamp',kind:'check',size:90,x:RTL?250:-250,y:140,at:good.at||'S+2'}];};
M.roadmap=s=>{const it=s.items||[],n=it.length,sp=n>1?Math.min(320,760/(n-1)):0,span=(n-1)*sp,out=[];
 const xs=it.map((_,i)=>(RTL?1:-1)*(span/2-i*sp));
 for(let i=0;i<n-1;i++)out.push({type:'line',from:[xs[i],0],to:[xs[i+1],0],color:it[i+1].color||'c1',at:it[i+1].at?`${it[i+1].at}-0.5`:`S+${i+1}`,dur:.6});
 it.forEach((o,i)=>{out.push({type:'icon',name:o.icon||'star',size:110,bg:'circle',color:o.color||['c3','c2','c1','c4'][i%4],x:xs[i],y:0,at:o.at||`S+${i*.8}`,in:'elastic'});
  out.push({type:'text',text:o.text||'',size:42,x:xs[i],y:170,at:o.at||`S+${i*.8}`,in:'fade',w:Math.max(260,sp-20)});});return out;};
M.orbit=s=>{const items=s.items||[],r=s.radius||330,out=[{type:'shape',shape:'circle',w:r*2,h:r*2,border:'tx',dashed:true,bw:3,opacity:.25,at:'S+0.1',in:'fade',loop:{name:'spin',speed:6}},
  s.center&&s.center.type?s.center:{type:'orb',size:230,at:'S+0.1'}];
 items.forEach((ic,i)=>out.push({type:'icon',name:ic,size:64,bg:'card',color:['c1','c2','c3','c4','tx'][i%5],at:`S+${.5+i*.28}`,loop:{name:'orbit',r,speed:s.speed||.7,phase:i*6.2832/items.length}}));return out;};
M.showcase=s=>[{type:'image',src:s.src,frame:s.frame||'phone',w:s.w,h:s.h,scale:s.scale||1.1,at:s.at||'S+0.1',zoom:s.zoom,
  children:(s.highlights||[]).map(h=>({type:'highlight',...h,in:'pop'}))}];
M.cta=s=>{const sendAt=s.sendAt||'E-1.2';return[
 {type:'glow',color:'c3',size:700,y:-240,strength:.35,at:'S',in:'fade'},
 {type:'icon',name:s.icon||'bulb',size:s.iconSize||300,color:'c3',y:-230,at:'S+0.1',in:'elastic',loop:'float',until:s.moveAt,out:'shrink'},
 {type:'input',w:900,h:160,y:250,text:s.typed||'',at:s.inputAt||'S+0.6',in:'slide-up',typeAt:s.typeAt||'S+1.1',sendAt,until:`${sendAt}+0.5`,out:'slide-up'},
 {type:'card',w:480,h:520,radius:60,y:-60,at:`${sendAt}+0.6`,in:'elastic',children:[
  {type:'shape',w:200,h:26,radius:13,fill:'tx',opacity:.35,x:-90,y:-210,in:'none'},{type:'gauge',size:360,value:.64,color:'c3',y:-70,in:'none',at:`${sendAt}+0.7`},
  {type:'shape',w:380,h:20,fill:'c2',y:90,in:'none'},{type:'shape',w:260,h:20,fill:'c1',y:140,in:'none'},{type:'shape',w:170,h:20,fill:'tx',y:190,in:'none'}]},
 {type:'text',text:s.result||'',size:72,color:'c3',y:310,at:`${sendAt}+1.0`,in:'slide-up'},
 {type:'burst',color:'c3',y:-60,at:`${sendAt}+0.6`}];};

/* ---- semantic scenes: app UI, terminal, devices and data ---- */
M['app-ui']=s=>[{type:'phone',x:0,y:0,at:'S+0.1',in:'slide-up',children:[
 {type:'shape',w:300,h:72,fill:'c1',radius:22,y:-300,in:'none'},
 {type:'text',text:s.appTitle||'لوحة التطبيق',size:28,w:280,y:-300,in:'none'},
 {type:'shape',w:300,h:110,fill:'bg1',border:'c1',radius:22,y:-190,in:'fade'},
 {type:'text',text:s.primary||'الحالة: متصل',size:25,w:270,y:-190,in:'none'},
 {type:'list',mode:'chips',w:320,rowH:76,size:25,items:s.items||[{text:'الإعدادات',icon:'gear'},{text:'الملف الشخصي',icon:'user'},{text:'الإشعارات',icon:'bell'}],y:40,at:'S+0.5',stagger:.25},
 {type:'gauge',size:230,value:.82,color:'c2',y:300,at:'S+1.1',in:'fade'}
]}];
M.terminal=s=>[{type:'glow',color:'c2',size:720,strength:.16,y:0,at:'S',in:'fade'},
 {type:'terminal',w:900,h:510,size:29,cps:30,lines:s.lines||[{t:'$ zoro --diagnose',color:'c2'},{t:'جاري تحليل النظام...'},{t:'تم فحص المكونات بنجاح',color:'c2'},{t:'النتيجة: جاهز للتشغيل',color:'c3'}],at:'S+0.2',in:'slide-up',y:30}];
M.device=s=>[{type:'phone',x:0,y:0,at:'S+0.1',in:'elastic',children:[
 {type:'shape',w:300,h:510,fill:'bg1',border:'c1',radius:32,y:0,in:'none'},
 {type:'icon',name:s.icon||'cpu',size:130,bg:'circle',color:'c3',y:-155,in:'elastic'},
 {type:'text',text:s.deviceTitle||'جهاز ذكي',size:32,w:290,y:5,in:'slide-up'},
 {type:'gauge',size:240,value:.76,color:'c2',y:190,at:'S+0.7',in:'fade'}
]}];
M.data=s=>[{type:'bars',w:760,gap:115,size:31,items:s.items||[
 {label:'البيانات',value:.82,color:'c1'},
 {label:'الدقة',value:.68,color:'c2'},
 {label:'التحسن',value:.91,color:'c3'}],at:'S+0.25',in:'slide-up',y:-90},
 {type:'counter',from:0,to:s.value||91,suffix:'%',size:100,color:'c3',at:'S+0.8',x:0,y:300,in:'pop'},
 {type:'text',text:s.disclaimer||'قيم توضيحية وليست نتائج فعلية',size:36,color:'tx',at:'S+1.0',x:0,y:465,in:'fade',w:940}];

/* Connected data-flow scene: packets travel between system stages. */
M['network-flow']=s=>{const defaults=[{text:'مصدر البيانات',icon:'database',color:'c1'},{text:'الخادم',icon:'server',color:'c2'},{text:'المعالجة',icon:'cpu',color:'c3'},{text:'النتيجة',icon:'check-circle',color:'c2'}],items=(s.items||defaults).slice(0,4),xs=items.length===4?[-330,-110,110,330]:items.map((_,i)=>-330+i*(660/Math.max(1,items.length-1))),out=[];
 for(let i=0;i<items.length-1;i++)out.push({type:'flow',from:[xs[i]+88,0],to:[xs[i+1]-88,0],color:items[i+1].color||'c2',packets:2,flowDur:s.flowDur||1.45,flowAt:`S+${.65+i*.35}`,at:'S+0.2',in:'fade'});
 items.forEach((it,i)=>out.push({type:'card',w:176,h:210,x:xs[i],y:0,radius:30,border:it.color||'c1',at:`S+${.2+i*.35}`,in:'slide-up',children:[{type:'icon',name:it.icon||'circle-dot',size:68,color:it.color||'c1',y:-38,in:'none'},{type:'text',text:it.text||`مرحلة ${i+1}`,size:27,w:158,y:62,in:'none'}]}));
 return out;};

M.outro=s=>[{type:'glow',color:'c1',size:760,strength:.3,y:-30,in:'fade'},
 ...(s.logo&&s.logo.src?[{type:'logo',...s.logo,y:-150,at:'S+0.1'}]:[]),
 ...(s.title?[{type:'text',text:s.title,size:68,y:-20,at:'S+0.35',in:'slide-up',w:940}]:[]),
 ...(s.subtitle?[{type:'text',text:s.subtitle,size:36,color:'mu',y:105,at:'S+0.7',in:'fade',w:900}]:[]),
 {type:'burst',color:'c3',y:-20,at:'S+0.3'}];

/* Optional original AI stills are a backdrop layer; existing scene macros remain the foreground. */
const withArt = render => s => {
 const elements = render(s) || [];
 if (!s.art) return elements;
 return [{
  type:'image',src:s.art,w:860,h:650,y:-55,opacity:.36,
  at:'S+0.12',in:'fade',out:'fade',
  zoom:{from:1.02,to:1.14},zoomUntil:'E-0.35',
  loop:{name:'float',amp:7,speed:1.15}
 },...elements];
};
['compare','pipeline','chips','steps','orbit','app-ui','terminal','device','data','network-flow'].forEach(k=>{
 if(M[k]) M[k]=withArt(M[k]);
});

})();
