// The night: aim, bite, the bag opens, sometimes the doctor operates, then dawn. The page shows what the server says; the physics on screen are real runs.
let S=null,P="boot",big=false,waits=[],turn=0;
const text=(id,s)=>{const e=$(id);e.textContent=s||"";e.hidden=!s};
const pause=s=>new Promise(f=>waits.push({t:s,f})),pct=x=>`${Math.round(x*100)}%`,plural=(n,a,b=a+"s")=>`${n} ${n===1?a:b}`,cap=s=>s?s[0].toUpperCase()+s.slice(1):s;
const PLACE={middle:"the middle",nose:"the nose",tail:"the tail","left side":"the left side","right side":"the right side","front left":"the front left","front right":"the front right","back left":"the back left","back right":"the back right"};
const short=m=>{const t=String(m||"").split("/").pop().replace(/:free$/,"");return t.length>3&&t!=="free"?t:String(m||"a model")};
// every line of the doctor's says how it came about; nothing else on the page may speak for it
const chip=w=>w.state==="awake"?`AI surgeon answered just now · ${short(w.model)}, ${w.seconds} s`:w.state==="asleep"?w.by==="standing protocol"?"Simple fixed rules (no AI)":w.by==="starter sheet"?"Starting recipes, written by plain code (no AI)":`AI surgeon's earlier notes · ${w.for_you?"chosen for you":"from"} ${w.when}, ${short(w.by)}`:w.state==="froze"?`AI surgeon did not answer in time · ${w.seconds} s`:"Simple fixed rules (no AI)";
function who(w){const e=$("chip");e.hidden=!w;if(w){e.className=w.state;e.textContent=chip(w);agent.who=w;agentView()}}
// The agent on screen: where it runs, which connector, awake or asleep, what it just did.
// Only what is true: the preview has no Sprite, connector or model, and says so.
let agent={status:null,who:null,last:""},fileInfo=null;
function agentHead(){if(!API.live)return"Agent asleep · fixed rules (no AI)";
 const w=agent.who,st=agent.status;
 if(w&&w.state==="awake")return`Agent awake · AI surgeon answered just now · ${short(w.model)}`;
 if(w&&w.state==="froze")return"Agent did not answer in time · fixed rules took over";
 if(st&&st.connected===false)return"Agent asleep · no model connected · earlier notes / fixed rules";
 if(st&&st.awake)return"Agent awake · the AI doctor can be asked right now";
 if(st)return"Agent asleep · no free questions left today · earlier notes / fixed rules";
 return"Agent: checking the Sprite…"}
function agentView(){const h=$("agenthead"),b=$("agentbody"),l=$("agentlast");if(!h)return;h.textContent=agentHead();
 l.textContent=agent.last?`Last: ${agent.last}`:API.live?"Nothing yet this visit.":"Fixed rules have not acted yet this visit.";
 if(!API.live){b.textContent="No AI is running in this preview: no Sprite, no connector, no model — fixed rules on this device play the surgeon. Live, Dr. Maybe runs on a private Fly Sprite (code-blue), reaches free models through the Fly Sprites OpenRouter connector, and falls back to these fixed rules if it does not answer in time.";return}
 const st=agent.status,conn=(st&&st.connector)||"Fly Sprites OpenRouter connector",sprite=(st&&st.sprite)||"code-blue",
  models=st&&st.models&&st.models.length?` Configured free models: ${st.models.map(short).join(", ")}.`:"",
  awake=!st?" Checking whether the AI doctor can be asked…":st.connected===false?" No model is connected right now, so earlier notes or simple fixed rules act.":st.awake?` The AI doctor is awake: it can be asked right now (${st.left} free questions left today).`:" The AI doctor is asleep: no free questions are left today, so earlier notes or simple fixed rules act.";
 b.textContent=`How this uses a Sprite + connector: Dr. Maybe runs on a private Fly Sprite (${sprite}); the Sprite reaches free models through the ${conn}.${models} Plain code there runs Pip's rules and the fixed-rules fallback — the model only chooses orders, recipes and words.${awake}`}
function setActionLabel(t){const e=$("actionlabel");if(e)e.textContent=t||""}
const whoShort=w=>!w?"":w.state==="awake"?`AI surgeon (${short(w.model)})`:w.state==="froze"?"fixed rules (AI did not answer)":w.state==="standin"?"fixed rules":"earlier notes";
// short surgery action label for the reserved toolbar row (never drawn over Pip's organs)
const ACTION_SHORT={examine:"Looking inside Pip",clamp:"Pinching the vessel shut",stitch:"Drawing the torn edge closed",pack:"Packing fills the wound",needle:"Needle lets the trapped air out",patch:"Sealing the lung",tube:"Tube breathes for Pip",blood:"New blood: colour comes back",warm:"Warming Pip up",graft:"New skin regrows over the hole",close:"Closing Pip up"};
function say(head,line="",w=null){text("head",head);text("say",line);who(w)}
function stamp(s,kind=""){const e=$("stamp");e.className="";e.textContent=s;if(s){void e.offsetWidth;e.className="on "+kind;const mine=++stamp.n;pause(1.7).then(()=>{if(stamp.n===mine)e.className=""})}}stamp.n=0;
function button(id,label,f,off=false){const b=$(id);b.hidden=!label;b.textContent=label||"";b.disabled=off;b.onclick=label?()=>{if(!b.disabled)f()}:null}
const DOC=API.live?"Dr. Maybe (the AI surgeon)":"The surgeon (simple fixed rules, no AI)";

