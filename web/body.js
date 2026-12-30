// Pip's insides (body.py), the same on the phone and on the Sprite. BODY is body.json. A place is [cells ahead, cells to the left].
const ORGANS=Object.keys(BODY.organs),LUNGS=["left lung","right lung"];
const POINTS=Object.fromEntries(ORGANS.map(k=>{const o=BODY.organs[k],out=[];if(o.path){for(let j=0;j+1<o.path.length;j++){const[a,l]=o.path[j],[c,m]=o.path[j+1],n=Math.ceil(Math.hypot(c-a,m-l)*4);for(let i=0;i<n;i++)out.push([a+(c-a)*i/n,l+(m-l)*i/n])}
  const t=o.taper==null?1:o.taper;return[k,out.map(([a,l],i)=>[a,l,1-(1-t)*i/out.length])]}
 const[a,l]=o.at,[p,q]=o.r;for(let i=-8;i<9;i++)for(let j=-8;j<9;j++)if((i/2/p)**2+(j/2/q)**2<=1)out.push([a+i/2,l+j/2,1]);return[k,out]}));
const hits=(()=>{const m=new Map();return(spot,size)=>{const key=spot+":"+size;if(m.has(key))return m.get(key);const[a,l]=axes(spot),out={};for(const k of ORGANS){const pts=POINTS[k],under=pts.filter(([p,q])=>(p-a)**2+(q-l)**2<=size*size),n=under.length;
  if(BODY.organs[k].path){if(n>=4)out[k]=Math.min(1,.5+n/32)*Math.max(...under.map(u=>u[2]))}else if(n>=.15*pts.length)out[k]=Math.min(1,.25+n/pts.length)}m.set(key,out);return out}})();
const freshPip=()=>({blood:1,warm:37,acid:0,press:0,air:1,t:0,open:false,skin:false,cuts:{},mended:[],ooze:0,dead:null});
function wound(p,found,skin){Object.assign(p,{t:0,open:false,skin:!!skin,dead:null,press:0,air:1,ooze:0});p.cuts={};for(const k in found)p.cuts[k]={s:found[k]*(p.mended.includes(k)?BODY.mended:1),left:1,lost:0};return p}
function pump(p){const c=p.cuts.heart;return clip((p.blood-.35)/.5)*(1-.9*p.press)*(1-(c?.4*c.s*c.left:0))}
const between=(x,a,b)=>x<a?a:x>b?b:x,clotting=p=>between(1-.2*(37-p.warm)-.7*p.acid,.1,1);
function most(cuts,f){let best=null,top=-Infinity;for(const k in cuts)if(f(cuts[k])>top){top=f(cuts[k]);best=k}return best}
const worseLung=c=>(c["right lung"]?c["right lung"].s:0)>(c["left lung"]?c["left lung"].s:0)?"right lung":"left lung";
function tick(p){if(p.dead)return;p.t++;const cuts=p.cuts,flow=pump(p),clot=clotting(p),worse=(.4+.6*flow)*(1+1.6*(1-clot));
 for(const k in cuts){const c=cuts[k];if(k in BODY.bleeds){const x=BODY.bleeds[k]*c.s*c.left*worse;c.lost+=x;p.blood-=x}if(k in BODY.clots)c.left*=1-BODY.clots[k]*clot}
 const ooze=(p.open?.0045:.0012)*(1-clot);p.ooze+=ooze;p.blood-=ooze;const leak=k=>k in cuts?cuts[k].s*cuts[k].left:0,chest=leak("left lung")+leak("right lung");p.press=between(p.press+.0105*chest-.001,0,1);
 const room=1-.3*LUNGS.reduce((a,k)=>a+(k in cuts?cuts[k].s:0),0)-.3*p.press;p.air+=(room*(1-.95*leak("nerve knot"))*(.35+.65*flow)-p.air)*.016;p.warm=between(p.warm+(p.open?-.022:.008)-(p.skin?.006:0)-.008*(1-flow),20,37);
 const clamped="artery"in cuts&&cuts.artery.by==="clamp";p.acid=between(p.acid+.008*Math.max(0,.7-flow)+.006*Math.max(0,.7-p.air)+.0055*leak("gut")+(clamped?.0012:0)-.0012,0,1);
 if(p.blood<.4){const big=most(cuts,c=>c.lost);p.dead=big&&cuts[big].lost>=p.ooze?big:"cold"}else if(p.press>.95||flow<.08)p.dead=p.press>.5?worseLung(cuts):"heart";
 else if(p.air<.3)p.dead="nerve knot"in cuts?"nerve knot":!chest?"heart":worseLung(cuts);else if(p.acid>.95)p.dead="gut"in cuts?"gut":"cold";else if(p.skin&&p.t>=BODY.skin)p.dead="skin"}
