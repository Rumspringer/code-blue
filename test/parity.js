// The phone's answers for a list of cases, to be held against Python's.   node parity.js page.html < cases.json
const{open}=require("./dom.js"),fs=require("fs"),q=JSON.parse(fs.readFileSync(0,"utf8")),g=open(process.argv[2]).game;
const out={runs:q.runs.map(([spot,size,list])=>g.tryOut(spot,size,list)),fracs:g.SPOTS.map(s=>[g.biteOf(s,4).frac,g.biteOf(s,5).frac]),zones:g.SPOTS.map(g.zone),axes:g.SPOTS.map(g.axes),spots:g.SPOTS,at:q.at.map(([a,l])=>g.spotAt(a,l)),
 may:q.nights.map(([n,b,s,big])=>g.mayBite(n,b,s,big)),over:q.nights.map(([,b])=>g.over(b))};
// whole operations on Pip's insides: a list of bites with orders on one Pip and one tray, as in a night
if(q.bodies)out.bodies=q.bodies.map(b=>{const p=g.freshPip(),kit=g.trayOf(b.night,b.extra),log=[];for(const x of b.bites){g.wound(p,g.hits(x.spot,x.size),x.skin);if(x.orders)for(const[d,on]of x.orders)log.push(g.act(p,kit,d,on,()=>x.graft));else g.protocol(p,kit,()=>x.graft);g.watch(p);log.push([p.dead,p.t,p.blood,p.warm,p.acid,p.air,p.press,p.ooze,{...kit}]);if(p.dead)Object.assign(p,g.freshPip());else g.restPip(p)}return log});
if(q.bodies){out.hits=g.SPOTS.map(s=>[g.hits(s,4),g.hits(s,5)]);out.extras=q.extras.map(([spots,n])=>g.countExtra(spots,n))}
console.log(JSON.stringify(out));