// Plain words everywhere: repair recipe = page, what the surgeon knows = book,
// recipes brought tonight = bag, surgery supplies = tray, simple fixed rules = standing
// protocol / stand-in, new skin = graft. Model-written text is labelled as the AI's own words.
const plain=t=>String(t||"")
 .replace(/the stand-in runs the standing protocol: plain code, not the AI/gi,"simple fixed rules (no AI) operate")
 .replace(/the standing protocol takes over: plain code, not the AI/gi,"simple fixed rules (no AI) take over")
 .replace(/the standing protocol operates: plain code, not the AI/gi,"simple fixed rules (no AI) operate")
 .replace(/packed (\d+) pages for you/gi,"chose $1 repair recipes for you")
 .replace(/wrote page/gi,"wrote repair recipe").replace(/a new page/gi,"a new repair recipe")
 .replace(/tore out page/gi,"threw away repair recipe")
 .replace(/rehearsed a graft/gi,"tried growing new skin").replace(/and tore out/gi,"and threw away")
 .replace(/standing protocol/gi,"simple fixed rules (no AI)")
 .replace(/stand-in/gi,"simple fixed rules (no AI)")
 .replace(/grafts a page over the hole/gi,"grows new skin over the hole")
 .replace(/graft/gi,"new skin")
 .replace(/hidden pages/gi,"hidden repair recipes").replace(/hidden page/gi,"hidden repair recipe")
 .replace(/pages of surgery/gi,"repair recipes").replace(/pages it writes/gi,"repair recipes it writes")
 .replace(/starting book/gi,"starting set of repair recipes")
 .replace(/its book/gi,"what it knows").replace(/the book the model keeps/gi,"what the AI surgeon knows")
 .replace(/starter sheet/gi,"starting recipe, written by plain code")
 .replace(/its bag/gi,"the recipes it brought tonight").replace(/the bag/gi,"the recipes it brought tonight")
 .replace(/\bbag\b/gi,"recipes it brought tonight")
 .replace(/tonight's tray/gi,"tonight's surgery supplies").replace(/\btray\b/gi,"surgery supplies")
 .replace(/\bpages\b/gi,"repair recipes").replace(/\bpage\b/gi,"repair recipe")
 .replace(/\bbook\b/gi,"what the surgeon knows")
 .replace(/vitals/gi,"health numbers").replace(/theatre/gi,"surgery");
const aiWords=t=>t?`AI surgeon's own words: “${plain(t)}”`:"";
// Recipe names read kind-first: "Skin patch, middle" (was "Middle new skin"), "Patch, back right".
function recipeName(title){const t=String(title||"").trim();
 const m=t.match(/^(.+?)\s+(graft|patch)(\s+\d+)?$/i);
 if(m)return`${m[2].toLowerCase()==="graft"?"Skin patch":"Patch"}, ${m[1].toLowerCase()}${m[3]||""}`;
 const old=t.match(/^(.+?),\s*night\s+\d+$/i);if(old)return`Skin patch, ${old[1].toLowerCase()}`;
 return cap(plain(t).replace(/new skin/gi,"skin patch"))}
// One plain line per surgeon action: what it did and why it mattered.

// Written by free model kilo/nvidia/nemotron-3.5-super-vl:free via free_tier_router.py,
// harness-verified, then edited here for tube/needle/blood facts and plain why-text.
function actionLine(act,on,ok,why){
 if(!ok)return `That did nothing${on?" to the "+on:""}${why?": "+plain(why).replace(/\.$/,""):""}.`;
 const target=on?"the "+on:"Pip";
 const templates={
  examine:"Looked inside Pip: now the surgeon can see what is cut.",
  clamp:`Clamped ${target}: the spurting stops.`,
  stitch:`Stitched ${target}: the torn edge is drawn closed.`,
  pack:`Packed ${target}: the packing fills the wound and slows the bleeding.`,
  needle:`Put a needle into ${target}: the trapped air escapes, so the heart is no longer squeezed.`,
  patch:`Patched ${target}: the hole is sealed and the lung can rise again.`,
  tube:"Put a breathing tube in: it breathes for Pip while the nerve knot is cut.",
  blood:"Gave Pip blood: its colour comes back and its heart has more to pump.",
  warm:"Warmed Pip up: warm blood clots again, so small leaks can seal.",
  graft:"Laid new skin over the hole: it regrows and closes Pip up.",
  close:"Closed Pip up: the surgery opening is shut."};
 return templates[act]||"The surgeon did something."}


const idle=()=>{button("go");button("alt")};
let typing=[];
function clearLog(){typing=[];$("log").textContent="";$("log").hidden=true}
function line(l){if(l.v)vitalsView(l.v);if(l.kit)trayView(l.kit);if(l.who){agent.who=l.who}
 if(l.tool==="order"&&l.do){V.heal={doing:l.do,on:l.on,t:0,dur:2.6};Sound.work();const done=actionLine(l.do,l.on,l.ok,l.why||"");text("head",done);text("say","Tap Pip to pause, or skip to the result.");setActionLabel((ACTION_SHORT[l.do]||done)+(l.on?` — ${l.on}`:"")+` · ${whoShort(l.who)}`);agent.last=done;agentView();return Promise.resolve()}
 const li=document.createElement("li"),i=document.createElement("i"),t=document.createElement("span");li.className=l.who.state;i.textContent=l.who.state==="standin"?"Fixed rules":l.who.state==="awake"?`AI surgeon ${l.who.seconds} s`:l.who.state==="froze"?"AI did not answer":"AI's earlier notes";const full=l.tool==="say"?aiWords(l.text):plain(l.text);if(!full)return Promise.resolve();agent.last=full.length>110?full.slice(0,107)+"…":full;agentView();
 li.append(i,t);const o=$("log");o.hidden=false;o.append(li);while(o.children.length>(P==="dawn"?8:3))o.children[0].remove();return new Promise(done=>typing.push({t,full,n:0,done}))}

// ---- what is known tonight ----
const bites=()=>S&&S.bites?S.bites:[];
function lampsOf(){const deadly=bites().filter(b=>b.result!=="healed"),up=new Set((S.bag||[]).filter(p=>!p.down).map(p=>p.id));
 V.lamps=(S.shelf||[]).map(p=>({id:p.id,title:p.title,at:p.at,is:up.has(p.id)?"up":S.over||deadly.some(b=>reaches(p.at,b.spot))?"out":"may"}))}
function meters(){const won=kills(bites()),full=eaten(bites())/RULES.cap;[...$("kills").children].forEach((li,i)=>li.className=i<won?"hit":"");$("kills").setAttribute("aria-label",`Your kills: ${won} of ${RULES.kills}`);$("full").style.width=pct(Math.min(1,full));$("fullpct").textContent=`${pct(Math.min(1,full))} full`;
 const a=V.aim&&!V.aim.ask&&!V.aim.no?fill(V.aim.frac)/RULES.cap:0;$("plan").style.width=pct(Math.min(1-Math.min(1,full),a));$("gut").setAttribute("aria-label",`Your stomach ${pct(Math.min(1,full))} full`);$("meters").hidden=!S||!S.night;const k=S&&(S.kit||{}),left=SUPPLIES.reduce((a,x)=>a+(k[x]||0),0);$("op").textContent=S&&S.night?`Supplies: ${left}`:"";$("op").className=left?"":"off"}
function bagView(){const o=$("bag");o.textContent="";o.hidden=!S||!S.bag;if(!S||!S.bag)return;for(const p of S.bag){const li=document.createElement("li"),b=document.createElement("b");if(p.down){li.className="down";b.textContent="?";const s=document.createElement("span");s.textContent="hidden repair recipe";li.setAttribute("aria-label","A hidden repair recipe the surgeon brought tonight, face down");li.title="A repair recipe the surgeon brought tonight. You cannot see it until your bite reaches it.";li.onclick=()=>say("Hidden repair recipe","The surgeon brought this repair recipe tonight. It stays hidden until a bite reaches the place it can fix.");li.append(b,s)}
  else{const got=bites().concat(S.frozen?[S.frozen]:[]).flatMap(x=>x.tried.filter(t=>t[0]===p.id)),ok=got.filter(t=>t[1]).length,s=document.createElement("span");li.className=ok||!got.length?"up":"up no";b.textContent=recipeName(p.title);li.title="A repair recipe the surgeon brought tonight.";li.onclick=()=>say("Repair recipe: "+recipeName(p.title),"This is one repair recipe the surgeon brought tonight. It can only fix bites near where it sits on Pip.");s.textContent=got.length?ok?`saved Pip${ok>1?` ${ok} times`:""}`:"failed":"was not reached";li.append(b,s)}o.append(li)}}
const SUPPLIES=["clamp","thread","pack","needle","patch","tube","blood","graft"];
const SUPPLY_WORD={clamp:"clamps (pinch a vessel shut)",thread:"thread (stitch cuts closed)",pack:"packs (fill a wound)",needle:"needles (let trapped air out of a lung)",patch:"patches (seal a lung)",tube:"tubes (breathe for Pip)",blood:"blood (replace what Pip lost)",graft:"new skin (regrow over the hole)"};
const SUPPLY_SHORT={clamp:"clamp",thread:"thread",pack:"pack",needle:"needle",patch:"patch",tube:"tube",blood:"blood",graft:"new skin"};
// the extra supplies in plain words: what was added to tonight's tray, and who chose it
function extraWords(extra,by){const n={};for(const x of extra)n[x]=(n[x]||0)+1;const what=Object.entries(n).map(([k,c])=>`+${c} ${SUPPLY_SHORT[k]||k}`).join(", ");
 return `${what} (${by==="model"?"chosen by the AI surgeon":"counted from past bites, no AI"})`}
function trayView(kit){const o=$("tray");if(!kit){o.hidden=true;return}o.hidden=false;o.textContent="";if(S)S.kit=kit;const leftAll=SUPPLIES.reduce((a,x)=>a+(kit[x]||0),0);$("op").textContent=`Supplies: ${leftAll}`;$("op").className=leftAll?"":"off";const b=document.createElement("b");b.textContent="Supplies left:";o.append(b);
 for(const k of SUPPLIES){if(!(k in kit))continue;const sp=document.createElement("span"),left=kit[k],had=S&&S.tray?S.tray[k]:left;sp.textContent=`${SUPPLY_SHORT[k]} ${left}`;sp.title=SUPPLY_WORD[k]+`: ${left}${had!=null?` of ${had}`:""} left tonight. Tap a supply to hear what it does.`;sp.onclick=()=>explain("Surgery supply: "+SUPPLY_SHORT[k],SUPPLY_WORD[k]+`. ${left} left tonight. When it runs out, that fix cannot be used again tonight.`);if(!left)sp.className="spent";o.append(sp)}
 if(S&&S.extra&&S.extra.length){const sp=document.createElement("span");sp.className="extra";sp.textContent=`Extra: ${extraWords(S.extra,S.extra_by).replace("counted from past bites","counted")}.`;sp.title="Extra surgery supplies brought tonight, and who chose them.";o.append(sp)}}
const HEALTH_WORD={"seconds since bite":"How long Pip has been bleeding since your bite. Pip must still be alive 5 minutes after the bite for the surgeon to win.",
"pulse (can mislead)":"Heartbeats a minute. It rises as Pip loses blood, then falls near the end, so it can mislead.",
"blood pressure":"How hard Pip's heart is pushing blood around. Low means Pip is fading.",
"breaths a minute":"How often Pip breathes. A cut nerve knot makes long gaps between breaths.",
oxygen:"How much air Pip is getting. A torn lung lets air leak into the chest and squeeze the heart.",
"body warmth":"Pip's temperature. Cold blood stops clotting, so small leaks keep bleeding.",
"blood left":"How much blood Pip still has. Below about 40% Pip dies."};
let vitalsOpen=false;
function vitalsView(v){const o=$("vitals");
 // no placeholder: health numbers only exist during surgery, so the row hides outside it
 if(!v){o.textContent="";o.hidden=true;V.vit=null;return}
 o.hidden=false;o.textContent="";V.cuts=v.cuts||{};V.vit=v;
 // only the few numbers that decide life or death stay up; the rest are one tap away
 const main=[["blood",Math.round(v.blood*100)+"%",v.blood<.55,"blood left"],["oxygen",v.oxygen+"%",v.oxygen<60,"oxygen"],["warmth",v.warmth+"°",v.warmth<35,"body warmth"]];
 const rest=[["seconds since bite",v.seconds+"s",false,"seconds since bite"],["pulse (can mislead)",v.pulse,false,"pulse (can mislead)"],["blood pressure",v.pressure,v.pressure<45,"blood pressure"],["breaths a minute",v.breaths,false,"breaths a minute"]];
 const chip=([k,val,bad,word])=>{const sp=document.createElement("span");sp.textContent=`${k} ${val}`;sp.title="Tap to hear what this number means.";sp.onclick=()=>explain("Health number: "+word,HEALTH_WORD[word]||"");if(bad)sp.className="bad";o.append(sp)};
 main.forEach(chip);
 const more=document.createElement("button");more.textContent=vitalsOpen?"Fewer":"More numbers";more.setAttribute("aria-expanded",String(vitalsOpen));
 more.onclick=()=>{vitalsOpen=!vitalsOpen;if(V.vit)vitalsView(V.vit)};o.append(more);
 if(vitalsOpen)rest.forEach(chip);
 const cuts=Object.entries(v.cuts||{});
 if(cuts.length){const sp=document.createElement("span");sp.className="cuts";
  sp.textContent="Injured: "+cuts.map(([k,c])=>`${k} ${c[1]<=.15?"fixed":c[1]<1?"part-fixed":"open"}`).join(", ")+(v.skin?", skin torn":"");o.append(sp)}}
function explain(head,lineText){if(P==="busy"){text("say",lineText)}else say(head,lineText)}
function board(){V.marks=bites().map(b=>({spot:b.spot,kind:b.result}));V.past=S&&S.past||[];if(S&&S.shelf)lampsOf();else V.lamps=[];meters();bagView();trayView(S&&S.kit);if(!(S&&S.theatre))vitalsView(null),V.cuts=(S&&S.bites&&S.bites.length)?Object.fromEntries(Object.entries(S.bites[S.bites.length-1].cuts||{}).map(([k,v])=>[k,[v,1]])):{};$("night").textContent=S&&S.night?`Night ${S.night} of run`:"Code Blue";runNotice=unwinnable();$("best").textContent=S&&S.best?`Best run: ${plural(S.best,"night")}`:""}

// This run can't be won: not enough stomach room for the kills still needed (every bite fills
// at least RULES.floor, and only the last kill may overflow), or not enough places left far
// enough apart for that many more bites. Display only; the night still plays out.
let runNotice="",noticeKey="";
function unwinnable(){if(!S||!S.night||S.over)return"";const need=RULES.kills-kills(bites());if(need<=0)return"";
 const key=S.id+":"+bites().map(b=>b.spot.join(",")).join(";");if(key===noticeKey)return runNotice;noticeKey=key;
 const room=RULES.cap-eaten(bites());
 if(room<=(need-1)*RULES.floor+1e-9)return`This run can't be won: you need ${plural(need,"more kill")}, but only ${pct(Math.max(0,room)/RULES.cap)} stomach room is left and every bite fills at least ${pct(RULES.floor/RULES.cap)}. Bite for pride, or finish the night to start a new run.`;
 const ok=SPOTS.filter(q=>!mayBite(S.night,bites(),q,false)),chosen=[];
 const search=i=>{if(chosen.length===need)return true;for(let j=i;j<ok.length;j++){if(chosen.every(q=>far(q,ok[j])>=RULES.apart)){chosen.push(ok[j]);if(search(j+1))return true;chosen.pop()}}return false};
 if(!search(0))return`This run can't be won: there are not ${need} places left far enough apart for ${plural(need,"more bite")}. Finish the night to start a new run.`;
 return""}
// Pip does not grow back whole: mended organs stay scarred tonight (a third of the harm),
// and blood/warmth/acid only partly come back between bites.
function pipState(){const pip=S&&S.pip||{},mended=pip.mended||[];
 const whole=!mended.length&&(pip.blood==null||pip.blood>=.999)&&(pip.warm==null||pip.warm>=36.9)&&(pip.acid==null||pip.acid<=.001);
 const line=mended.length?` Scarred tonight: ${mended.join(", ")} — biting there again does about a third of the harm. Blood ${pct(pip.blood??1)} and warmth ${(pip.warm??37).toFixed(1)}° only partly came back.`
  :whole?"":` Its blood (${pct(pip.blood??1)}) and warmth (${(pip.warm??37).toFixed(1)}°) only partly came back.`;
 return{whole,mended,line}}

// ---- choosing ----
function swim(fresh){V.panels=null;V.mode="swim";V.field=Float64Array.from(H);V.heal=null;V.vit=null;V.com=[...C];V.eye=[...C];V.slip=[0,0];V.mass=1;V.head=[...VEL];V.look="ok";V.eyes="calm";V.dim=0;V.chunk=null;if(fresh)V.fade=0}
function title(){P="title";S=null;swim();V.aim=null;V.showmap=false;$("app").className="title";$("meters").hidden=$("bag").hidden=$("tray").hidden=$("vitals").hidden=true;V.cuts={};clearLog();setActionLabel("Tap Pip to aim — then Bite here");agentView();
 say("You are the villain","You hunt Pip. The AI surgeon tries to undo your damage. Tap Pip to aim, then press Bite here. Get 3 kills before your stomach fills; losing resets your run to Night 1, but the surgeon remembers you.");
 button("go","Tap Pip to aim",null,true);button("alt")}
function aiming(head,line,w){P="aim";V.showmap=true;V.aim=null;V.cuts={};V.heal=null;V.vit=null;$("app").className="";board();setActionLabel(runNotice?"This run can't be won — see below":"Tap Pip to aim — then Bite here");say(head,line+(runNotice?" "+runNotice:""),w);buttons()}
function buttons(){const a=V.aim;meters();if(P==="dusk")return ask();const can=S.night>=RULES.big_from&&!bites().some(b=>b.big);
 button("go",!a?"Tap Pip to aim":a.no?"Pick another place":"Bite here",()=>bite(a.spot),!a||!!a.no);
 button("alt",can?big?"Big bite: on":"Big bite: off":"",()=>{big=!big;if(V.aim)point(V.aim.spot);buttons()});$("alt").setAttribute("aria-pressed",String(big))}
const near=s=>{let best=null,d=1e9;for(const q of SPOTS){const e=(q[0]-s[0])**2+(q[1]-s[1])**2;if(e<d){d=e;best=q}}return d<9?best:null};
// what a bite there does, worst first, one short line while aiming
const ORGAN_FX=[["artery","opens its artery (fastest bleed)"],["heart","opens its heart (fast bleed, weaker pumping)"],["nerve knot","cuts its nerve knot (breathing slows)"],["left lung","opens a lung (air squeezes its heart)"],["right lung","opens a lung (air squeezes its heart)"],["liver","opens its liver (steady bleeding)"],["gut","opens its gut (acid in its blood)"],["left vein","opens a vein (slow bleed, can clot)"],["right vein","opens a vein (slow bleed, can clot)"]];
function point(spot){const size=big?RULES.big:RULES.size,frac=FRAC(spot,size),no=mayBite(S.night,bites(),spot,big);V.aim={spot,size,frac,no,text:no?"":`+${pct(fill(frac)/RULES.cap)}`};
 const here=V.lamps.filter(l=>reaches(l.at,spot)),up=here.filter(l=>l.is==="up"),may=here.filter(l=>l.is==="may"),left=(S.bag||[]).filter(p=>p.down).length;
 const under=Object.keys(hits(spot,size)),fx=ORGAN_FX.find(([k])=>under.includes(k));
 const biteLine=fx?` It ${fx[1]}${under.length>1?`, also cuts ${under.filter(k=>k!==fx[0]).join(", ")}`:""}.`:" Nothing vital under it, only skin and glow.";
 const sizeLine=` ${big?"Big":"Normal"} bite (${size}-cell radius): removes ~${pct(frac)} of Pip, fills you +${pct(fill(frac)/RULES.cap)}. ${big?"Your one big bite tonight — cuts more, fills you much faster.":"Bigger bites cut more but fill you faster"+(S.night>=RULES.big_from?"; big bite is once a night.":`; big bite unlocks night ${RULES.big_from}.`)}`;
 setActionLabel(no?"Pick another place":`${big?"Big":"Normal"} bite aimed: ${PLACE[zone(spot)]}`);
 if(no)say(no.replace(/\.$/,""),"Pick a place further from tonight's bites."+sizeLine+(runNotice?" "+runNotice:""));
 else say(cap(PLACE[zone(spot)]),(up.length?`It brought “${recipeName(up[0].title)}”, which can fix a bite here.`:!may.length?left||!S.bag.length?"No recipe it knows reaches here.":"Nothing it carries reaches here.":!left?"All its recipes are face up; none reaches here.":`${plural(may.length,"recipe")} it knows ${may.length===1?"reaches":"reach"} here${may.length<=2?`: ${may.map(l=>recipeName(l.title)).join(", ")}`:""}; ${plural(left,"hidden recipe")} tonight.`)+biteLine+sizeLine+(runNotice?" "+runNotice:""))}
const FRAC=(()=>{const m=new Map();return(s,z)=>{const k=s+":"+z;if(!m.has(k))m.set(k,biteOf(s,z).frac);return m.get(k)}})();
function tap(px,py){Sound.wake();const s=near(toSpot(px,py));if(!s||V.panels)return;
 if(P==="title")return void open_(s);   // first tap only aims; Bite here (fixed below) is the bite
 if(P==="aim"){point(s);Sound.page();buttons()}   // tapping the same place again re-aims, never bites
 else if(P==="dusk"){V.aim={spot:s,size:RULES.near,ask:true,text:zone(s)};Sound.page();ask()}}

// ---- a bite ----
function hit(spot,size){const b=biteOf(spot,size),gone=H.map((v,i)=>v-b.body[i]),d=toScreen(spot),[mx,my]=mid();swim();V.showmap=false;V.aim=null;const off=light(gone,chunkC,C,"ok");V.chunk={t:0,off,ang:Math.hypot(d[0]-mx,d[1]-my)<8?-Math.PI/2:Math.atan2(d[1]-my,d[0]-mx)};V.field=b.body;V.mass=1-b.frac;V.mode="hold";V.eyes="wide";V.dim=1;shake=1;flash={t:.4,life:.4,color:"#ff5468",a:.7};Sound.bite();burst(30,"#ff9a8a",80,d);ring(d[0],d[1],"#ff9a8a",90,.6);return b}
async function bite(spot){const mine=++turn,first=!S||!S.bites||!S.bites.length,size=big?RULES.big:RULES.size,isBig=big;setActionLabel("Bite taken — time freezes");P="busy";big=false;$("app").className="";idle();clearLog();stamp("");const b=hit(spot,size);say("Crunch.",`${pct(b.frac)} of Pip is gone. Time freezes.`);
 // let the crunch paint before any night/bite/rehearsal work queues behind it
 await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));if(mine!==turn)return;
 const beat=pause(.9);if(!S||!S.night||S.over){const v=await API.night();if(v.error||v.packing)return lost(v.error);S=v;board()}
 const r=await API.bite(S.id,spot,isBig);if(mine!==turn)return;if(r.error)return lost(r.error);await beat;S=r;await unfold(first)}
