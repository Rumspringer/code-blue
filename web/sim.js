// The creature's rules (engine.py) in the browser, so what you watch is the real run, not a film of it.
const N=64,NN=N*N,R=13,T=10,MU=.15,SG=.015,STEPS=300;
const COS=new Float64Array(32),SIN=new Float64Array(32),REV=new Uint8Array(N);
for(let i=0;i<32;i++){COS[i]=Math.cos(-2*Math.PI*i/N);SIN[i]=Math.sin(-2*Math.PI*i/N)}
for(let i=0;i<N;i++){let r=0;for(let b=0;b<6;b++)r|=((i>>b)&1)<<(5-b);REV[i]=r}
function fft1(re,im,off,st,inv){for(let i=0;i<N;i++){const j=REV[i];if(j>i){const a=off+i*st,b=off+j*st;let t=re[a];re[a]=re[b];re[b]=t;t=im[a];im[a]=im[b];im[b]=t}}
 for(let len=2;len<=N;len<<=1){const h=len>>1,sk=N/len;for(let i=0;i<N;i+=len)for(let k=0;k<h;k++){const a=off+(i+k)*st,b=a+h*st,c=COS[k*sk],s=inv?-SIN[k*sk]:SIN[k*sk],x=re[b]*c-im[b]*s,y=re[b]*s+im[b]*c;re[b]=re[a]-x;im[b]=im[a]-y;re[a]+=x;im[a]+=y}}}
function fft2(re,im,inv){for(let y=0;y<N;y++)fft1(re,im,y*N,1,inv);for(let x=0;x<N;x++)fft1(re,im,x,N,inv)}
const KK=new Float64Array(NN);                    // the kernel is even, so its transform is real, and two bodies fit in one transform
{const k=new Float64Array(NN),z=new Float64Array(NN);let s=0;for(let y=0;y<N;y++)for(let x=0;x<N;x++){const d=Math.hypot(y-32,x-32)/R;const v=d<1&&d>0?Math.exp(4-1/(d*(1-d))):0;k[((y+32)%N)*N+(x+32)%N]=v;s+=v}
 for(let i=0;i<NN;i++)k[i]/=s;fft2(k,z,false);KK.set(k)}
const RE=new Float64Array(NN),IM=new Float64Array(NN);
const grow=(v,u)=>{const z=(u-MU)/SG,w=v+(2*Math.exp(-z*z/2)-1)/T;return w<0?0:w>1?1:w};
function pair(a,b){RE.set(a);IM.set(b);fft2(RE,IM,false);for(let i=0;i<NN;i++){RE[i]*=KK[i];IM[i]*=KK[i]}fft2(RE,IM,true);for(let i=0;i<NN;i++){a[i]=grow(a[i],RE[i]/NN);b[i]=grow(b[i],IM[i]/NN)}}
const ZERO=new Float64Array(NN);
function step(a,n=1){const b=Float64Array.from(a);for(let t=0;t<n;t++){ZERO.fill(0);pair(b,ZERO)}return b}
const mod=(x,m)=>((x%m)+m)%m,wrap=d=>mod(d+32,N)-32;
const sum=a=>{let s=0;for(let i=0;i<a.length;i++)s+=a[i];return s};
function com(a){const out=[];for(const axis of [0,1]){const line=new Float64Array(N);for(let y=0;y<N;y++)for(let x=0;x<N;x++)line[axis?x:y]+=a[y*N+x];
 let s=0,c=0;for(let i=0;i<N;i++){s+=line[i]*Math.sin(2*Math.PI*i/N);c+=line[i]*Math.cos(2*Math.PI*i/N)}out.push(mod(Math.atan2(s,c)*N/(2*Math.PI),N))}return out}
const moved=(a,n)=>{const p=com(step(a,n)),q=com(a);return Math.hypot(wrap(p[0]-q[0]),wrap(p[1]-q[1]))};
const H=(()=>{const a=new Float64Array(NN);ORBIUM.forEach((row,i)=>row.forEach((v,j)=>a[(10+i)*N+10+j]=v));return step(a,100)})();
const C=com(H),MASS=sum(H),area=a=>{let n=0;for(let i=0;i<NN;i++)n+=a[i]>.1;return n},AREA=area(H),SPEED=moved(H,20);
const VEL=(()=>{const p=com(step(H,5)),d=[wrap(p[0]-C[0]),wrap(p[1]-C[1])],n=Math.hypot(d[0],d[1]);return[d[0]/n,d[1]/n]})();
function recovered(a){const m=sum(a),n=area(a);return .9*MASS<m&&m<1.1*MASS&&.85*AREA<n&&n<1.15*AREA&&moved(a,20)>.7*SPEED}
function biteOf(spot,size=4){const body=Float64Array.from(H);let gone=0;for(let i=0;i<NN;i++){const y=wrap((i/N|0)-C[0]-spot[0]),x=wrap(i%N-C[1]-spot[1]);if(y*y+x*x<=size*size){gone+=H[i];body[i]=0}}return{body,frac:gone/MASS}}
const facing=s=>s[0]||s[1]?Math.atan2(s[0],s[1]):Math.atan2(VEL[0],VEL[1]);
function mirror(a){const v=VEL,o=new Float64Array(NN),g=(i,j)=>a[mod(i,N)*N+mod(j,N)];for(let y=0;y<N;y++)for(let x=0;x<N;x++){const dy=wrap(y-C[0]),dx=wrap(x-C[1]),d=v[0]*dy+v[1]*dx,py=C[0]+2*v[0]*d-dy,px=C[1]+2*v[1]*d-dx,y0=Math.floor(py),x0=Math.floor(px),fy=py-y0,fx=px-x0;
 o[y*N+x]=g(y0,x0)*(1-fy)*(1-fx)+g(y0+1,x0)*fy*(1-fx)+g(y0,x0+1)*(1-fy)*fx+g(y0+1,x0+1)*fy*fx}return o}
const clip=x=>x<0?0:x>1?1:x;
function operate(body,spot,[graft,boost,turn,reach,width,dose]){const m=mirror(body),a=facing(spot)+turn,qy=C[0]+reach*Math.sin(a),qx=C[1]+reach*Math.cos(a);
 return body.map((v,i)=>{const x=clip(((1-graft)*v+graft*Math.max(v,m[i]))*boost),dy=wrap((i/N|0)-qy),dx=wrap(i%N-qx);return clip(x+dose*(dy*dy+dx*dx<=width*width?1:0))})}
// Many copies at once, a few steps at a time, so the screen can show them racing. The plainly lost stop early, as on the server.
class Race{constructor(bodies){this.c=bodies.map(a=>({a:Float64Array.from(a),live:true,won:false,mass:sum(a)/MASS}));this.t=0;this.done=false}
 tick(n=1){for(let k=0;k<n&&!this.done;k++){const l=this.c.filter(c=>c.live);for(let i=0;i<l.length;i+=2){if(l[i+1])pair(l[i].a,l[i+1].a);else{ZERO.fill(0);pair(l[i].a,ZERO)}}this.t++;
   if(this.t%25===0)for(const c of l){c.mass=sum(c.a)/MASS;if(c.mass<=.1||c.mass>=4)c.live=false}
   if(this.t>=STEPS||!l.length){this.done=true;for(const c of this.c)c.won=c.live&&recovered(c.a)}}return this.done}
 finish(){this.tick(STEPS+1);return this.c.map(c=>c.won)}}
const tryOut=(spot,size,list)=>{const b=biteOf(spot,size).body;return new Race(list.map(s=>s?operate(b,spot,s):b)).finish()};