function act(p,kit,doing,on=null,graft=null){const a=BODY.acts[doing];if(p.dead||p.t>=BODY.watch)return[false,"too late"];const use=a.uses;if(use&&!(kit[use]>0))return[false,`no ${use} left`];if(a.left&&!(on in a.left))return[false,`${doing} does nothing for the ${on}`];
 if(doing!=="close")p.open=p.open||doing!=="blood"&&doing!=="warm";const c=p.cuts[on],idle=a.left&&(!c||c.left<=a.left[on])||doing==="graft"&&!p.skin;for(let i=idle?Math.min(a.s,8):a.s;i>0;i--)tick(p);
 if(p.dead)return[false,"Pip died under the knife"];if(idle)return[false,"nothing to mend there"];if(doing==="graft"){if(graft&&!graft())return[false,"no copy lived with that graft"];p.skin=false}
 if(a.left){c.left=Math.min(c.left,a.left[on]);c.by=doing;if(doing==="needle")p.press=.05;if(!p.mended.includes(on))p.mended.push(on)}
 if(doing==="blood"){p.blood=Math.min(1,p.blood+.3);p.warm=Math.max(20,p.warm-.3)}if(doing==="warm")p.warm=Math.min(37,p.warm+1.6);if(doing==="close")p.open=false;if(use)kit[use]--;return[true,""]}
function watch(p){if(p.open&&!p.dead){for(let i=0;i<BODY.acts.close.s;i++)tick(p);p.open=false}while(!p.dead&&p.t<BODY.watch)tick(p);return!p.dead}
const livesAlone=p=>watch(JSON.parse(JSON.stringify(p)));
function restPip(p){for(const[k,whole]of[["blood",1],["warm",37],["acid",0]])p[k]+=(whole-p[k])*BODY.carry;return Object.assign(p,{cuts:{},press:0,air:1,t:0,skin:false,open:false,ooze:0})}
function signs(p){const lost=1-p.blood,c=p.cuts["nerve knot"],nerve=c?c.s*c.left:0,pulse=72+150*Math.min(lost,.33)-(lost>.33?260*(lost-.33):0)+45*p.press-6*(37-p.warm);
 const runs=(...ks)=>ks.some(k=>k in p.cuts&&p.cuts[k].left>.15),seen=[[runs("artery","heart"),"bright blood in spurts"],[runs("left vein","right vein","liver"),"dark blood welling up"],[runs("gut"),"green water in the wound"],[runs(...LUNGS),"bubbles in the wound"],[p.press>.3,"one side of the chest is stiff"],[nerve>.2,"long gaps between breaths"],[p.skin,"the glow is fraying at the edges"]].filter(x=>x[0]).map(x=>x[1]);
 return{seconds:p.t,pulse:Math.round(Math.max(20,pulse)),pressure:Math.round(15+100*pump(p)),breaths:Math.round((14+26*lost+14*p.press)*(1-.8*nerve)),oxygen:Math.round(100*clip(p.air)),warmth:Math.round(p.warm*10)/10,seen}}
const r3=x=>Math.round(x*1000)/1000,r2=x=>Math.round(x*100)/100;
const vitals=p=>{const{seen,...rest}=signs(p);return{...rest,blood:r3(p.blood),acid:r3(p.acid),press:r3(p.press),cuts:Object.fromEntries(Object.entries(p.cuts).map(([k,c])=>[k,[r2(c.s),r2(c.left)]])),skin:p.skin,dead:p.dead}};
const FIRST={artery:"clamp",heart:"thread",liver:"pack","left lung":"needle","right lung":"needle","nerve knot":"tube","left vein":"clamp","right vein":"clamp",gut:"thread"};
const trayOf=(night,extra=[])=>{const kit={...BODY.trays[Math.min(night,BODY.trays.length)-1]};for(const x of extra.slice(0,BODY.extras))kit[x]=(kit[x]||0)+1;return kit};
function countExtra(spots,night){if(!spots.length)return["clamp","graft"].slice(0,BODY.extras);const need={},out=[];for(const s of spots.slice(-12))for(const k in hits(s,RULES.size))need[FIRST[k]]=(need[FIRST[k]]||0)+(/vein|gut/.test(k)?.5:1);
 for(let i=0;i<BODY.extras;i++){const kit=trayOf(night,out),u=Object.keys(need).sort().reduce((a,b)=>need[b]/(kit[b]+.5)>need[a]/(kit[a]+.5)?b:a);out.push(u)}return out}
// The standing protocol: plain code, always the same order. step(do, on) carries out one order and says whether it worked.
function protocol(p,kit,graft=null,step=null){const go=(d,on=null)=>!p.dead&&(step?step(d,on):act(p,kit,d,on,graft)[0]),cut=k=>k in p.cuts&&p.cuts[k].left>.5;go("examine");
 if(cut("artery")){if(kit.clamp)go("clamp","artery");else if(kit.thread)go("stitch","artery")}if(cut("heart")){if(kit.thread)go("stitch","heart");else if(kit.pack)go("pack","heart")}if(cut("liver")){if(kit.pack)go("pack","liver");else if(kit.thread)go("stitch","liver")}
 for(const k of LUNGS)if(cut(k)&&kit.needle)go("needle",k);if(cut("nerve knot")&&kit.tube)go("tube","nerve knot");for(const k of LUNGS)if(cut(k)&&kit.patch)go("patch",k);if(kit.blood&&p.blood<.8)go("blood");if(p.skin&&kit.graft)go("graft")||kit.graft&&go("graft");
 for(const k of["left vein","right vein"])if(cut(k)){if(kit.clamp)go("clamp",k);else if(kit.thread)go("stitch",k)}if(cut("gut")){if(kit.thread)go("stitch","gut");else if(kit.clamp)go("clamp","gut")}if(p.warm<36)go("warm");go("close");return watch(p)}