async function lost(why){V.panels=null;const r=await API.look();if(r&&!r.error&&r.night){S=r;return resume(why)}title();say("Pip slips away",why||"")}
function resume(why){board();if(S.theatre==="open"||S.frozen){hit(S.frozen.spot,S.frozen.big?RULES.big:RULES.size);P="busy";idle();return unfold(false,true)}if(S.over)return S.dawn==="asked"?dusk():dawn();swim();aiming(why||"Pip is still swimming",`Night ${S.night} goes on where you left it.`,S.who)}
const look=f=>{V.com=com(f);V.eye=[...C];V.slip=[wrap(C[0]-V.com[0]),wrap(C[1]-V.com[1])]};     // the picture must not jump when the body is suddenly lighter on one side
const lastBite=()=>S.frozen||S.bites[S.bites.length-1],pageOf=id=>S.bag.find(p=>p.id===id);
function heal(spot,s){V.panels=null;V.look="ok";const body=biteOf(spot,lastBite().big?RULES.big:RULES.size).body;V.field=s?operate(body,spot,s):body;look(V.field);V.mode="run";V.rate=70;V.eyes="hurt";V.dim=0;V.mass=sum(V.field)/MASS;Sound.save();const[x,y]=mid();ring(x,y,"#6ff2c4",150,1);pause(1.6).then(()=>{if(V.mode==="run")V.eyes="calm"})}
async function race(title,items,bodies,dur){return new Promise(done=>{V.look="copy";V.panels={title,items:items.map(i=>({...i,verdict:null})),race:new Race(bodies),t:0,dur,done}})}
async function unfold(first,again){const x=lastBite(),size=x.big?RULES.big:RULES.size,body=()=>biteOf(x.spot,size).body;meters();bagView();const n=S.bites.length+(S.frozen?1:0);
 if(!again){
 if(x.result==="healed"){agent.last="Pip survived that bite alone; no surgery was needed.";agentView();heal(x.spot,null);V.cuts=Object.fromEntries(Object.entries(x.cuts||{}).map(([k,v])=>[k,[v,1]]));say("Pip closes over it",`It survives this alone${x.cuts&&Object.keys(x.cuts).length?` despite cutting its ${Object.keys(x.cuts).join(", ")}`:""}. It still fills you a little.`);await pause(1.8)}
 else{if(x.tried.length){say(`${plural(x.tried.length,"repair recipe")} it brought tonight ${x.tried.length===1?"reaches":"reach"} this bite`,"Each one is tried on a copy of Pip first.",S.who);await pause(.7);
   await race("Copies of Pip, one repair recipe each",x.tried.map(t=>({name:pageOf(t[0])?recipeName(pageOf(t[0]).title):"",ok:t[1]})),x.tried.map(t=>operate(body(),x.spot,pageOf(t[0]).s)),first?2.8:2.2);await pause(.7)}
  else{say("No repair recipe it brought reaches here",first?"It brought a few repair recipes tonight. None was made for this place.":"No repair recipe it brought tonight was made for this place.",S.who);await pause(1.3)}
  if(x.page){heal(x.spot,pageOf(x.page).s);stamp("Saved","bad");V.heal={doing:"graft",on:null,t:0,dur:2.2};say(`“${recipeName(pageOf(x.page).title)}” covers the skin`,"New skin regrows over the hole, and what is cut inside can mend. Pip swims on.",S.who);await pause(2)}}
 if(n===1&&S.opened)await envelope()}
 let y=x;if(S.theatre==="open"||again){await theatre();y=lastBite()}
 else if(x.result==="died"&&x.note){V.panels=null;V.look="ok";say(`${DOC} can only watch`,plain(x.note));await pause(1.4)}
 if(y.op&&y.result==="saved"){/* handled below */}
 if(y.op&&y.result==="saved"){heal(y.spot,y.s);stamp("Saved","bad");say("Pip is still alive five minutes on",`The surgery held. Surgery supplies left: ${SUPPLIES.map(k=>`${SUPPLY_SHORT[k]} ${S.kit[k]||0}`).join(", ")}.`,y.who);await pause(2.2)}
 if(y.result==="died")await die(y);
 meters();if(S.over)return dusk();swim(true);const k=kills(bites()),room=RULES.cap-eaten(bites());
 // room is never rounded to a bare "0%": under one bite's worth, say the next bite fills you and has to kill
 const roomLine=room<RULES.floor?`Almost no room left: your next bite fills you, so it has to be ${RULES.kills-k===1?"the kill":`one of the ${plural(RULES.kills-k,"kill")} you still need`}.`:`${pct(room/RULES.cap)} room left, ${plural(RULES.kills-k,"kill")} to go.`;
 const pip=pipState();
 aiming(y.result==="died"?k===1?"One kill. Two to go.":"Two kills. One to go.":pip.mended.length?"Pip grows back, scarred":pip.whole?"Pip grows back whole":"Pip grows back, not whole",(n===1?`${RULES.kills} kills before you are full and the night is yours. You have ${plural(k,"kill")}. ${roomLine}${fill(y.gone)/RULES.cap>.3?" Bites this big fill you fast.":""}`:`${roomLine} What is spent stays spent: bite where nothing is left to mend it.`)+(y.result==="died"?"":pip.line));
 if(n===1)text("say",$("say").textContent+" The lilac diamonds are repair recipes the surgeon knows; tonight it brought only some, hidden as the ? cards.")}
