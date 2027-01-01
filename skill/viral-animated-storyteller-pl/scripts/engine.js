// Silnik rysowania 1080x1920. Sceny dodaje scenes.js: scene('id_kwestii', (t,d,m)=>{...}, (t,d)=>[zoom,x,y,wstrząs])
// t = sekundy od początku sceny, d = długość sceny, m('id') = chwila (w czasie sceny), gdy zaczyna się dana kwestia
const c=document.getElementById('c').getContext('2d'),PO=window.FMT=='16:9',W=PO?1920:1080,H=PO?1080:1920,CX=W/2,CY=PO?540:900,PI=Math.PI;   // PO = film poziomy
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),L=(a,b,k)=>a+(b-a)*k,ez=k=>{k=cl(k);return k*k*(3-2*k)},out=k=>1-Math.pow(1-cl(k),3),back=k=>{k=cl(k);const s=1.9;return 1+(s+1)*Math.pow(k-1,3)+s*Math.pow(k-1,2)};
const R=i=>{const x=Math.sin(i*127.1+311.7)*43758.5453;return x-Math.floor(x)};   // stały „los” 0..1
const p=(t,a,b)=>cl((t-a)/(b-a));                                                   // postęp 0..1 między a i b
const INK='#14121f',Y='#ffcf33',RD='#ff4b3e';
function S(f,s,w){if(f){c.fillStyle=f;c.fill()}if(s){c.strokeStyle=s;c.lineWidth=w||8;c.lineJoin=c.lineCap='round';c.stroke()}}
function el(x,y,a,b,f,s,w,r=0){c.beginPath();c.ellipse(x,y,Math.max(0,a),Math.max(0,b),r,0,7);S(f,s,w)}
// kształt: punkty [x,y] linia, [kx,ky,x,y] łuk, [k1x,k1y,k2x,k2y,x,y] krzywa; cls=0 zostawia otwarty
function po(P,f,s,w,cls=1){c.beginPath();P.forEach((q,i)=>i?(q.length==2?c.lineTo(...q):q.length==4?c.quadraticCurveTo(...q):c.bezierCurveTo(...q)):c.moveTo(...q));if(cls)c.closePath();S(f,s,w)}
function at(x,y,s,f,r=0,sx=1){c.save();c.translate(x,y);c.rotate(r);c.scale(s*sx,s);f();c.restore()}
function gr(y0,y1,...st){const g=c.createLinearGradient(0,y0,0,y1);st.forEach((q,i)=>g.addColorStop(i/(st.length-1),q));return g}
function bg(...st){c.fillStyle=st.length>1?gr(0,H,...st):st[0];c.fillRect(-400,-400,W+800,H+800)}
let NAP=0,SCT=[];const slowa=s=>String(s).toUpperCase().replace(/[^0-9A-ZĄĆĘŁŃÓŚŹŻ ]/g,' ').split(/\s+/).filter(w=>w.length>1);
function txt(s,x,y,z,f='#fff',st=1,al='center'){if(!NAP)SCT.push(s);c.font=z+'px An';c.textAlign=al;c.textBaseline='alphabetic';if(st){c.strokeStyle=INK;c.lineWidth=z*.2;c.lineJoin='round';c.strokeText(s,x,y)}c.fillStyle=f;c.fillText(s,x,y)}
function vig(a=.5){const g=c.createRadialGradient(CX,CY,500,CX,CY,1250);g.addColorStop(0,'#0000');g.addColorStop(1,`rgba(10,6,24,${a})`);c.fillStyle=g;c.fillRect(-400,-400,W+800,H+800)}
function eye(x,y,r,o={}){el(x,y,r,r*(o.open??1),o.white||'#fff6da',o.line&&INK,r*.16);if((o.open??1)>.25)el(x+(o.look||0)*r*.4,y+(o.lookY||0)*r*.4,r*.45,r*.48,o.iris||INK);if(o.angry)po([[x-r*1.4,y-r*1.1],[x+r*1.4,y-r*.4],[x+r*1.4,y-r*1.1],[x-r*1.4,y-r*1.8]],o.brow||INK)}
// dymek okrzyku; k = postęp pojawiania 0..1
function burst(x,y,s,k,tx,r=0,col=RD){if(k<=0)return;at(x,y,s*back(k),()=>{const P=[];for(let i=0;i<22;i++){const a=i/22*2*PI,q=i&1?150:205;P.push([Math.cos(a)*q*1.25,Math.sin(a)*q*.8])}po(P,'#fff',INK,12);txt(tx,0,44,Math.min(118,560/Math.max(3,tx.length)),col,0)},r)}
// ludzik, stopy w (x,y), ok. 800 px; head() rysuje głowę wokół (0,0), promień ok. 150
function body(x,y,s,o={},head){at(x,y,s,()=>{const w=o.walk||0,sw=Math.sin(w)*60,T=-300-270*(o.h||1),co=o.coat||'#e8ecf4',cs=o.shade||'#bcc6d8';
 po([[-30,-300],[-30-sw,-10]],0,o.leg||'#2b3350',56,0);po([[30,-300],[30+sw,-10]],0,o.leg||'#2b3350',56,0);el(-18-sw,-4,48,20,INK);el(42+sw,-4,48,20,INK);
 c.translate(0,-Math.abs(Math.cos(w))*14);
 for(const q of[-1,1])po(o.up?[[q*95,T+60],[q*190,T-20,q*150,T-150]]:[[q*95,T+60],[q*140,T+170,q*110+sw,-300]],0,cs,54,0);
 po([[-115,T+30],[0,T-10,115,T+30],[140,-230],[-140,-230]],co,o.line?INK:0,10);
 at(0,T-120,.86,head||(()=>el(0,0,140,155,'#f0c09a')),o.tilt||0)},0,o.flip?-1:1)}
