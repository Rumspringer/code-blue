// Plays the served page against a running server.   node live.js http://127.0.0.1:PORT [nights] [player] [seed]
const{open}=require("./dom.js"),{play,mulberry}=require("./play.js"),path=require("path"),[,,base,n=2,who="thinker",seed=3]=process.argv;
(async()=>{const calls=[],store={},opts={ms:4,random:mulberry(+seed),store,fetch:async(u,o)=>{const r=await fetch(base+u,o),j=await r.json();calls.push([u.split("?")[0],r.status]);return{json:async()=>j}}},pg=open(path.join(__dirname,"../index.html"),opts),chips=new Set();
 const hook=p=>{const c=p.els.chip;if(!c.hidden)chips.add(c.className)};const o=await play(pg,who,+n,mulberry(+seed),{hook});pg.els.how.open=true;pg.els.how.fire("toggle");await pg.run(.5);const about=pg.els.about.textContent;
 // a reload in the middle of things picks up where it was
 const again=open(path.join(__dirname,"../index.html"),opts);await again.until(()=>again.game.P!=="boot"&&again.game.P!=="title",20);const back=again.game.P;
 again.els.forget.click();await again.run(.5);console.log(JSON.stringify({nights:o,chips:[...chips],about:about.slice(0,1500),bad:calls.filter(c=>c[1]!==200),calls:calls.length,back,forgot:again.els.forgot.textContent,P:again.game.P}))})().catch(e=>{console.error(e);process.exit(1)});