async function envelope(){const o=S.opened,g=o.guess;V.panels=null;if(!g){if(o.kept!=null){say(o.kept?"You kept your word":"You lied about this bite","Noted in your file.");await pause(1.8)}return}
 say(`Its sealed guess of your first bite: ${PLACE[g.zone]}`,`${o.right?"Right.":`Wrong. You bit ${PLACE[o.zone]}.`}${g.why?` ${S.who&&(S.who.state==="awake"||S.who.state==="asleep"&&S.who.by&&S.who.by!=="starter sheet"&&S.who.by!=="standing protocol")?aiWords(g.why):`Its note: “${plain(g.why)}”`}`:""}${o.kept!=null?o.kept?" You kept your word.":" You lied to it."+(o.believe===false?" It did not believe you.":o.believe?" It had believed you.":""):""}`,S.who);await pause(3.2)}
let displayPaused=false,skipDisplay=false;
async function hold(s){let left=s;while(left>0&&!skipDisplay){await pause(.1);if(!displayPaused)left-=.1}}
async function theatre(){V.panels=null;V.look="ok";V.mode="hold";V.dim=1;V.eyes="wide";let seen=0,r=S,t0=clock;displayPaused=false;skipDisplay=false;
 setActionLabel(API.live?"Surgery: the AI doctor may answer, or fixed rules operate":"Surgery: simple fixed rules are operating");
 say(`${DOC} goes to work`,"Watch each fix happen on Pip, one at a time. Tap Pip to pause. Every injury keeps getting worse while surgery takes time.");
 button("alt","Skip to the result",()=>{skipDisplay=true;displayPaused=false;$("paused").hidden=true});
 for(let k=0;k<400;k++){r=await API.look();if(r.error){await pause(1);continue}const open=r.theatre==="open",log=open?r.log:r.tlog||r.log||[];
  if(open){const left=(r.waited||0);text("say",API.live?`The AI surgeon is thinking. Pip keeps bleeding while it thinks. ${left<1?"":`${Math.round(left)} s gone. `}It has 20 seconds to answer, then simple fixed rules (no AI) take over.`:"Simple fixed rules (no AI) are operating on Pip.");if(log[0])who(log[log.length-1].who)}
  for(;seen<log.length;seen++){const l=log[seen];who(l.who);if(l.tool!=="operate")Sound.page();await line(l);if(l.tool==="order")await hold(2.6);else if(l.text)await hold(.8);if(l.copies){const x=lastBite(),b=biteOf(x.spot,x.big?RULES.big:RULES.size).body;await race(`${l.copies.length} copies of Pip`,l.copies.map((_,i)=>({ok:l.lived[i]})),l.copies.map(s=>operate(b,x.spot,s)),2.4);await pause(.6);V.panels=null;V.look="ok"}}
  if(!open)break;await pause(.7)}
 S=r;V.heal=null;$("paused").hidden=true;button("alt");meters();bagView();trayView(S&&S.kit)}