function tree(x,y,s,leaf,seed=1){at(x,y,s,()=>{po([[-34,0],[-20,-300,-26,-520],[26,-520],[22,-300,40,0]],'#2a2034');for(let i=0;i<7;i++){const a=-PI/2+(i-3)*.38,l=230+R(i+seed)*150,x1=Math.cos(a)*l,y1=-480+Math.sin(a)*l;po([[0,-440-i*8],[x1*.4,-520+y1*.05,x1,y1]],0,'#2a2034',20,0);if(leaf)for(let j=0;j<4;j++)el(x1*(.6+.16*j)+R(i*7+j+seed)*50-25,y1+(R(i*5+j)-.5)*120,75,62,leaf[(i+j)%leaf.length])}})}
function house(x,y,w,h,f,roof,o={}){c.fillStyle=f;c.fillRect(x,y-h,w,h);if(roof)po([[x-20,y-h+2],[x+w/2,y-h-w*.36],[x+w+20,y-h+2]],roof);const nx=o.nx||3,ny=o.ny||4;for(let a=0;a<nx;a++)for(let b=0;b<ny;b++){c.fillStyle=R(a*7+b+x)>(o.lit??.55)?'#ffd98a':(o.dark||'#2c2740');c.fillRect(x+w*(a+.28)/nx,y-h+h*(b+.25)/ny,w*.44/nx,h*.5/ny)}}
// opady: kind 'rain' | 'snow' | 'leaf' | 'dust'
function fall(t,n,kind='rain',col){for(let i=0;i<n;i++){const v={rain:1700,snow:330,leaf:170,dust:40}[kind],x=R(i)*(W+220)-110+Math.sin(t*2+i)*(kind=='rain'?0:40),y=(R(i+50)*(H+180)+t*v*(.7+R(i+9)*.6))%(H+180)-100;if(kind=='rain')po([[x,y],[x-14,y+70]],0,col||'#cfe3ff88',5,0);else el(x,y,kind=='leaf'?20:9,kind=='leaf'?11:9,col||(kind=='leaf'?['#e2702c','#f0a33a','#c9452f'][i%3]:'#ffffffcc'),0,0,t*2+i)}}
function rays(x,y,col,t=0,n=16){for(let i=0;i<n;i++){const a=i/n*2*PI+t*.2;po([[x,y],[x+Math.cos(a)*1900,y+Math.sin(a)*1900],[x+Math.cos(a+PI/n)*1900,y+Math.sin(a+PI/n)*1900]],col)}}
let NOW=0;const SCN=[],T=window.TIMING,usta=()=>{const a=T.amp||[],i=Math.round(NOW*30);return cl(((a[i-1]||0)+(a[i]||0)*2+(a[i+1]||0))/3.2)},   // usta(): 0..1 wg głośności głosu
kto=()=>(T.lines.find(l=>NOW>=l.start-.03&&NOW<=l.end+.03)||{}).id,ST=id=>{const q=T.lines.find(l=>l.id==id);if(!q)throw Error('Brak kwestii '+id);return q.start};
function scene(id,draw,cam){SCN.push({id,draw,cam:cam||((t)=>[1+t*.012])})}
function caps(t){const q=T.caps.find(q=>t>=q[0]&&t<q[1]);if(!q)return;const o=typeof q[2]=='string'?{t:q[2]}:q[2],a=q[0],b=q[1];
 let hi=0;const ls=o.t.split('|').map(l=>l.trim().split(/\s+/).map(w=>{if(w[0]=='*')hi=1;const u=hi;if(/\*[.,?!…]*$/.test(w)&&w.length>1)hi=0;return[w.replace(/\*/g,''),u]}));
 c.font='100px An';const mx=Math.max(...ls.map(l=>c.measureText(l.map(w=>w[0]).join(' ')).width));let z=PO?Math.min(ls.length==1?84:72,100*1500/mx):Math.min(ls.length==1?150:112,100*890/mx);let n=0;const tot=ls.flat().length,sp=Math.min(.17,(b-a)*.5/tot);
 ls.forEach((l,i)=>{c.font=z+'px An';const g=z*.24,ws=l.map(w=>c.measureText(w[0]).width);let x=(PO?960:510)-(ws.reduce((x,y)=>x+y,0)+g*(l.length-1))/2;const y=(o.y||(PO?960:1480))+(i-(ls.length-1)/2)*z*1.22;
  l.forEach((w,j)=>{const k=a<.05?1:p(t,a+n*sp,a+n*sp+.13);n++;if(k>0)at(x+ws[j]/2,y,.7+.3*back(k),()=>txt(w[0],0,0,z,w[1]?Y:(o.c||'#fff')));x+=ws[j]+g})})}
