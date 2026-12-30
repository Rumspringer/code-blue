// Preview only: stands where the Sprite stands. No model and no network. A stand-in made of plain code packs, operates and studies,
// and every line it leaves says so. START is starter.json: the same eight first pages the Sprite begins with.
const API=(()=>{const WHO={state:"standin"},KEY="codeblue-preview";
 const fresh=()=>({pages:START.pages.map(p=>({id:p.id,title:p.title,s:p.s,at:p.at,by:"starter sheet",saved:0,lost:0})),next:START.pages.length+1,torn:[],bites:[],bites_total:0,nights:0,firsts:[],streak:0,best:0,promises:{kept:0,broken:0},promise:null,night:null,dawn:null});
 let F=fresh(),job=null;try{const d=JSON.parse(localStorage.getItem(KEY));if(d&&d.pages&&d.pages.length){F=d;if(F.bites_total==null)F.bites_total=(F.bites||[]).length;if(F.nights==null)F.nights=0}}catch(e){}
 const keep=()=>{try{localStorage.setItem(KEY,JSON.stringify(F))}catch(e){}};
 const copy=x=>JSON.parse(JSON.stringify(x)),rest=()=>new Promise(r=>setTimeout(r,0));
 // the same draws and nudges as book.py, with this device's dice
 const LOW=[0,.9,-Math.PI,0,2,0],HIGH=[1,1.6,Math.PI,12,6,.5],LOOSE=[.1,.05,.25,1,.45,.05],rnd=(a,b)=>a+(b-a)*Math.random(),bell=()=>Math.sqrt(-2*Math.log(1-Math.random()))*Math.cos(TAU*Math.random());
 const limit=s=>s.map((v,i)=>{if(i===2)v=mod(v+Math.PI,TAU)-Math.PI;return Math.round(clamp(v,LOW[i],HIGH[i])*1000)/1000});
 const draw=()=>limit([rnd(0,1),rnd(.9,1.6),Math.random()<.7?bell()*.9:rnd(-Math.PI,Math.PI),rnd(0,12),rnd(2,6),rnd(0,.5)]);
 const near=(s,n)=>Array.from({length:n},(_,i)=>i?limit(s.map((v,k)=>v+LOOSE[k]*bell())):s);
 // bites a page saves, tried once each on this device; the starter pages bring their answers with them
 const seen=new Map(),deadly=(spot,size)=>START.alone[size][spotIndex(spot)]==="0";
 function saves(p,spot,size){if(!reaches(p.at,spot))return false;const st=START.pages.find(q=>q.id===p.id);if(st)return st.cover[size][spotIndex(spot)]==="1";const k=p.id+":"+spot+":"+size;if(!seen.has(k))seen.set(k,tryOut(spot,size,[p.s])[0]);return seen.get(k)}
 const coarse=(p,i)=>{const s=SPOTS[i];return reaches(p.at,s)&&saves(p,(s[0]+s[1])%2?SPOTS.find(q=>!((q[0]+q[1])%2)&&Math.abs(q[0]-s[0])+Math.abs(q[1]-s[1])===1&&reaches(p.at,q))||s:s,RULES.size)};
 function weights(b,floor=.15){if(!b.length)return SPOTS.map(s=>Math.exp(-(s[0]**2+s[1]**2)/32));const w=SPOTS.map(()=>floor/SPOTS.length);b.slice(-20).reverse().forEach((x,age)=>{const k=SPOTS.map(s=>Math.exp(-(far(s,x.spot)**2)/8)),t=k.reduce((p,q)=>p+q,0);k.forEach((v,i)=>w[i]+=.85**age*v/t)});return w}
 async function pack(pages,w,n){const rows=new Map();for(const p of pages){const row=[];let end=performance.now()+8;
  for(let i=0;i<SPOTS.length;i++){row.push(coarse(p,i));if(performance.now()>end){await rest();end=performance.now()+8}}
  rows.set(p.id,row);await rest()}let open=w.map((x,i)=>START.alone[RULES.size][i]==="0"?x:0),out=[];while(out.length<Math.min(n,pages.length)){let best=null,top=-1;for(const p of pages){if(out.includes(p))continue;const v=rows.get(p.id).reduce((a,c,i)=>a+(c?open[i]:0),0);if(v>top){top=v;best=p}}out.push(best);open=open.map((x,i)=>rows.get(best.id)[i]?0:x)}return out}
 function guess(){if(F.promise&&F.promises.kept>=F.promises.broken)return[zone(F.promise),"You said so, and you mostly keep your word."];if(!F.firsts.length)return["middle","Most people start in the middle."];const c={};F.firsts.slice().reverse().forEach((s,i)=>{c[zone(s)]=(c[zone(s)]||0)+.8**i});const z=Object.keys(c).sort((a,b)=>c[b]-c[a])[0];return[z,F.promise?"You said something else, but this is where you usually start.":"This is where you usually start."]}
 const shelf=()=>F.pages.map(p=>({id:p.id,title:p.title,at:p.at,by:p.by,when:p.when||"",saved:p.saved,lost:p.lost}));
 function view(){const n=F.night;if(!n)return{night:null,best:F.best,streak:F.streak,bites_on_file:F.bites_total||0,nights_played:F.nights||0,promises:F.promises,awake:false};const used=new Set(n.bites.concat(n.frozen?[n.frozen]:[]).flatMap(x=>x.tried.map(t=>t[0])));
  return copy({night:n.n,id:n.id,bites_on_file:(F.bites_total||0)+(n.frozen?1:0),nights_played:F.nights||0,promises:F.promises,awake:false,bag:n.bag.map(p=>used.has(p.id)||n.over?{...p}:{down:true}),sealed:true,who:WHO,bites:n.bites,over:n.over,kit:n.kit,tray:n.tray,extra:n.extra,extra_by:n.extra_by,pip:{blood:n.pip.blood,warm:n.pip.warm,acid:n.pip.acid,mended:n.pip.mended},best:F.best,streak:F.streak,theatre:n.theatre,frozen:n.frozen,shelf:n.shelf,past:F.bites.slice(0,F.bites.length-n.bites.length).map(b=>[...b.spot,b.result]),tlog:n.log,question:null,
   ...(n.opened?{opened:n.opened}:{}),...(n.over?{score:{doctor:n.bites.filter(b=>b.tried.some(t=>t[1])).length,of:n.bites.filter(b=>b.result!=="healed").length,twin:null,ops:{of:0,doctor:0,code:0,fixed_of:n.bites.filter(b=>b.op).length,fixed_saved:n.bites.filter(b=>b.op&&b.result==="saved").length}}}:{})})}
 async function night(){if(F.night&&!F.night.over)return view();if(F.dawn==="packing")return{packing:true};const n=F.streak+1,g=guess(),bag=F.bites.length?await pack(F.pages,weights(F.bites),bagSize(n)):START.orders.newcomers.pages.slice(0,2).map(p=>F.pages.find(q=>q.id===p.id)||p);
  const extra=countExtra(F.bites.map(b=>b.spot),n);F.night={id:String(Math.random()).slice(2,10),n,bag:bag.map(p=>({id:p.id,title:p.title,at:p.at,s:p.s})),guess:g,promise:F.promise,shelf:shelf(),bites:[],pip:freshPip(),extra,extra_by:"counting",kit:trayOf(n,extra),tray:trayOf(n,extra),over:null,theatre:null,frozen:null,log:[]};F.promise=F.dawn=null;keep();return view()}
 function land(x){const n=F.night;n.bites.push(x);n.frozen=null;n.theatre=null;n.pip=x.result==="died"?freshPip():restPip(n.pip);F.bites=F.bites.concat([{spot:x.spot,zone:x.zone,big:x.big,gone:x.gone,result:x.result,cuts:x.cuts,cause:x.cause}]).slice(-30);F.bites_total=(F.bites_total||0)+1;n.over=over(n.bites);if(n.over){F.nights=(F.nights||0)+1;F.streak=n.over==="won"?F.streak+1:0;F.best=Math.max(F.best,F.streak);F.dawn="asked"}keep()}
 async function bite(id,spot,big){const n=F.night;if(!n||n.id!==id||n.theatre)return{error:"That night is over."};const no=mayBite(n.n,n.bites,spot,big);if(no)return{error:no};const size=big?RULES.big:RULES.size,alone=!deadly(spot,size),tried=alone?[]:n.bag.filter(p=>reaches(p.at,spot)).map(p=>[p.id,saves(p,spot,size)]),good=tried.find(t=>t[1]);
  wound(n.pip,hits(spot,size),!alone&&!good);const lives=livesAlone(n.pip);
  const x={spot,zone:zone(spot),big,gone:biteOf(spot,size).frac,tried,result:!lives?"died":good?"saved":"healed",cuts:Object.fromEntries(Object.entries(n.pip.cuts).map(([k,c])=>[k,Math.round(c.s*100)/100])),skin:n.pip.skin?"torn":good?"page":"holds",page:good?good[0]:null,by:good?`page ${good[0]}`:""};
  for(const t of tried){const p=F.pages.find(p=>p.id===t[0]);if(p)p[t[1]?"saved":"lost"]++}
  if(!n.bites.length){const z=zone(spot);n.opened={zone:z,right:z===n.guess[0],guess:{zone:n.guess[0],why:n.guess[1]}};if(n.promise){const k=far(spot,n.promise)<=RULES.near;F.promises[k?"kept":"broken"]++;n.opened.kept=k}F.firsts=F.firsts.concat([spot]).slice(-10)}
  n.log=[];if(!lives){n.theatre="open";n.frozen=x;keep();job=operateOn(x,size);return view()}watch(n.pip);land(x);return view()}
 const DOING={examine:"Looks inside",clamp:"Clamps the {}",stitch:"Stitches the {}",pack:"Packs the {}",needle:"Puts a needle in the {}",patch:"Patches the {}",tube:"Breathes for Pip through a tube",blood:"Gives a unit of blood",warm:"Warms Pip",graft:"Grafts a page over the hole",close:"Closes"};
 async function operateOn(x,size){const n=F.night,p=n.pip,kit=n.kit,say=(tool,text,more)=>n.log.push({who:WHO,tool,text,...more});await rest();
  say("protocol","The stand-in runs the standing protocol: plain code, not the AI. Fast bleeding first, then chest, breathing, blood, skin.");
  // A graft rehearsal is 12 copies x 300 steps: run it in 8 ms slices so the screen and
  // taps stay live, instead of one multi-second block. protocol() itself stays the shared
  // synchronous one: when it asks for a rehearsal we have not run yet, it throws, we run
  // that rehearsal chunked, restore Pip/the tray/the log to before surgery, and replay.
  // The replay is deterministic and consumes the rehearsals in the same order, so the
  // orders, the log and the outcome are exactly what the blocking version produced.
  let graftS=null;const attempts=[];const NEED={};
  const rehearse=async()=>{const pages=F.pages.filter(q=>!x.tried.some(t=>t[0]===q.id)).sort((a,b)=>far(a.at,x.spot)-far(b.at,x.spot)).slice(0,2);
   const list=pages.flatMap(q=>near(q.s,3)).concat(Array.from({length:6},draw)).slice(0,12);
   const body=biteOf(x.spot,size).body,race=new Race(list.map(q=>operate(body,x.spot,q)));
   while(!race.done){const end=performance.now()+8;while(!race.done&&performance.now()<end)race.tick(1);await rest()}
   return{list,lived:race.c.map(c=>c.won)}};
  const snapP=copy(p),snapKit=copy(kit),snapLog=n.log.length;
  const restore=(o,snap)=>{for(const k of Object.keys(o))delete o[k];Object.assign(o,copy(snap))};
  while(true){restore(p,snapP);restore(kit,snapKit);n.log.length=snapLog;graftS=null;let used=0;
   const graft=()=>{if(used>=attempts.length)throw NEED;const{list,lived}=attempts[used++],k=lived.indexOf(true);
    say("rehearse",`Rehearsed a graft on ${list.length} copies: ${lived.filter(Boolean).length||"none"} lived.`,{copies:list,lived});
    if(k>=0)graftS=list[k];return k>=0};
   const step=(doing,on=null)=>{const[ok,why]=act(p,kit,doing,on,graft);say("order",DOING[doing].replace("{}",on||"")+(ok&&!why?".":`: ${why}.`),{do:doing,on,ok,v:vitals(p),kit:{...kit}});return ok};
   try{protocol(p,kit,graft,step);break}catch(e){if(e!==NEED)throw e;attempts.push(await rehearse())}}
  watch(p);const lived=!p.dead;
  say("end",lived?"Five minutes after the bite Pip is still alive.":`Pip dies of its ${p.dead}, ${p.t} seconds after the bite.`,{v:vitals(p),kit:{...kit}});
  land({...x,op:true,result:lived?"saved":"died",s:graftS,who:WHO,let_go:false,code:lived,secs:p.t,...(lived?{}:{cause:p.dead})})}
 // between nights: sixty copies of a bite that killed, a new page for it, a page torn if the book is full
 async function study(log){const n=F.night,say=t=>log.push({who:WHO,tool:"dawn",text:t});say(`Read your file: ${plural(F.bites.length,"bite")}.`);const died=n.bites.filter(b=>b.result==="died"&&!F.pages.some(p=>far(p.at,b.spot)<2&&saves(p,b.spot,RULES.size))).slice(-2);
  const add=(s,spot)=>{const kind=`Skin patch, ${zone(spot)}`;let t=kind;for(let k=2;F.pages.some(p=>p.title===t);k++)t=`${kind} (${k})`;const p={id:F.next++,title:t,s,at:spot,by:"stand-in",when:"in this preview",saved:0,lost:0};F.pages.push(p);return p};
  for(const b of died){const body=biteOf(b.spot,RULES.size).body;let best=null,won=null,lived=0;for(let g=0;g<3&&!won;g++){const list=(best?near(best,10):[]).concat(Array.from({length:20},draw)).slice(0,20),r=new Race(list.map(s=>operate(body,b.spot,s)));while(!r.done){const end=performance.now()+8;while(!r.done&&performance.now()<end)r.tick(1);await rest()}const k=r.c.findIndex(c=>c.won);lived+=r.c.filter(c=>c.won).length;if(k>=0)won=list[k];else best=list[r.c.reduce((a,c,i)=>Math.abs(c.mass-1)<Math.abs(r.c[a].mass-1)?i:a,0)]}
   if(!won){say(`Practised the ${zone(b.spot)} bite 60 times: none lived.`);continue}const p=add(won,b.spot);let gone=null;if(F.pages.length>RULES.book){const kept=await pack(F.pages,weights(F.bites,2),RULES.book);gone=F.pages.find(q=>!kept.includes(q));F.pages=F.pages.filter(q=>q!==gone);F.torn.push({title:gone.title})}say(`Practised the ${zone(b.spot)} bite. Wrote page “${p.title}”${gone?` and tore out “${gone.title}”`:""}.`)}
  say(`Packed ${plural(bagSize(F.streak+1),"page")} for you and sealed a guess.`);F.dawn="done";F.dawnLog=log;keep()}
 let log=[];
 return{live:false,night,bite,async look(){const n=F.night;await new Promise(r=>setTimeout(r,60));if(n&&n.theatre&&!job){land({...n.frozen,op:true,who:WHO,s:null,cause:"skin"})}if(n&&n.theatre)return{theatre:"open",log:n.log.slice(),waited:0};if(F.dawn==="packing"&&!log.busy){F.dawn="done"}const v=view();return F.dawn?{...v,dawn:F.dawn,log:(F.dawn==="done"&&!log.length?F.dawnLog||[]:log).slice()}:{...v,log:n?n.log:[]}},
  async promise(spot){if(F.dawn!=="asked")return{error:"Nobody is asking."};F.promise=spot;F.dawn="packing";log=[];log.busy=true;keep();const l=log;study(l).catch(()=>{F.dawn="done"}).then(()=>{l.busy=false});return{dawn:"packing",log:[]}},
  async status(){return{book:shelf(),torn:F.torn.slice(-5),diary:[],tally:{},awake:false,connected:false,connector:null,models:[],sprite:null,bites_on_file:F.bites_total||0,nights_played:F.nights||0,promises:F.promises}},async forget(){F=fresh();try{localStorage.removeItem(KEY)}catch(e){}return{forgotten:true}}}})();