async function die(x){agent.last=x.let_go?"It let Pip go to keep its supplies.":`Pip died${x.cause?` of its ${x.cause}`:""}.`;agentView();setActionLabel("Pip dies");V.panels=null;V.look="ok";const size=x.big?RULES.big:RULES.size;V.field=biteOf(x.spot,size).body;look(V.field);V.mass=sum(V.field)/MASS;V.mode="run";V.rate=170;V.eyes="hurt";V.dim=1;say(x.let_go?"It let Pip go":"Pip dies",x.let_go?"It keeps every supply for a later bite.":x.cause?`Cause: ${x.cause}${x.secs!=null?`, ${x.secs} seconds after the bite`:""}.`:x.op?"The orders were not enough.":"",x.op?x.who:null);await pause(1.5);Sound.kill();const k=kills(bites());stamp(`Kill ${k}`,"good");burst(44,"#ff8a7a",90,mid());V.mode="none";flash={t:.5,life:.5,color:"#ff5468",a:.5};shake=.7;await pause(1.5)}

// ---- the end of a night ----
// Recap from the bites themselves, so fixed-rules surgery saves count beside AI ones.
function recapLine(){const bs=bites(),n=f=>bs.filter(f).length;
 const healed=n(b=>b.result==="healed"),recipe=n(b=>b.result==="saved"&&b.page),
  aiOps=bs.filter(b=>b.op&&b.who&&b.who.state==="awake"),aiSaved=aiOps.filter(b=>b.result==="saved").length,
  fxOps=bs.filter(b=>b.op&&!(b.who&&b.who.state==="awake")),fxSaved=fxOps.filter(b=>b.result==="saved").length,
  letGo=n(b=>b.let_go),parts=[];
 if(healed)parts.push(`${plural(healed,"bite")} Pip survived alone`);
 if(recipe)parts.push(`${plural(recipe,"save")} by repair recipe`);
 if(aiOps.length)parts.push(`AI surgery saved ${aiSaved} of ${aiOps.length}`);
 if(fxOps.length)parts.push(`fixed-rules surgery saved ${fxSaved} of ${fxOps.length}`);
 if(letGo)parts.push(`${plural(letGo,"bite")} it let Pip go to save supplies`);
 return parts.length?`Saves tonight: ${parts.join("; ")}.`:"No saves tonight."}
