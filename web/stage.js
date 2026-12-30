// Everything on the canvas. Pip is the simulation itself, drawn as light, always turned so that its nose points up.
const $=id=>document.getElementById(id),TAU=2*Math.PI,clamp=(x,a,b)=>x<a?a:x>b?b:x,mix=(a,b,t)=>a+(b-a)*t;
const calmly=!!(window.matchMedia&&window.matchMedia("(prefers-reduced-motion:reduce)").matches);
const RAMP={ok:[[6,44,84],[14,120,150],[64,214,190],[200,255,218],[255,255,245]],copy:[[44,24,104],[98,60,204],[170,120,255],[228,200,255],[255,250,255]],bad:[[84,8,36],[168,26,60],[244,80,84],[255,190,140],[255,250,230]]};
const ramp=(k,x)=>{const r=RAMP[k],i=Math.min(3,x*4|0),f=x*4-i;return[0,1,2].map(n=>mix(r[i][n],r[i+1][n],f))};
const cv=$("stage"),ctx=cv.getContext("2d"),sheet=(n=64)=>{const c=document.createElement("canvas");c.width=c.height=n;return c};
const bodyC=sheet(),chunkC=sheet(),panelC=sheet(),smallC=sheet(16);
let W=360,HT=360,DPR=1,clock=0,shake=0,flash=null,bits=[],rings=[];
// V: what the stage shows. mode: swim (Pip lives), hold (frozen after a bite), run (after an operation, or falling apart), panels (copies racing), none
const V={mode:"swim",field:H,com:C,eye:[...C],slip:[0,0],mass:1,look:"ok",eyes:"calm",dim:0,fade:1,chunk:null,aim:null,marks:[],past:[],lamps:[],panels:null,head:[...VEL],drift:0,tail:0,label:"",room:null,cuts:{},showOrgans:true,heal:null,vit:null,woundAge:0,zoom:1,pan:[0,0]};
const TURN=-Math.PI/2-Math.atan2(VEL[0],VEL[1]),TC=Math.cos(TURN),TS=Math.sin(TURN);
let dprCap=1.5,dprCool=0,dprFast=0;
function fit(){const r=cv.getBoundingClientRect();W=r.width||360;HT=r.height||360;DPR=Math.min(dprCap,window.devicePixelRatio||1);cv.width=Math.round(W*DPR);cv.height=Math.round(HT*DPR)}
// Adaptive resolution: software raster of a 1.5x canvas is the frame cost on slow phones, so
// step the backing store down when frames run long and back up when there is headroom.
function adaptDPR(emaMs,nowMs){if(nowMs<dprCool)return;
 if(emaMs>26&&dprCap>1){dprCap=dprCap>1.2?1.15:1;dprCool=nowMs+700;dprFast=0;fit()}
 else if(emaMs<11&&dprCap<1.5){if(++dprFast>=3){dprCap=dprCap<1.1?1.15:1.5;dprCool=nowMs+3000;dprFast=0;fit()}}
 else dprFast=0}
const cell=()=>Math.min(W/25,HT/25)*V.zoom,mid=()=>[W/2+V.pan[0],HT/2+V.pan[1]];
const toScreen=([y,x])=>{const c=cell(),[mx,my]=mid();return[mx+(x*TC-y*TS)*c,my+(x*TS+y*TC)*c]};      // from cells off the middle of Pip, as in rules.js
const toSpot=(px,py)=>{const c=cell(),[mx,my]=mid(),u=(px-mx)/c,v=(py-my)/c;return[v*TC-u*TS,u*TC+v*TS]};
let SX=0,SY=0;const upright=()=>ctx.setTransform(DPR,0,0,DPR,SX*DPR,SY*DPR),turned=(x,y)=>ctx.setTransform(DPR*TC,DPR*TS,-DPR*TS,DPR*TC,(x+SX)*DPR,(y+SY)*DPR);
// turn a field into light, centred on (y,x); hurt slides the colour from calm to red. Returns the part of a cell left over
function light(field,to,at,look,hurt=0){const g=to.getContext("2d"),im=to._im||(to._im=g.createImageData(64,64)),iy=Math.round(at[0]),ix=Math.round(at[1]),d=im.data;
 const key=look+":"+Math.round(hurt*20);let t=light.cache&&light.cache.get(key);
 if(!t){t=new Uint8ClampedArray(1024);for(let i=0;i<256;i++){const a=ramp(look,i/255),b=ramp("bad",i/255);for(let n=0;n<3;n++)t[i*4+n]=mix(a[n],b[n],hurt);t[i*4+3]=Math.min(1,i/255*4.2)*255}
  (light.cache=light.cache||new Map()).set(key,t);if(light.cache.size>24)light.cache.delete(light.cache.keys().next().value)}
 for(let y=0;y<64;y++)for(let x=0;x<64;x++){const v=field[((y+iy)&63)*64+((x+ix)&63)]*255|0,p=((y+32)&63)*256+((x+32)&63)*4;d[p]=t[v*4];d[p+1]=t[v*4+1];d[p+2]=t[v*4+2];d[p+3]=t[v*4+3]}
 g.putImageData(im,0,0);return[iy-at[0],ix-at[1]]}