function shot(t){t=Math.min(t,T.dur-.001);NOW=t;c.setTransform(1,0,0,1,0,0);c.globalAlpha=1;c.fillStyle='#000';c.fillRect(0,0,W,H);
 let i=SCN.length-1;while(i>0&&ST(SCN[i].id)>t)i--;const s=SCN[i],s0=i?ST(s.id):0,s1=i+1<SCN.length?ST(SCN[i+1].id):T.dur,u=t-s0;
 c.save();const[z=1,cx=CX,cy=CY,sh=0]=s.cam(u,s1-s0,id=>ST(id)-s0);const w=t<3?0:Math.min(sh,4);c.translate(CX+Math.sin(t*61)*w,CY+Math.cos(t*47)*w);c.scale(z,z);c.translate(-cx,-cy);s.draw(u,s1-s0,id=>ST(id)-s0);c.restore();vig();if(s.over){c.save();s.over(u,s1-s0);c.restore()}
 if(i&&u<.1){c.fillStyle=`rgba(255,244,220,${.22*(1-u/.1)})`;c.fillRect(0,0,W,H)}NAP=1;caps(t);NAP=0;return document.getElementById('c').toDataURL('image/jpeg',.93).slice(23)}
window.info=()=>SCN.map((s,i)=>[s.id,i?ST(s.id):0,i+1<SCN.length?ST(SCN[i+1].id):T.dur]);
window.ready=document.fonts.load('80px An','ŻĄĘ').then(()=>1);

// miniatura: scenes.js definiuje window.thumb=()=>{...} w układzie 1920x1080
window.mini=()=>{c.setTransform(1,0,0,1,0,0);c.globalAlpha=1;thumb();return document.getElementById('c').toDataURL('image/jpeg',.9).slice(23)};

// dubel(): słowa, które w tej samej chwili są i w napisie na dole, i w rysunku sceny
window.dubel=()=>{const o={};for(let t=.05;t<T.dur;t+=.2){SCT=[];shot(t);const q=T.caps.find(q=>t>=q[0]&&t<q[1]);if(!q)continue;const n=slowa((typeof q[2]=='string'?q[2]:q[2].t).replace(/[*|]/g,' ')),r=SCT.flatMap(slowa);const d=[...new Set(r.filter(w=>n.includes(w)))];if(d.length){const k=d.join(' ');(o[k]=o[k]||[]).push(+t.toFixed(1))}}return Object.entries(o).map(([k,v])=>k+' ('+v[0]+'-'+v[v.length-1]+' s)')};