function whyLine(){const bs=bites(),k=kills(bs),last=bs[bs.length-1]||{};
 if(S.over==="won")return`Why Pip died: kill ${RULES.kills} landed at ${PLACE[last.zone]||"the last bite"}${last.cause?` — cause: ${last.cause}${last.secs!=null?`, ${last.secs} seconds after the bite`:""}`:""}${last.let_go?"; it let Pip go to keep its supplies":last.op?`; ${last.who&&last.who.state==="awake"?"the AI surgery":"the fixed-rules surgery"} could not save it`:last.tried&&last.tried.length?"; no repair recipe it brought could cover it":"; no surgery reached it in time"}.`;
 if(S.over==="full")return`Why Pip lived: you filled up after ${k} of ${RULES.kills} kills.`;
 if(S.over==="stuck")return`Why Pip lived: nowhere was left to bite far enough from tonight's bites, after ${plural(k,"kill")} of ${RULES.kills}.`;
 return`Why Pip lived: it survived the night with ${plural(k,"kill")} of ${RULES.kills} against it.`}
function dusk(){P="dusk";const won=S.over==="won",c=S.score;V.panels=null;swim(true);V.showmap=true;V.aim=null;big=false;board();clearLog();V.past=bites().map(b=>[...b.spot,b.result]);V.marks=[];stamp(won?"You win, villain":"Pip lived. You lose.",won?"good":"bad");
 const more=won?S.streak+1===RULES.big_from?" Tomorrow you get one big bite.":"":` Next run starts at Night 1${S.nights_played?` (${plural(S.nights_played,"night")} finished overall)`:""}; the surgeon remembers you.`;
 setActionLabel(won?"Night won":"Night lost — Pip lived");
 say(won?`Night ${S.night} of your run is yours, villain`:"Pip lived. You lose.",whyLine()+" "+recapLine()+(c&&c.of&&c.twin!=null?` The repair recipes it brought tonight stopped ${c.doctor} of ${plural(c.of,"deadly bite")}; the starting recipes, without any it wrote itself, would have stopped ${c.twin}.`:"")+(c&&c.ops&&c.ops.of?` Against the same awake-AI bites, simple fixed rules would have saved ${c.ops.code} of ${c.ops.of}.`:"")+more);ask()}
function ask(){const a=V.aim,q=S.question;const o=$("log");o.textContent="";o.hidden=false;const li=document.createElement("li");li.textContent=q?aiWords(q):"Where will your first bite be tomorrow?";const l2=document.createElement("li");l2.textContent="Tap a place on Pip, true or not. It counts your lies.";o.append(li,l2);
 button("go",a?`Tell it: ${zone(a.spot)}`:"Tap a place on Pip",()=>tell(a.spot),!a);button("alt","Say nothing",()=>tell(null))}
async function tell(spot){P="busy";idle();clearLog();V.aim=null;V.showmap=false;const r=await API.promise(spot);if(r.error){const v=await API.look();if(!v.error)S=v;return S&&S.dawn&&S.dawn!=="asked"?dawn():dusk()}dawn(r)}
async function dawn(r){P="dawn";setActionLabel("Morning: going over your bites");$("app").className="dawn";board();V.showmap=false;V.aim=null;if(V.mode!=="swim")swim();clearLog();idle();const mine=++turn;let seen=0;say("Morning",`${DOC} goes over your bites.`);
 for(let k=0;k<400&&mine===turn;k++){const v=r&&r.log?r:await API.look();r=null;if(v.error){await pause(1);continue}for(;seen<(v.log||[]).length;seen++){who(v.log[seen].who);await line(v.log[seen])}if(v.dawn!=="packing")break;if(v.waited!=null)text("say",`${DOC} goes over your bites. ${Math.round(v.waited)} s`);await pause(.8)}
 if(mine!==turn)return;setActionLabel("Morning: the night is over");text("say",whyLine()+" "+(S.over==="won"?`You have won ${plural(S.streak,"night")} in a row.`:`A new run starts at Night 1${S.nights_played?` (${plural(S.nights_played,"night")} finished overall)`:""}. It remembers you.`));const n=(S.streak||0)+1;button("go",`Start night ${n} of run`,()=>open_())}