// Pip lives within ~15 cells of the middle of its 64x64 sheet; drawing only the middle
// 44x44 cuts the big scaled-image raster to under half with nothing visible lost.
function paint(src,off,x,y,c,alpha=1){turned(x,y);ctx.globalAlpha=alpha;ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality="low";ctx.drawImage(src,10,10,44,44,(off[1]-22)*c,(off[0]-22)*c,44*c,44*c);ctx.globalAlpha=1;upright()}
function eyes(x,y,c,head,mood){const h=[head[1]*TS+head[0]*TC,head[1]*TC-head[0]*TS];for(const s of[-1,1]){const ex=x+(h[1]*3+s*2.5*-h[0])*c,ey=y+(h[0]*3+s*2.5*h[1])*c,r=.95*c;ctx.lineWidth=Math.max(2,.38*c);ctx.lineCap="round";ctx.strokeStyle=ctx.fillStyle="#04121c";
  if(mood==="calm"&&(clock%3.4)>.13){ctx.beginPath();ctx.arc(ex,ey,r,0,TAU);ctx.fill();ctx.fillStyle="#ffffff";ctx.beginPath();ctx.arc(ex-r*.3,ey-r*.35,r*.34,0,TAU);ctx.fill()}
  else if(mood==="wide"){ctx.fillStyle="#ffffff";ctx.beginPath();ctx.arc(ex,ey,r*1.25,0,TAU);ctx.fill();ctx.fillStyle="#04121c";ctx.beginPath();ctx.arc(ex,ey,r*.5,0,TAU);ctx.fill()}
  else{ctx.beginPath();ctx.moveTo(ex-r,ey);ctx.lineTo(ex+r,ey);ctx.stroke()}}}
const dust=Array.from({length:46},(_,i)=>({x:(i*97%101)/101,y:(i*53%89)/89,d:.35+.3*(i%3),r:.6+(i%3)*.7}));
const waterC=document.createElement("canvas");
function water(){const red=V.dim>.5,look=V.look==="copy",key=[W,HT,DPR,look,red].join(":");
 if(water.key!==key){water.key=key;waterC.width=Math.round((W+16)*DPR);waterC.height=Math.round((HT+16)*DPR);
  const g=waterC.getContext("2d");g.setTransform(DPR,0,0,DPR,8*DPR,8*DPR);
  let gr=g.createLinearGradient(0,0,0,HT);gr.addColorStop(0,look?"#150a2c":red?"#22070f":"#03111c");gr.addColorStop(1,look?"#241248":red?"#30080f":"#06202e");
  g.fillStyle=gr;g.fillRect(-8,-8,W+16,HT+16);
  gr=g.createRadialGradient(W/2,HT/2,10,W/2,HT/2,W*.6);gr.addColorStop(0,look?"rgba(150,100,255,.24)":red?"rgba(255,60,80,.2)":"rgba(70,200,210,.24)");gr.addColorStop(1,"rgba(0,0,0,0)");
  g.fillStyle=gr;g.fillRect(0,0,W,HT)}
 ctx.setTransform(1,0,0,1,0,0);ctx.drawImage(waterC,(SX-8)*DPR,(SY-8)*DPR);upright();
 for(const p of dust){const x=(p.x*W+Math.sin(clock*.5+p.y*9)*4+W)%W,y=(p.y*HT+V.drift*cell()*p.d)%HT;ctx.fillStyle=`rgba(200,245,255,${.1+p.d*.3})`;ctx.beginPath();ctx.arc(x,y,p.r,0,TAU);ctx.fill()}}
