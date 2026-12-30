// Plays whole nights of the real page, touching its real canvas and buttons.   node play.js page.html [nights] [player] [seed]
const{open}=require("./dom.js"),assert=require("assert");
const mulberry=s=>()=>{s|=0;s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const hyp=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
// how each kind of player picks a spot out of those allowed; they only look at what the page shows
const PLAYERS={
 middle:(ok,g,r)=>ok.sort((a,b)=>hyp(a,[0,0])-hyp(b,[0,0])+(r()-.5)*.6)[0],
 random:(ok,g,r)=>ok[Math.floor(r()*ok.length)],
 rim:(ok,g)=>ok.sort((a,b)=>hyp(b,[0,0])-hyp(a,[0,0]))[0],
 nose:(ok,g,r)=>ok.sort((a,b)=>hyp(a,[5,2])-hyp(b,[5,2])+(r()-.5)*.6)[0],
 thinker(ok,g,r){const past=g.V.past.slice(-10).map(p=>[p[0],p[1]]),L=g.V.lamps,n=g.S.bag.length,may=L.filter(l=>l.is==="may"),left=g.S.bag.filter(p=>p.down).length;
  const w=new Map(may.map(l=>[l.id,.3+past.reduce((p,q)=>p+Math.exp(-(hyp(q,l.at)**2)/10),0)])),t=[...w.values()].reduce((a,b)=>a+b,0)||1;
  const val=s=>{const d=hyp(s,[0,0]);let p=d<=6?1:.35;for(const l of L)if(g.reaches(l.at,s))p*=l.is==="up"?.2:l.is==="out"?1:1-.8*(1-(1-Math.min(.95,w.get(l.id)/t))**left);return p/(g.fill(g.biteOf(s,4).frac)+.05)*(1+(r()-.5)*.5)};return ok.map(s=>[val(s),s]).sort((a,b)=>b[0]-a[0])[0][1]}};
async function play(pg,who,nights,r,{show=false,lie=.5,hook}={}){const{els,game:g}=pg,out=[];let last="";const say=()=>{const w=pg.words();if(show&&w!==last){last=w;console.log("  ·",w)}};
 const wait=async(f,s=90)=>{for(let k=0;k<s*2;k++){if(f())return;await pg.run(.5);if(pg.els.tutskip&&!pg.els.tut.hidden)pg.els.tutskip.click();say();if(hook)hook(pg)}throw new Error(`waited too long in ${g.P}: ${pg.words()}`)};
 await pg.run(.5);if(pg.els.tutskip&&!pg.els.tut.hidden)pg.els.tutskip.click();for(let n=0;n<nights;){
  if(g.P==="title"){pg.tap(PLAYERS[who](g.SPOTS.slice(),{...g,V:{past:[],lamps:[]},S:{bag:[]},fill:g.fill,biteOf:g.biteOf,reaches:g.reaches},r));await pg.run(.1);await wait(()=>g.P==="aim"||g.P==="dusk")}
  else if(g.P==="aim"){const ok=g.SPOTS.filter(s=>!g.mayBite(g.S.night,g.S.bites,s,false));if(!els.alt.hidden&&g.S.bites.length>1&&!g.big)els.alt.click();const s=PLAYERS[who](ok,g,r);pg.tap(s);await pg.run(.1);say();if(hook)hook(pg);assert(!els.go.disabled,"cannot bite an allowed spot: "+pg.words());els.go.click();await pg.run(.1);await wait(()=>g.P==="aim"||g.P==="dusk")}
  else if(g.P==="dusk"){say();const v=g.S;out.push({night:v.night,over:v.over,bites:v.bites.length,kills:v.bites.filter(b=>b.result==="died").length,saves:v.bites.filter(b=>b.result==="saved").length,ops:v.bites.filter(b=>b.op).length,score:v.score});if(hook)hook(pg);
   if(r()<lie){pg.tap(g.SPOTS[Math.floor(r()*g.SPOTS.length)]);await pg.run(.1);assert(!els.go.disabled);els.go.click()}else els.alt.click();await pg.run(.1);await wait(()=>g.P==="dawn"&&!els.go.hidden);say();n++;if(n<nights){els.go.click();await pg.run(.2);await wait(()=>g.P==="aim")}}
  else await wait(()=>["aim","dusk","title"].includes(g.P))}
 return out}
module.exports={play,PLAYERS,mulberry};
if(require.main===module)(async()=>{const[,,file,n=3,who="thinker",seed=1]=process.argv,r=mulberry(+seed),pg=open(file,{random:mulberry(+seed+99)});const t=Date.now(),o=await play(pg,who,+n,r,{show:true});for(const x of o)console.log(JSON.stringify(x));console.log((Date.now()-t)/1000,"s")})().catch(e=>{console.error(e);process.exit(1)});