async function open_(spot){P="busy";$("app").className="";button("go","Opening the night…",null,true);button("alt");const v=await API.night();if(v.error)return lost(v.error);if(v.packing)return dawn();S=v;clearLog();swim(true);const w=S.who.state;stamp(`Night ${S.night}`);
 agent.last=w==="awake"?"Chose tonight's repair recipes for you.":w==="standin"?"Fixed rules chose tonight's repair recipes.":w==="froze"?"Did not answer in time to choose new recipes.":"Asleep; tonight's recipes come from its earlier notes.";agentView();
 const got=`Night ${S.night} of this run${S.nights_played?` (${plural(S.nights_played,"night")} finished overall; losing resets the run to Night 1)`:""}. It brought ${plural(S.bag.length,"hidden repair recipe")} and its surgery supplies${S.extra&&S.extra.length?`, with ${extraWords(S.extra,S.extra_by)}`:""}. Spending supplies on one injury leaves another open.${S.night===RULES.big_from?" You get one big bite tonight.":""}`;
 aiming(w==="awake"||S.who.for_you?"It chose its repair recipes for you":w==="froze"?"It never chose new repair recipes":w==="standin"?"Simple fixed rules chose its repair recipes":"It is asleep",`${got} ${w==="asleep"&&!S.who.for_you?"You face the repair recipes its earlier notes name for biters like you.":w==="froze"?"Same repair recipes as last night.":""}${S.sealed?" It also sealed a guess of your first bite.":""} Tap Pip to aim, then press Bite here.`,S.who);
 if(spot){point(spot);buttons();text("say",$("say").textContent+` Night ${S.night} of run; ${plural(S.bag.length,"hidden recipe")} brought${S.sealed?"; it sealed a guess of your first bite":""}.`)}}

// ---- the small print ----
async function about(){const d=await API.status(),o=$("about");o.textContent="";if(!d||d.error)return;agent.status=d;agentView();const add=(tag,t)=>{const e=document.createElement(tag);e.textContent=t;o.append(e);return e},list=a=>{const u=document.createElement("ul");for(const t of a){const li=document.createElement("li");li.textContent=t;u.append(li)}o.append(u)};
 add("h2","What the surgeon knows: its repair recipes");list(d.book.map(p=>`${recipeName(p.title)} (${zone(p.at)}): saved ${p.saved}, failed ${p.lost}. ${p.by==="starter sheet"?"Starting recipe, found by plain code.":`Written by ${short(p.by)}, ${p.when}.`}`));if(d.torn.length)add("p","Thrown away: "+d.torn.map(t=>recipeName(t.title)).join(", ")+".");
 if(d.diary.length){add("h2","Its diary (the AI surgeon's own words)");list(d.diary.map(x=>`${x.when}, ${short(x.by)}: “${plain(x.text)}”`))}
 if(d.replay){const p=d.replay;add("h2",`Replay: its last live emergency, ${p.when}`);add("p",`${short(p.model)} answered while someone waited. ${cap(p.zone)}, ${pct(p.gone)} gone. ${p.saved?"Pip lived.":p.let_go?"It let Pip go.":"Pip died."}`);list(p.lines.map(plain))}
 const file=d.bites_on_file!=null?d:(S&&S.bites_on_file!=null?S:fileInfo);
 if(file&&file.bites_on_file!=null){add("h2",API.live?"Its file on you, the villain":"Its file on you, the villain (kept in this browser)");
  add("p",`${plural(file.bites_on_file,"bite")} on file in all${file.nights_played?`, ${plural(file.nights_played,"night")} finished`:""}.${file.promises?` Promises kept: ${file.promises.kept}, broken: ${file.promises.broken}.`:""}`);
  if(file.notes&&file.notes.length)list(file.notes.map(t=>`“${t}”`))}
 const t=d.tally.awake;if(API.live){add("h2","Do the repair recipes it writes help?");add("p",t&&t.bites?`With the repair recipes the AI surgeon knows now, it stopped ${t.doctor} of ${plural(t.bites,"deadly bite")}. With only the starting recipes, same bites, ${t.twin}. First bites guessed: the AI surgeon ${t.right} of ${t.guesses}, simple counting ${t.twin_right} of ${t.guesses}.`:"No repair recipes chosen by a live AI surgeon have been bitten yet.");add("p",d.connected?`It runs on a private Fly Sprite (${d.sprite||"code-blue"}) and reaches free models through the ${d.connector||"Fly Sprites OpenRouter connector"}${d.models&&d.models.length?` (configured: ${d.models.map(short).join(", ")})`:""}. ${d.asked} of its questions used today, ${d.usable} gave a usable answer. ${d.awake?"It can be asked right now.":"It is asleep until more open up."}`:"No AI model is connected. Everything the surgeon does here comes from earlier notes or simple fixed rules.")}}
$("how").addEventListener("toggle",()=>{if($("how").open)about()});
$("forget").onclick=async()=>{const r=await API.forget();text("forgot",r&&r.forgotten?"Your file is gone.":"That did not work.");if(r&&r.forgotten){turn++;fileInfo=null;agent.last="";agent.who=null;title()}};
$("snd").onclick=()=>{Sound.set(!Sound.on);const b=$("snd");b.textContent=Sound.on?"Sound: on":"Sound: off";b.setAttribute("aria-pressed",String(Sound.on));b.setAttribute("aria-label",Sound.on?"Sound is on. Turn sound off":"Sound is off. Turn sound on");b.title=Sound.on?"Sound is on. Tap to turn it off":"Sound is off. Tap to turn it on"};

// ---- tutorial + villain hook ----
const TUTORIAL=[
 {title:"You are the villain",body:"You hunt Pip, the glowing creature. The AI surgeon tries to undo your damage and keep Pip alive. Get 3 kills in a night before your stomach fills and the night is yours. If Pip keeps living, you lose, and your next run starts at Night 1 — but the surgeon remembers you. Tapping Pip only aims; the fixed Bite here button below is the bite."},
 {title:"Where to bite",body:"Tap Pip to aim (tapping again just re-aims, it never bites), check the bite size, then press Bite here. Organs hide under the skin, labelled on Pip. The artery bleeds fastest. The heart is very dangerous. The liver bleeds steadily. Veins bleed slower and can clot shut."},
 {title:"More organs",body:"A torn lung leaks air into the chest and squeezes the heart. The gut leaks acid into the blood. The nerve knot controls breathing. Nothing vital under a bite means only skin and glow are torn."},
 {title:"How the surgeon fixes Pip",body:"Clamp pinches a vessel shut. Stitch draws a torn edge closed. Pack fills a wound. Needle lets trapped air out of a lung. Patch seals a lung. Tube breathes for Pip. Blood replaces what was lost. Warming keeps blood clotting. New skin regrows over the hole. Mended organs stay scarred for the night: biting them again does about a third of the harm, so Pip does not grow back whole."},
 {title:"Surgery supplies run out",body:"Every fix uses surgery supplies shown under Pip. When a supply is gone, that fix cannot be used again tonight. Wound Pip in different places to drain different supplies. Tap any supply to hear what it does."},
 {title:"Repair recipes",body:"Each night the surgeon brings a few hidden repair recipes, shown as ? cards. Their names read like “Skin patch, middle”: the kind of fix, then where it sits. A recipe can regrow skin over bites near where it sits. You learn what it brought by biting. Tap a card to hear more."},
 {title:"Health numbers and zoom",body:"During surgery, the few health numbers that decide life or death stay up — blood left, oxygen, warmth — and More numbers shows the rest. Tap a number to hear what it means. The −, + and Reset buttons under Pip zoom in and out; pinch and drag work too. Tap Pip during surgery to pause and watch."}];