const at=(field,m)=>m>.03?com(field):C;
function creature(){if(!V.field||V.mode==="none")return;const c=cell(),[mx,my]=mid(),hurt=V.mode==="hold"?.7+.2*Math.sin(clock*6):clamp((Math.abs(V.mass-1)-.08)*3,0,1),alpha=V.fade;
 if(V.mass>.02){const off=light(V.field,bodyC,V.eye,V.look,hurt),big=1.07;ctx.globalCompositeOperation="lighter";const s=smallC.getContext("2d");s.clearRect(0,0,16,16);s.drawImage(bodyC,0,0,16,16);turned(mx,my);ctx.globalAlpha=.45*alpha;ctx.drawImage(smallC,2.5,2.5,11,11,(off[1]-22)*c*big,(off[0]-22)*c*big,44*c*big,44*c*big);ctx.globalAlpha=1;ctx.globalCompositeOperation="source-over";upright();
  paint(bodyC,off,mx,my,c,alpha);if(V.mass>.3&&V.mass<1.7){const[ex,ey]=toScreen([wrap(V.com[0]-V.eye[0]),wrap(V.com[1]-V.eye[1])]);ctx.globalAlpha=alpha;eyes(ex,ey,c,V.head,V.eyes);ctx.globalAlpha=1}}
 if(V.chunk){const k=V.chunk,t=k.t,[dx,dy]=[Math.cos(k.ang)*t*7*c,Math.sin(k.ang)*t*7*c];paint(chunkC,k.off,mx+dx,my+dy,c*(1+t*.1),clamp(1-t/1.4,0,1))}}
// the doctor's pages on Pip: a known page burns, a ruled-out page is an empty ring, an unknown one glows
function lamps(){for(const l of V.lamps){const[x,y]=toScreen(l.at),r=5.5,on=V.aim&&reaches(l.at,V.aim.spot);
  if(l.is==="up"){ctx.strokeStyle="rgba(150,255,215,.35)";ctx.lineWidth=1.2;ctx.setLineDash([3,4]);ctx.beginPath();ctx.arc(x,y,RULES.span*cell(),0,TAU);ctx.stroke();ctx.setLineDash([])}
  ctx.globalAlpha=l.is==="out"?.4:1;ctx.fillStyle=l.is==="up"?"#8dffd6":l.is==="out"?"#04121c":"#d9b8ff";ctx.strokeStyle=l.is==="out"?"#d9b8ff":"#1b0d33";ctx.lineWidth=1.5;ctx.beginPath();ctx.moveTo(x,y-r-1);ctx.lineTo(x+r+1,y);ctx.lineTo(x,y+r+1);ctx.lineTo(x-r-1,y);ctx.closePath();ctx.fill();ctx.stroke();ctx.globalAlpha=1;
  if(on&&l.is!=="out"){ctx.strokeStyle=l.is==="up"?"#8dffd6":"#d9b8ff";ctx.lineWidth=1.5;const[ax,ay]=toScreen(V.aim.spot);ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(ax,ay);ctx.stroke()}}}

// Pip's insides, drawn where body.json puts them (axes: cells ahead, cells to Pip's left; nose is up on screen).
const ORGAN_COLOR={"nerve knot":"#ffe066","left lung":"#7fd4ff","right lung":"#7fd4ff",heart:"#ff6b78",liver:"#c98aff",gut:"#8dff9a",artery:"#ff4455","left vein":"#8a7dff","right vein":"#8a7dff"};
const organAt=(a,l)=>toScreen([a*VEL[0]-l*VEL[1],a*VEL[1]+l*VEL[0]]);
function organs(){if(!V.showOrgans||V.mode==="none")return;const c=cell(),pulse=.65+.35*Math.sin(clock*4);
 for(const k of ORGANS){const o=BODY.organs[k],cut=V.cuts&&V.cuts[k],left=cut?cut[1]:0;
  if(o.path){ctx.beginPath();o.path.forEach(([a,l],i)=>{const[x,y]=organAt(a,l);i?ctx.lineTo(x,y):ctx.moveTo(x,y)});ctx.strokeStyle=ORGAN_COLOR[k];ctx.globalAlpha=cut?.95:.55;ctx.lineWidth=Math.max(2,(k==="artery"?3.4:2.2)*c/10);ctx.lineCap="round";ctx.stroke();ctx.globalAlpha=1;
   if(cut&&left>.15){const[a,l]=o.path[1],[x,y]=organAt(a,l);ctx.strokeStyle=`rgba(255,60,80,${pulse})`;ctx.lineWidth=2;ctx.beginPath();ctx.arc(x,y,7,0,TAU);ctx.stroke()}}
  else{const[x,y]=organAt(o.at[0],o.at[1]),rx=o.r[1]*c,ry=o.r[0]*c  /* ahead is up on screen, left is sideways */;ctx.beginPath();ctx.ellipse(x,y,Math.max(rx,6),Math.max(ry,6),0,0,TAU);
   ctx.fillStyle=ORGAN_COLOR[k];ctx.globalAlpha=cut?.5:.28;ctx.fill();ctx.globalAlpha=cut?1:.75;ctx.strokeStyle=cut&&left>.15?"#ff5468":ORGAN_COLOR[k];ctx.lineWidth=cut&&left>.15?2.5:1.4;ctx.stroke();ctx.globalAlpha=1;
   if(cut&&left>.15){ctx.strokeStyle=`rgba(255,60,80,${pulse})`;ctx.lineWidth=2;ctx.beginPath();ctx.ellipse(x,y,Math.max(rx,6)+3,Math.max(ry,6)+3,0,0,TAU);ctx.stroke()}}}}

