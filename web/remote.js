// The live page: the rules, the bag and the doctor are on the Sprite.
const API=(()=>{let me="";try{me=localStorage.getItem("codeblue-me")||""}catch(e){}
 if(!/^[0-9a-f]{16}$/.test(me)){const b=new Uint8Array(8);(window.crypto||{getRandomValues:a=>a.forEach((_,i)=>a[i]=Math.random()*256)}).getRandomValues(b);me=Array.from(b,x=>x.toString(16).padStart(2,"0")).join("");try{localStorage.setItem("codeblue-me",me)}catch(e){}}
 const ask=async(path,body)=>{for(let k=0;;k++)try{const r=await fetch(path,body?{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({me,...body})}:undefined);return await r.json()}catch(e){if(body||k>4)return{error:"The Sprite did not answer. Try again."};await new Promise(r=>setTimeout(r,1000))}};
 return{live:true,night:()=>ask("/api/night",{}),bite:(id,spot,big)=>ask("/api/bite",{id,spot,big}),look:()=>ask("/api/look?me="+me),promise:spot=>ask("/api/promise",{spot}),status:()=>ask("/api/doctor"),forget:()=>ask("/api/forget",{})}})();