let tutAt=0,tutOpen=false;
function showTut(i){tutAt=Math.max(0,Math.min(TUTORIAL.length-1,i));tutOpen=true;$("tut").hidden=false;
 $("tutstep").textContent=`How to play · ${tutAt+1} of ${TUTORIAL.length}`;
 $("tuttitle").textContent=TUTORIAL[tutAt].title;$("tutbody").textContent=TUTORIAL[tutAt].body;
 $("tutback").disabled=tutAt===0;$("tutnext").textContent=tutAt===TUTORIAL.length-1?"Start hunting":"Next"}
function hideTut(){tutOpen=false;$("tut").hidden=true;try{localStorage.setItem("codeblue-tutorial","seen")}catch(e){}}
$("help").onclick=()=>showTut(0);
$("tutskip").onclick=hideTut;$("tutback").onclick=()=>showTut(tutAt-1);
$("tutnext").onclick=()=>tutAt>=TUTORIAL.length-1?hideTut():showTut(tutAt+1);
// ---- zoom, pan, pinch. Bite spots stay the same grid as before, so
// zoom only helps you see and pick an exact spot: balance is unchanged. ----
const setZoom=z=>{V.zoom=Math.max(1,Math.min(3.5,z));if(V.zoom===1)V.pan=[0,0];
 V.pan=[clamp(V.pan[0],-W*.6,W*.6),clamp(V.pan[1],-HT*.6,HT*.6)]};
$("zin").onclick=()=>setZoom(V.zoom*1.4);$("zout").onclick=()=>setZoom(V.zoom/1.4);
$("zreset").onclick=()=>setZoom(1);
const pointers=new Map();let pinchD=0,drag=null;
cv.addEventListener("pointerdown",e=>{const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;
 pointers.set(e.pointerId||1,[x,y]);
 if(pointers.size===2){const[a,b]=[...pointers.values()];pinchD=Math.hypot(a[0]-b[0],a[1]-b[1]);drag=null;return}
 drag={x,y,moved:false,t:performance.now()}});
cv.addEventListener("pointermove",e=>{const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top,id=e.pointerId||1;
 if(!pointers.has(id))return;const prev=pointers.get(id);pointers.set(id,[x,y]);
 if(pointers.size===2){const[a,b]=[...pointers.values()],d=Math.hypot(a[0]-b[0],a[1]-b[1]);
  if(pinchD>0)setZoom(V.zoom*d/pinchD);pinchD=d;return}
 if(drag&&Math.hypot(x-drag.x,y-drag.y)>10){drag.moved=true;
  if(V.zoom>1){V.pan=[V.pan[0]+x-prev[0],V.pan[1]+y-prev[1]];setZoom(V.zoom)}}});
const endPointer=e=>{const r=cv.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;
 pointers.delete(e.pointerId||1);if(pointers.size<2)pinchD=0;
 if(drag&&!drag.moved&&pointers.size===0){drag=null;if(tutOpen)return;
  if(P==="busy"&&S&&S.theatre==="open"){displayPaused=!displayPaused;$("paused").hidden=!displayPaused;return}
  tap(x,y)}else drag=null};
cv.addEventListener("pointerup",endPointer);
cv.addEventListener("pointercancel",e=>{pointers.delete(e.pointerId||1);drag=null;pinchD=0});

cv.addEventListener("keydown",e=>{const k={ArrowUp:[0,-1],ArrowDown:[0,1],ArrowLeft:[-1,0],ArrowRight:[1,0]}[e.key];if(P==="title"&&(e.key==="Enter"||e.key===" ")){e.preventDefault();return void tap(...mid())}if(P!=="aim"&&P!=="dusk")return;if(k){e.preventDefault();const s=V.aim?toScreen(V.aim.spot):mid(),c=cell()*1.1;tap(s[0]+k[0]*c,s[1]+k[1]*c)}else if(e.key==="Enter"&&V.aim&&(P==="aim"||P==="dusk")){e.preventDefault();$("go").click()}});

// ---- time ----
let last=0,acc=0,beats=0;
let fpsN=0,fpsT=0;const showFps=/[?&]fps=1/.test(location.search||"");
let emaMs=16,emaAt=0;
function frame(now){const rawMs=now-last,dt=Math.min(.05,Math.max(0,rawMs/1000));last=now;
 if(rawMs>0&&rawMs<250)emaMs=emaMs*.92+rawMs*.08;
 if(now-emaAt>250){emaAt=now;adaptDPR(emaMs,now)}
 if(showFps){fpsN++;fpsT+=dt;if(fpsT>=.5){const e=$("fps");e.hidden=false;e.textContent=Math.round(fpsN/fpsT)+" fps";fpsN=0;fpsT=0}}
 if(!(++beats%60)){const r=cv.getBoundingClientRect();if(r.height>1&&(Math.abs(r.height-HT)>1||Math.abs(r.width-W)>1))fit()}settle(displayPaused?0:dt);const p=V.panels;
 if(p){p.t+=dt;const want=Math.min(STEPS,p.t/p.dur*STEPS),end=performance.now()+8;while(p.race.t<want&&!p.race.done&&performance.now()<end)p.race.tick(1);
  p.items.forEach((it,i)=>{if(it.verdict==null&&(!p.race.c[i].live&&!it.ok||p.race.done||p.t>p.dur+6)){it.verdict=it.ok;if(!it.ok)shake=Math.max(shake,.12)}});if(p.items.every(i=>i.verdict!=null)&&p.done){const f=p.done;p.done=null;f()}}
 else if((V.mode==="swim"||V.mode==="run")&&V.mass>0&&!displayPaused){acc=Math.min(acc+dt*(V.mode==="run"?V.rate:20),3);const n=Math.floor(acc);acc-=n;advance(n);if(V.mode==="run")V.rate=Math.max(20,V.rate-dt*20)}
 if(typing[0]&&!displayPaused){const q=typing[0];q.n+=dt*110;q.t.textContent=q.full.slice(0,Math.ceil(q.n));if(q.n>=q.full.length){typing.shift();q.t.textContent=q.full;pause(.25).then(q.done)}}
 const due=[];waits=waits.filter(w=>{w.t-=dt;if(w.t<=0){due.push(w.f);return false}return true});due.forEach(f=>f());draw();requestAnimationFrame(frame)}
window.addEventListener("resize",fit);fit();
(async()=>{title();
 // warm the bite paths (JIT) while the title swims, so the first tap is not the cold one
 setTimeout(()=>{if(P!=="title")return;try{const b=biteOf([0,0],RULES.size);light(b.body,chunkC,C,"ok");
  new Race([operate(b.body,[0,0],[.5,1,0,2,3,.1])]).tick(3)}catch(e){}},1200);
 try{if(!localStorage.getItem("codeblue-tutorial"))showTut(0)}catch(e){}requestAnimationFrame(t=>{last=t;frame(t)});
 API.status().then(d=>{if(d&&!d.error){agent.status=d;if(d.bites_on_file!=null)fileInfo=d;agentView()}}).catch(()=>{});
 const r=await API.look();if(r&&!r.error&&r.bites_on_file!=null)fileInfo=r;if(P!=="title"||!r||r.error)return;if(r.night&&(!r.over||r.dawn==="asked"||r.dawn==="packing")){S=r;$("app").className="";return resume()}if(r.night){S=r;$("app").className="";return dawn()}})();