// woundRadius/dropletOffset: free model kilo/nvidia/nemotron-3.5-super-vl:free, harness-verified.
function woundRadius(severity, left, cellPx) {
  if (!Number.isFinite(severity) || !Number.isFinite(left) || !Number.isFinite(cellPx)) return 0;
  if (severity <= 0 || left <= 0 || cellPx <= 0) return 0;
  return Math.min(Math.sqrt(severity * left), 1) * cellPx * 0.45;
}

function healProgress(startMs, nowMs, durMs, pausedMs) {
  if (!Number.isFinite(startMs) || !Number.isFinite(nowMs) || !Number.isFinite(durMs)) return 0;
  const paused = Number.isFinite(pausedMs) ? pausedMs : 0;
  const elapsed = nowMs - startMs - paused;
  if (durMs <= 0) return elapsed >= 0 ? 1 : 0;
  return Math.min(1, Math.max(0, elapsed / durMs));
}

function dropletOffset(i, t) {
  const n = i | 0;
  const a = Math.abs(Math.sin(n * 12.9898 + t * 3.14159) * 43758.5453);
  const b = Math.abs(Math.sin((n + 1) * 78.233 + t * 2.6179) * 43758.5453);
  const f1 = a - Math.floor(a);
  const f2 = b - Math.floor(b);
  const cycle = 1.2 + f1 * 2.4;
  const phase = ((t % cycle) + cycle) % cycle / cycle;
  const dx = (f2 - 0.5) * 6;
  const dy = phase * (18 + f1 * 24);
  const alpha = Math.max(0, 1 - phase);
  return [dx, dy, alpha];
}

