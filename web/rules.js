// The rules of one night (rules.py), the same on the phone and on the Sprite. RULES is rules.json.
const SPOTS=[];for(let y=-RULES.reach;y<=RULES.reach;y++)for(let x=-RULES.reach;x<=RULES.reach;x++)if(y*y+x*x<=RULES.reach**2)SPOTS.push([y,x]);
const same=(a,b)=>a[0]===b[0]&&a[1]===b[1],spotIndex=s=>SPOTS.findIndex(t=>same(s,t));
const ZONES=["middle","nose","front left","left side","back left","tail","back right","right side","front right"];
const axes=([y,x])=>[y*VEL[0]+x*VEL[1],x*VEL[0]-y*VEL[1]];
const spotAt=(ahead,left)=>{const y=ahead*VEL[0]-left*VEL[1],x=ahead*VEL[1]+left*VEL[0];let best=null,d=1e9;for(const s of SPOTS){const q=(s[0]-y)**2+(s[1]-x)**2;if(q<d-1e-12){d=q;best=s}}return best};
const zone=s=>{const[a,l]=axes(s);return Math.hypot(a,l)<3?ZONES[0]:ZONES[1+mod(Math.round(Math.atan2(l,a)*180/Math.PI/45),8)]};
const far=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
const bagSize=n=>RULES.bags[Math.min(n,RULES.bags.length)-1];
const fill=g=>Math.max(RULES.floor,g),reaches=(at,s)=>far(at,s)<=RULES.span;
const eaten=b=>b.reduce((p,q)=>p+fill(q.gone),0),kills=b=>b.filter(q=>q.result==="died").length;
const over=b=>kills(b)>=RULES.kills?"won":eaten(b)>=RULES.cap?"full":SPOTS.some(s=>b.every(q=>far(s,q.spot)>=RULES.apart))?null:"stuck";
const mayBite=(night,b,spot,big)=>spotIndex(spot)<0?"That misses Pip.":b.some(q=>far(spot,q.spot)<RULES.apart)?"You already bit there tonight.":big&&(night<RULES.big_from||b.some(q=>q.big))?"No big bite left.":over(b)?"The night is over.":null;
