/* Films the site for the trailer, frame by frame, in step with the song. Needs playwright (or playwright-core and an installed Edge/Chrome).
   node film_site.js <p|d> <scene> [scale=1] [every=1]      p = phone, d = desktop, scale 1 = made for 1080p, 2 = 4K */
let pw;try{pw=require('playwright')}catch(_){pw=require('playwright-core')}const {chromium}=pw;const fs=require('fs'),path=require('path'),http=require('http');
const [,,fmt,name,scale='1',every='1']=process.argv;const P=fmt==='p',B=60/70,OFF=26.571428;      // song position = trailer time + OFF
const W=P?390:1280,H=P?844:720,DPR=(P?1080/390:1.5)*+scale,ROOT=path.resolve(__dirname,'../..'),OUT=path.join(process.env.TRAILER_WORK||path.join(__dirname,'work'),'foot',fmt,name);
const T={html:'text/html',js:'text/javascript',css:'text/css',webp:'image/webp',m4a:'audio/mp4',woff2:'font/woff2',svg:'image/svg+xml',png:'image/png',jpg:'image/jpeg'};
const srv=http.createServer((q,r)=>{let f=path.join(ROOT,decodeURIComponent(q.url.split('?')[0]));if(/[\\/]$/.test(f))f=path.join(f,'index.html');if(!f.startsWith(ROOT)){r.writeHead(403);return r.end()}fs.readFile(f,(e,d)=>{if(e){r.writeHead(404);return r.end()}r.writeHead(200,{'content-type':T[f.split('.').pop()]||'application/octet-stream','cache-control':'no-store'});r.end(d)})});
const smooth=`const ss=(a,b,x)=>{x=Math.min(1,Math.max(0,(x-a)/(b-a)));return x*x*(3-2*x)},mix=(a,b,t)=>a+(b-a)*t,eio=x=>{x=Math.min(1,Math.max(0,x));return x<.5?4*x*x*x:1-Math.pow(2-2*x,3)/2};const B=${B},P=${P},W=${W},H=${H};
const top=id=>document.getElementById(id).getBoundingClientRect().top+scrollY,to=y=>scrollTo({top:y,behavior:'instant'});
const ptr=(x,y,down)=>{const p=A.pointer;p.x=x;p.y=y;p.seen=true;p.t=A.now;p.down=!!down;window.__ptr=[x/W,y/H,down?1:0]};window.__ptr=null;`;
/* t0: trailer time of the first frame, d: seconds, pre: warm-up seconds before the first frame, on: song running during warm-up */
const SC={
 // the button that starts it all
 press:{t0:7.714286,d:3.428572,on:false,init:`to(0)`,f:`const b=document.querySelector('.pp').getBoundingClientRect(),x=b.left+b.width/2,y=b.top+b.height/2,k=eio((u-.55)/1.05);
   ptr(mix(P?W*.62:W*.3,x,k),mix(H*.42,y,k),u>2*B-.05&&u<2*B+.16);if(!window.__on&&u>=2*B)__play(true);`},
 // match cut out of the drop: clean page, then it freezes over on the kick
 home:{t0:17.2,d:4.35,on:true,pre:1.6,init:`to(0);A.shards.list.forEach(c=>{c.at0=c.at;c.at=9})`,f:`if(!window.__ice&&t>=18-.001){window.__ice=1;A.shards.list.forEach(c=>{c.at=c.at0});A.hit('start');A.hit('drop')}if(window.__ice&&!window.__d2&&t>=18+2.5*B){window.__d2=1;A.hit('drop')}`},
 // close-ups, only a part of the screen but with many more pixels
 pressx:{t0:7.714286,d:3.428572,on:false,clip:P?[0,0,150,267]:[0,0,300,169],dpr:P?7.2:6.4,cap:1.2,init:`to(0)`,f:`const b=document.querySelector('.pp').getBoundingClientRect(),x=b.left+b.width/2,y=b.top+b.height/2,k=eio((u-.55)/1.05);
   ptr(mix(P?W*.62:W*.3,x,k),mix(H*.42,y,k),u>2*B-.05&&u<2*B+.16);if(!window.__on&&u>=2*B)__play(true);`},
 meltx:{t0:23.142857,d:1.85,on:true,pre:1.2,clip:P?[0,'w-70',390,270]:[0,'w-60',1280,340],dpr:P?5.6:2.6,cap:1.5,init:`const w=document.querySelector('.track .word').getBoundingClientRect();to(scrollY+w.top-H*(P?.36:.22));document.querySelector('.track .word')._melt.opt.year=()=>1979`,f:`const r=document.querySelector('.track .word').getBoundingClientRect(),k=Math.min(1,Math.max(0,(u+.05)/1.30));ptr(mix(r.left-W*.02,r.right+W*.10,k),r.top+r.height*(.56+.10*Math.sin(k*8)),1);`},
 // a finger through the ice
 touch:{t0:21.428571,d:1.85,on:true,pre:1.6,init:`to(0)`,pref:`if(!window.__d&&u>-1.2){window.__d=1;A.hit('drop')}`,f:`
   const K=P?[[0,.13,.09],[.30,.10,.50],[.62,.11,.90],[.857,.40,.965],[1.10,.88,.92],[1.35,.92,.50],[1.62,.87,.10],[1.85,.80,.06]]:[[0,.10,.13],[.30,.030,.45],[.60,.075,.88],[.857,.40,.965],[1.10,.92,.88],[1.35,.972,.48],[1.62,.90,.13],[1.85,.84,.11]];
   let n=0;while(n<K.length-2&&u>K[n+1][0])n++;const a=K[Math.max(0,n-1)],b=K[n],c=K[n+1],d=K[Math.min(K.length-1,n+2)],q=Math.min(1,(u-b[0])/(c[0]-b[0])),cr=i=>.5*(2*b[i]+(c[i]-a[i])*q+(2*a[i]-5*b[i]+4*c[i]-d[i])*q*q+(3*b[i]-a[i]-3*c[i]+d[i])*q*q*q);ptr(cr(1)*W,cr(2)*H,1);`},
 // the word melts under it and freezes again
 melt:{t0:23.142857,d:1.85,on:true,pre:1.2,init:`const w=document.querySelector('.track .word').getBoundingClientRect();to(scrollY+w.top-H*(P?.36:.22));document.querySelector('.track .word')._melt.opt.year=()=>1979`,f:`const r=document.querySelector('.track .word').getBoundingClientRect(),k=Math.min(1,Math.max(0,(u+.05)/1.30));ptr(mix(r.left-W*.02,r.right+W*.10,k),r.top+r.height*(.56+.10*Math.sin(k*8)),1);`},
 // four beats, four flashes
 flash:{t0:24.857143,d:3.5,on:true,pre:1.3,init:`document.getElementById('photos').scrollIntoView({behavior:'instant'});to(top('photos')-H*.6)`,pref:`if(u>-.5)to(top('photos')-H*.44)`,
   f:`if(!window.__go){window.__go=1;to(top('photos'))}const n=Math.floor(u/B+1e-6),at=[[.55,.36],[.40,.45],[.62,.40],[.47,.34]][Math.min(3,n)],nx=[[.55,.36],[.40,.45],[.62,.40],[.47,.34],[.47,.34]][Math.min(4,n+1)],q=ss(.45,.95,u/B-n);
      if(n!==window.__n&&n<4){window.__n=n;if(n>0||A.flash.i<0)A.flash.go(window.PICK[n],at[0]*W,at[1]*H)}ptr(mix(at[0],nx[0],q)*W,mix(at[1],nx[1],q)*H,u/B-n<.2);`},
 // one light for every address
 lights:{t0:28.285714,d:1.85,on:true,pre:1.2,init:`to(top('subscribe')-H)`,f:`if(!window.__go){window.__go=1;to(top('subscribe'))}
   const i=document.querySelector('#subform input'),b=document.querySelector('#subform button'),r=b.getBoundingClientRect(),m='you@example.com',k=Math.min(m.length,Math.max(0,Math.floor((u-.12)/.045)));i.value=m.slice(0,k);
   const q=eio((u-.35)/.45);ptr(mix(r.left-W*.25,r.left+r.width*.5,q),mix(r.top+H*.16,r.top+r.height*.5,q),u>B-.03&&u<B+.14);if(!window.__s&&u>=B){window.__s=1;b.click()}`},
 // the eight names
 eight:{t0:30,d:1.85,on:true,pre:1.2,init:`to(top('eight')-H*(P?.55:.6))`,f:`const y0=top('eight')-H*(P?.62:.62),y1=top('eight')+document.getElementById('eight').offsetHeight-H*(P?.86:.92);const k=u/1.75,e=(Math.floor(k*4)+Math.pow(k*4%1,.32))/4;to(mix(y0,y1,Math.min(1,e)));ptr(W*.5,H*(.72-.1*(k*4%1)),k*4%1<.5)`},
 // pause: all of it comes down
 pause:{t0:33.857143,d:5.3,on:true,pre:2.4,init:`to(0)`,pref:`if(!window.__d&&u>-1.6){window.__d=1;A.hit('drop')}`,f:`const b=document.querySelector('.pp').getBoundingClientRect(),x=b.left+b.width/2,y=b.top+b.height/2,k=eio(u/.8),o=ss(1.5,2.4,u);
   if(o<1)ptr(mix(mix(W*.62,x,k),W*.3,o),mix(mix(H*.4,y,k),H*.3,o),u>B-.05&&u<B+.16);A.shards&&(A.shards.surge=Math.max(A.shards.surge,u<B?1:0));if(window.__on&&u>=B)__play(false);`},
 // bits for the fast part
 name:{t0:31.714286,d:.95,on:true,pre:1.2,init:`to(0)`,f:`const r=document.querySelector('#name').getBoundingClientRect(),k=eio(u/.8);ptr(mix(r.left-20,r.right+20,k),r.top+r.height*(P?.3+.4*Math.sin(k*3):.5),1)`},
 seek:{t0:31.714286,d:.95,on:true,pre:1.2,init:`to(top('music')-H*.12)`,f:`const k=eio(u/.8);window.__song=${31.714+26.571}+60*k;ptr(W*(.45+.5*k),H*(P?.085:.10),1)`},
 whisk:{t0:31.714286,d:.95,on:true,pre:1.2,init:`to(0)`,f:`const T=A.tiger;if(!window.__w){window.__w=1}const n=Math.floor(u/.14);if(n!==window.__k){window.__k=n;T.pluck(n%6,(n%2?-1:1)*150)}ptr(W*(.2+.6*Math.abs(Math.sin(u*4))),H*(P?.50:.56),1)`},
 end:{t0:31.714286,d:.95,on:true,pre:1.2,init:`to(1e6)`,f:`if(!window.__w&&u>.02){window.__w=1;A.tiger.flash=1;A.tiger.roar=.9}`},
 scroll:{t0:31.714286,d:1.4,on:true,pre:1.2,init:`to(0)`,f:`const M=document.documentElement.scrollHeight-H;to(M*eio(u/1.3));ptr(W*.5,H*(.7-.35*(u*3%1)),1)`},
};
(async()=>{
await new Promise(r=>srv.listen(0,'127.0.0.1',r));const s=SC[name],R=(s.dpr||DPR/ +scale)*+scale,b=await chromium.launch(process.platform==='linux'?{args:['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--autoplay-policy=no-user-gesture-required']}:{channel:process.env.BROWSER_CHANNEL||'msedge',args:['--ignore-gpu-blocklist','--enable-gpu','--autoplay-policy=no-user-gesture-required']});
const c=await b.newContext({viewport:{width:W,height:H},deviceScaleFactor:R,hasTouch:P,isMobile:P});const p=await c.newPage();
p.on('console',m=>{if(['error','warning'].includes(m.type())&&!/GPU stall|swiftshader|fallback/i.test(m.text()))console.log('LOG',m.text().slice(0,300))});p.on('pageerror',e=>console.log('ERR',e.message));
let count=9;await p.route('**script.google.com**',r=>r.fulfill({json:r.request().method()==='POST'?{ok:true,count:++count}:{count}}));await p.route('**open-meteo**',r=>r.fulfill({json:{current:{temperature_2m:9}}}));await p.route('**i.scdn.co**',r=>r.abort());
await p.addInitScript(()=>{let z=7;Math.random=()=>{z|=0;z=z+0x6D2B79F5|0;let t=Math.imul(z^z>>>15,1|z);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
 const G=WebGL2RenderingContext.prototype,gl_=G.getUniformLocation,want=/^u(Jaw|Brow|Snarl|Nod|Punch|Look|Org|S|Shake)$/;window.__u={};G.getUniformLocation=function(p,n){const l=gl_.call(this,p,n);if(l&&want.test(n))l.__n=n;return l};const u1=G.uniform1f,u2=G.uniform2f;G.uniform1f=function(l,a){if(l&&l.__n)window.__u[l.__n]=a;return u1.call(this,l,a)};G.uniform2f=function(l,a,b){if(l&&l.__n)window.__u[l.__n]=[a,b];return u2.call(this,l,a,b)};
 window.__cb=[];window.__t=1000;window.requestAnimationFrame=f=>{window.__cb.push(f);return 1};window.__step=ms=>{window.__t+=ms;const c=window.__cb;window.__cb=[];for(const f of c)f(window.__t)}});
await p.goto(`http://127.0.0.1:${srv.address().port}/`);await p.waitForTimeout(700);
await p.evaluate(cap=>{const o=A.fitCanvas;A.fitCanvas=(c,m)=>{A.quality=1;return o(c,c.id==='ice'?9:cap||3)};document.documentElement.style.scrollBehavior='auto';const st=document.createElement('style');st.textContent='::-webkit-scrollbar{display:none}';document.head.append(st);if(A.shards)A.shards.dpr=cap?3:3;document.querySelectorAll('img[loading=lazy]').forEach(i=>{i.loading='eager'});for(let i=0;i<30;i++)__step(33)},s.cap);await p.waitForTimeout(600);
await p.evaluate(()=>{const au=A.player.au;window.__song=0;Object.defineProperty(au,'currentTime',{get:()=>window.__song,set:v=>{window.__song=v}});Object.defineProperty(au,'paused',{get:()=>!window.__on});Object.defineProperty(au,'ended',{get:()=>false});window.__play=on=>{window.__on=on;au.dispatchEvent(new Event(on?'play':'pause'))};A.player.load();window.PICK=(window.PICKS||[0,1,2,3]);for(let i=0;i<20;i++)__step(33)});
const pre=s.pre||.5,N=Math.round(s.d*60),dir=OUT;fs.mkdirSync(dir,{recursive:true});
await p.evaluate(([smooth,s,song])=>{window.__song=song;window.__f=new Function('u','t',smooth+(s.f||''));window.__pf=new Function('u','t',smooth+(s.pref||''));new Function(smooth+s.init)();if(s.on){A.temp=s.t0>30?-17:-15.6;__play(true)}},[smooth,s,s.t0+OFF-pre]);await p.waitForTimeout(250);
await p.evaluate(([n,pre,t0])=>{for(let i=0;i<n;i++){__pf(-pre+i/60,t0-pre+i/60);window.__song+=1/60;__step(1000/60)}},[Math.round(pre*60),pre,s.t0]);await p.waitForTimeout(250);
let clip;if(s.clip){const [x,y,w,h]=s.clip,wt=await p.evaluate(()=>{const e=document.querySelector('.track .word');return e?e.getBoundingClientRect().top:0});clip={x,y:typeof y==='string'?wt+ +y.slice(1):y,width:w,height:h}}const meta=[];let t0=Date.now();
for(let i=0;i<N;i++){const m=await p.evaluate(([u,t])=>{__f(u,t);__step(1000/60);if(window.__on)window.__song+=1/60;const T=A.tiger||{};return{ptr:window.__ptr,temp:A.temp,night:A.night,n:A.crowd&&A.crowd.count,on:!!window.__on,pose:{...window.__u},dpr:T.canvas&&T.canvas.clientWidth?T.canvas.width/T.canvas.clientWidth:0,page:getComputedStyle(document.body).backgroundColor}},[i/60,s.t0+i/60]);meta.push(m);
 if(name==='lights'||name==='flash')await p.waitForTimeout(12);if(i%+every===0)await p.screenshot({path:`${dir}/${String(i).padStart(4,'0')}.jpg`,type:'jpeg',quality:96,...(clip?{clip}:{})});}
fs.writeFileSync(`${dir}/meta.json`,JSON.stringify({t0:s.t0,fps:60,n:N,every:+every,gpu:await p.evaluate(()=>{const g=document.createElement('canvas').getContext('webgl2'),x=g&&g.getExtension('WEBGL_debug_renderer_info');return x?g.getParameter(x.UNMASKED_RENDERER_WEBGL):''}),box:clip?[clip.x/W,clip.y/H,(clip.x+clip.width)/W,(clip.y+clip.height)/H]:null,meta}));console.log(fmt,name,N,'frames',((Date.now()-t0)/1000).toFixed(1)+'s');await b.close();srv.close()})().catch(e=>{console.log('FAIL',name,e.message.slice(0,400));process.exit(1)});