// Visible injury + healing, drawn on Pip itself. No action words are drawn here: they covered
// lungs/eyes, so the action label lives in the reserved toolbar row under the stage (game.js).
// Visible injury + healing, drawn on Pip itself from BODY.organs data (no fixed positions:
// a bigger creature only needs new organ data). V.cuts: organ->[severity,leftOpen 0..1].
// V.heal: {doing,on,t} t=0..1 progress of the action now running; V.vit: latest health numbers.
const organXY=k=>{const o=BODY.organs[k];return o.path?organAt(o.path[1][0],o.path[1][1]):organAt(o.at[0],o.at[1])};
function wounds(){if(!V.showOrgans||V.mode==="none")return;const c=cell(),pulse=.6+.4*Math.sin(clock*5);
 // cold / low blood: Pip's colour drains toward blue-grey
 if(V.vit&&(V.vit.warmth<35.5||V.vit.blood<.6)){const[x,y]=mid();ctx.globalAlpha=clamp((35.5-(V.vit.warmth??37))*.12+(.6-(V.vit.blood??1))*.5,0,.45);ctx.fillStyle="#5f7fa8";ctx.beginPath();ctx.arc(x,y,11*c,0,TAU);ctx.fill();ctx.globalAlpha=1}
 for(const k of ORGANS){const cut=V.cuts&&V.cuts[k];if(!cut)continue;const[sev,left]=cut;if(left<=.02)continue;
  const[x,y]=organXY(k),grow=1+Math.min(1,V.woundAge/60)*.5,r=Math.max(5,woundRadius(sev,left,c*2.2)*grow);
  // dark spreading patch where the bite landed
  ctx.globalAlpha=.55*left;ctx.fillStyle="#2a0612";ctx.beginPath();ctx.arc(x,y,r*1.5,0,TAU);ctx.fill();ctx.globalAlpha=1;
  // torn edge: jagged red rim, closes as left->0
  ctx.strokeStyle=`rgba(255,70,90,${.45+.5*left*pulse})`;ctx.lineWidth=2;ctx.beginPath();
  for(let i=0;i<=12;i++){const a=i/12*TAU,rr=r*(1+.18*Math.sin(i*2.7+sev*9));i?ctx.lineTo(x+Math.cos(a)*rr,y+Math.sin(a)*rr):ctx.moveTo(x+Math.cos(a)*rr,y+Math.sin(a)*rr)}ctx.stroke();
  const healing=V.heal&&V.heal.on===k;
  // bleeding droplets while open; they stop as the action closes it
  if((k in BODY.bleeds)&&left>.15){const stop=healing?V.heal.t:0;
   for(let i=0;i<7;i++){const[dx,dy,al]=dropletOffset(i+(k.length*7),clock);
    ctx.globalAlpha=al*.85*left*(1-stop);ctx.fillStyle=k==="artery"||k==="heart"?"#ff3348":"#a01830";
    ctx.beginPath();ctx.arc(x+dx,y+dy*.7,Math.max(1.4,2.6*al),0,TAU);ctx.fill()}ctx.globalAlpha=1}
  // caved lung: dark shrunken patch; bubbles while air leaks
  if(LUNGS.includes(k)){ctx.globalAlpha=.5*left;ctx.fillStyle="#0a1420";ctx.beginPath();ctx.ellipse(x,y,r*1.1,r*.7,0,0,TAU);ctx.fill();ctx.globalAlpha=1;
   for(let i=0;i<4;i++){const ph=((clock*.4+i/4)%1);ctx.globalAlpha=(1-ph)*.7*left;ctx.strokeStyle="#cfefff";ctx.lineWidth=1.2;
    ctx.beginPath();ctx.arc(x+Math.sin(i*3)*r*.5,y-ph*18,2+ph*3,0,TAU);ctx.stroke()}ctx.globalAlpha=1}}}
function healing(){const h=V.heal;if(!h||V.mode==="none")return;const c=cell(),t=clamp(h.t,0,1);
 const[x,y]=h.on&&BODY.organs[h.on]?organXY(h.on):mid(),r=Math.max(9,1.5*c);
 ctx.lineWidth=3;ctx.lineCap="round";
 if(h.doing==="clamp"){const gap=r*(1.15-.85*t);ctx.strokeStyle="#e8f4ff";for(const s of[-1,1]){ctx.beginPath();ctx.moveTo(x+s*gap,y-r);ctx.lineTo(x+s*gap*.35,y+r);ctx.stroke()}
  }
 else if(h.doing==="stitch"||h.doing==="close"){const gap=r*(1-t);ctx.strokeStyle="#ffe9a8";
  for(let i=-2;i<=2;i++){ctx.beginPath();ctx.moveTo(x-gap,y+i*r/2.4);ctx.lineTo(x+gap,y+i*r/2.4);ctx.stroke()}
  ctx.strokeStyle="#ff8a9a";for(const s of[-1,1]){ctx.beginPath();ctx.moveTo(x+s*gap,y-r);ctx.lineTo(x+s*gap,y+r);ctx.stroke()}
  }
 else if(h.doing==="pack"){ctx.globalAlpha=.25+.7*t;ctx.fillStyle="#f5e6c8";ctx.beginPath();ctx.arc(x,y,r*t+2,0,TAU);ctx.fill();ctx.globalAlpha=1;
  }
 else if(h.doing==="patch"){ctx.globalAlpha=.3+.65*t;ctx.fillStyle="#7fd4ff";ctx.beginPath();ctx.ellipse(x,y,r*(0.6+.6*t),r*(0.4+.5*t),0,0,TAU);ctx.fill();ctx.globalAlpha=1;
  }
 else if(h.doing==="needle"){for(let i=0;i<6;i++){const ph=((t*1.4+i/6)%1);ctx.globalAlpha=(1-ph)*.9;ctx.strokeStyle="#cfefff";ctx.lineWidth=1.6;
   ctx.beginPath();ctx.arc(x+Math.sin(i*2.2)*r*.5,y-ph*r*2.2,2.5+ph*4,0,TAU);ctx.stroke()}ctx.globalAlpha=1;
  }
 else if(h.doing==="tube"){for(let i=0;i<3;i++){const ph=((clock*.8+i/3)%1);ctx.globalAlpha=1-ph;ctx.strokeStyle="#ffe066";ctx.lineWidth=2.5;
   ctx.beginPath();ctx.arc(x,y,r*(0.4+ph),0,TAU);ctx.stroke()}ctx.globalAlpha=1;
  }
 else if(h.doing==="blood"||h.doing==="warm"){const[mx,my]=mid();ctx.globalAlpha=.4*t;ctx.fillStyle=h.doing==="blood"?"#ff7a6a":"#ffb35c";
  ctx.beginPath();ctx.arc(mx,my,10*c*(0.5+.5*t),0,TAU);ctx.fill();ctx.globalAlpha=1;
  }
 else if(h.doing==="graft"){for(let i=0;i<26;i++){const a=i*2.399,rr=r*Math.sqrt(i/26)*1.25;if(i/26>t)continue;
   ctx.globalAlpha=.9;ctx.fillStyle=i%3?"#8dffd6":"#dcfff3";ctx.beginPath();ctx.arc(x+Math.cos(a)*rr,y+Math.sin(a)*rr,2.4,0,TAU);ctx.fill()}ctx.globalAlpha=1;
  }
 else if(h.doing==="examine"){ctx.strokeStyle="#cfefff";ctx.lineWidth=2.5;ctx.beginPath();ctx.arc(x,y,r*(1.4-.5*t),0,TAU);ctx.stroke();
  }}
