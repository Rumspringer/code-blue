// Saves canvas frames of real moments for raster.py.   node shots.js page.html outdir [width height]
const{open,El}=require("./dom.js"),{mulberry,PLAYERS}=require("./play.js"),fs=require("fs"),[,,file,dir,w=360,h=320]=process.argv;El.W=+w;El.H=+h;
(async()=>{const pg=open(file,{random:mulberry(8)}),g=pg.game,done=new Set(),cut=n=>{if(done.has(n))return;done.add(n);fs.writeFileSync(`${dir}/${n}.json`,JSON.stringify(pg.frame()));console.log(n.padEnd(8),pg.words())},r=mulberry(3);
 await pg.run(1);if(pg.els.tutskip&&!pg.els.tut.hidden)pg.els.tutskip.click();cut("title");pg.tap([5,3]);await pg.run(.35);cut("bite");
 for(let k=0;k<4000&&done.size<9;k++){await pg.run(.1);const p=g.V.panels;if(p&&p.items.length>6&&p.t>1.5)cut("theatre");if(p&&p.items.length>1&&p.items.length<6&&p.t>1.1)cut("race");if(g.V.mode==="run"&&g.V.dim===1&&g.V.mass<.8)cut("dying");
  if(g.P==="aim"){const ok=g.SPOTS.filter(s=>!g.mayBite(g.S.night,g.S.bites,s,false)),s=PLAYERS.middle(ok,g,r);pg.tap(s);await pg.run(.6);if(g.S.bites.length===2)cut("aim");if(g.S.night>=2&&g.S.bites.length===2)cut("later");pg.els.go.click()}
  else if(g.P==="dusk"){pg.tap([-3,-4]);await pg.run(.6);cut("dusk");pg.els.go.click()}else if(g.P==="dawn"&&!pg.els.go.hidden)pg.els.go.click()}})().catch(e=>{console.error(e);process.exit(1)});