// Labels are drawn last, on dark pills, at anchors pushed clear of the artery, veins, eyes and book markers.
// Anchors are [cells ahead, cells to Pip's left] like the organs; they were spread so no two pills touch
// even on the morning screen, where Pip is smallest (stage 190 px tall, cell about 7.6 px).
// Nerve sits at 7.6, not 8.2, so its pill clears the stamp band at the top of the stage (see #stamp in page.html).
const LABELS={"nerve knot":["nerve",7.6,0],"left lung":["L lung",4.6,6.4],"right lung":["R lung",4.6,-6.4],heart:["heart",.9,2.6],liver:["liver",-1,-5.4],gut:["gut",-8.6,0],artery:["artery",-3.6,-1],"left vein":["left vein",-6.4,8.2],"right vein":["right vein",-6.4,-8.2]};
function organLabels(){if(!V.showOrgans||V.mode==="none")return;const size=clamp(cell()*.85,10.5,12);
 for(const k of ORGANS){const[t,a,l]=LABELS[k],o=BODY.organs[k],[x,y]=organAt(a,l),[ox,oy]=o.path?organAt(o.path[2][0],o.path[2][1]):organAt(o.at[0],o.at[1]);
  ctx.globalAlpha=.55*V.fade;ctx.strokeStyle=ORGAN_COLOR[k];ctx.lineWidth=1.2;ctx.beginPath();ctx.moveTo(ox,oy);ctx.lineTo(x,y);ctx.stroke();ctx.globalAlpha=V.fade;
  words(t,clamp(x,34,W-34),clamp(y,12,HT-12),size,"#eaffff",700,"center",ORGAN_COLOR[k])}
 ctx.globalAlpha=1}
const COLOR={died:"#ff6b78",saved:"#6ff2c4",healed:"#b9ccd2"};
function mark(x,y,kind,size,alpha=1){ctx.globalAlpha=alpha;ctx.strokeStyle=COLOR[kind];ctx.lineWidth=size/3.2;ctx.lineCap="round";ctx.beginPath();if(kind==="died"){ctx.moveTo(x-size,y-size);ctx.lineTo(x+size,y+size);ctx.moveTo(x+size,y-size);ctx.lineTo(x-size,y+size)}else ctx.arc(x,y,size,0,TAU);ctx.stroke();ctx.globalAlpha=1}
function marks(){for(const[y,x,kind]of V.past){const p=toScreen([y,x]);mark(p[0],p[1],kind,3,.35)}
 for(const m of V.marks){const p=toScreen(m.spot);ctx.fillStyle="rgba(2,12,20,.42)";ctx.beginPath();ctx.arc(p[0],p[1],RULES.apart*cell()*.92,0,TAU);ctx.fill();mark(p[0],p[1],m.kind,6)}}
function aim(){const a=V.aim;if(!a)return;const[x,y]=toScreen(a.spot),r=(a.size+.4)*cell(),color=a.no?"#8fa6ad":a.ask?"#9fe8ff":"#ff8c7a";ctx.strokeStyle=color;ctx.lineWidth=3;ctx.setLineDash(a.no?[4,6]:[]);ctx.beginPath();
 if(a.ask){ctx.arc(x,y,RULES.near*cell(),0,TAU);ctx.stroke()}else{const n=14,p=calmly?0:clock*.7;for(let i=0;i<=n*2;i++){const q=p+i*Math.PI/n,s=i%2?r:r*.84,u=x+Math.cos(q)*s,v=y+Math.sin(q)*s;i?ctx.lineTo(u,v):ctx.moveTo(u,v)}ctx.stroke()}ctx.setLineDash([]);
}  // bite size/fill % is text in the card and toolbar now, not drawn over organ labels
function words(t,x,y,size,color,weight=700,align="center",pill=null){ctx.font=`${weight} ${size}px system-ui,sans-serif`;ctx.textAlign=align;ctx.textBaseline="middle";
 if(pill){const mk=t+size,w=((words.cache&&words.cache.get(mk))||((words.cache=words.cache||new Map()).set(mk,(ctx.measureText(t)||{}).width||t.length*size*.62),words.cache.get(mk)))+13,h=size+7;ctx.fillStyle="rgba(2,12,20,.85)";ctx.fillRect(x-w/2,y-h/2,w,h);ctx.strokeStyle=pill;ctx.lineWidth=1.2;ctx.strokeRect(x-w/2,y-h/2,w,h)}
 else{ctx.lineWidth=4;ctx.lineJoin="round";ctx.strokeStyle="rgba(2,10,16,.85)";ctx.strokeText(t,x,y)}
 ctx.fillStyle=color;ctx.fillText(t,x,y)}
// copies racing: up to 4 big ones with their page's name, or a dozen small ones
function panels(){const p=V.panels,n=p.items.length,cols=n>6?4:n>1?2:1,rows=Math.ceil(n/cols),top=n>6?34:30,gap=5,w=(W-gap*(cols+1))/cols,h=(HT-top-gap*(rows+1))/rows,s=Math.min(w,h)/(n>6?25:26);words(p.title,W/2,17,15,"#eadcff");
 p.items.forEach((it,i)=>{const x=gap+(i%cols)*(w+gap),y=top+gap+(i/cols|0)*(h+gap),c=p.race.c[i],over=it.verdict!=null;ctx.fillStyle=over?it.verdict?"rgba(16,70,58,.75)":"rgba(48,8,18,.75)":"rgba(36,20,72,.75)";ctx.fillRect(x,y,w,h);ctx.save();ctx.beginPath();ctx.rect(x,y,w,h);ctx.clip();
  if(c.mass>.03&&(c.live||over&&it.verdict)){const m=clamp(Math.abs(c.mass-1)*1.6-.1,0,1),off=light(c.a,panelC,at(c.a,c.mass),over&&it.verdict?"ok":"copy",over&&it.verdict?0:m);paint(panelC,off,x+w/2,y+h/2,s);if(n<7&&c.mass>.35&&c.mass<1.6)eyes(x+w/2,y+h/2,s,VEL,over&&it.verdict?"calm":"hurt")}
  ctx.restore();ctx.strokeStyle=over?it.verdict?"#6ff2c4":"#ff6b78":"rgba(200,170,255,.5)";ctx.lineWidth=over?2.5:1;ctx.strokeRect(x,y,w,h);if(over)mark(x+w-14,y+14,it.verdict?"saved":"died",n>6?5:7);if(it.name)words(it.name,x+w/2,y+h-13,13,"#f3eaff")})}
function sparks(){for(const r of rings){ctx.strokeStyle=r.color;ctx.globalAlpha=clamp(1-r.t/r.life,0,1);ctx.lineWidth=5*(1-r.t/r.life)+1;ctx.beginPath();ctx.arc(r.x,r.y,8+r.t/r.life*r.size,0,TAU);ctx.stroke()}
 for(const b of bits){ctx.globalAlpha=clamp(1-b.t/b.life,0,1);ctx.fillStyle=b.color;ctx.beginPath();ctx.arc(b.x,b.y,b.r,0,TAU);ctx.fill()}ctx.globalAlpha=1;
 if(flash&&!calmly){ctx.globalAlpha=clamp(flash.t/flash.life,0,1)*flash.a;ctx.fillStyle=flash.color;ctx.fillRect(0,0,W,HT);ctx.globalAlpha=1}}
function draw(){const j=calmly?0:shake*9;SX=(Math.random()-.5)*j;SY=(Math.random()-.5)*j;upright();ctx.globalAlpha=1;water();if(V.panels)panels();else{creature();organs();wounds();healing();if(V.showmap){marks();lamps()}aim();organLabels()}sparks()}
// moving the picture on
function advance(n){for(let i=0;i<n;i++){const b=V.com;ZERO.fill(0);pair(V.field,ZERO);V.mass=sum(V.field)/MASS;if(V.mass<.02){V.mass=0;return}V.com=com(V.field);const d=[wrap(V.com[0]-b[0]),wrap(V.com[1]-b[1])],m=Math.hypot(d[0],d[1]);V.drift+=Math.min(m,1.5);
  if(m>.02&&m<1.5&&Math.abs(V.mass-1)<.2){V.head=[mix(V.head[0],d[0]/m,.12),mix(V.head[1],d[1]/m,.12)];const q=Math.hypot(V.head[0],V.head[1])||1;V.head=[V.head[0]/q,V.head[1]/q]}}}
function ring(x,y,color,size=90,life=.8){rings.push({x,y,color,size,life,t:0})}
function burst(n,color,speed,[x,y]){for(let i=0;i<n;i++){const a=Math.random()*TAU,s=speed*(.3+Math.random());bits.push({x,y,vx:Math.cos(a)*s,vy:Math.sin(a)*s-20,r:1.5+Math.random()*2.5,t:0,life:.9+Math.random()*1.3,color})}}
function settle(dt){clock+=dt;if(V.cuts&&Object.keys(V.cuts).length)V.woundAge+=dt;else V.woundAge=0;if(V.heal&&!V.heal.hold)V.heal.t=Math.min(1,V.heal.t+dt/(V.heal.dur||2.6));shake=Math.max(0,shake-dt*2.2);if(flash&&(flash.t-=dt)<=0)flash=null;if(V.chunk&&(V.chunk.t+=dt)>1.4)V.chunk=null;for(const r of rings)r.t+=dt;rings=rings.filter(r=>r.t<r.life);for(const b of bits){b.t+=dt;b.x+=b.vx*dt;b.y+=b.vy*dt;b.vy+=14*dt}bits=bits.filter(b=>b.t<b.life);if(V.fade<1)V.fade=Math.min(1,V.fade+dt*1.6);{const k=Math.exp(-dt*5);V.slip=[V.slip[0]*k,V.slip[1]*k];V.eye=[mod(V.com[0]+V.slip[0],N),mod(V.com[1]+V.slip[1],N)]}
 if(V.mode==="hold"){V.beat=(V.beat||0)+dt*1.9;if((V.beat|0)!==V.lastBeat){V.lastBeat=V.beat|0;Sound.beep(880)}}}
const Sound=(()=>{let ac=null,on=true;try{if(window.AudioContext||window.webkitAudioContext)ac=new(window.AudioContext||window.webkitAudioContext)()}catch(e){}const tone=(f,t,v=.05,type="sine",to=f)=>{if(!on||!ac)return;const o=ac.createOscillator(),g=ac.createGain(),n=ac.currentTime;o.type=type;o.frequency.setValueAtTime(f,n);o.frequency.exponentialRampToValueAtTime(Math.max(20,to),n+t);g.gain.setValueAtTime(v,n);g.gain.exponentialRampToValueAtTime(.0001,n+t);o.connect(g);g.connect(ac.destination);o.start(n);o.stop(n+t)};
 return{wake(){try{if(!ac&&(window.AudioContext||window.webkitAudioContext))ac=new(window.AudioContext||window.webkitAudioContext)();if(ac&&ac.resume)ac.resume()}catch(e){}},set(x){on=x},get on(){return on},beep:f=>tone(f,.09,.03),bite:()=>{tone(900,.22,.12,"sawtooth",90);tone(130,.4,.14,"square",38)},page:()=>tone(420,.12,.04,"triangle",560),work:()=>tone(240,.5,.06,"triangle",620),kill:()=>{tone(440,1.5,.07);tone(110,.7,.1,"square",40)},save:()=>[523,659,784].forEach((f,i)=>setTimeout(()=>tone(f,.3,.05,"triangle"),i*100))}})();
