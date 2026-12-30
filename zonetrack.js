// Persistent zone IDs through one run. Reads and rewrites the step bundles before they are hashed and published.
const fs=require('fs'),path=require('path');
const unrle=(a,N)=>{const o=new Uint8Array(N);let k=0;for(let i=0;i<a.length;i+=2){o.fill(a[i],k,k+a[i+1]);k+=a[i+1];}return o;};
function match(prev,cur){/* prev,cur: {lab, n:Map(id->cells)} -> Map(cur id -> [prev id, overlap]) one to one, largest overlap first */
  const c=new Map();for(let k=0;k<cur.lab.length;k++){const a=cur.lab[k],b=prev.lab[k];if(a&&b){const q=a*256+b;c.set(q,(c.get(q)||0)+1);}}
  const L=[...c].map(([q,n])=>({a:q>>8,b:q&255,n,f:n/Math.min(cur.n.get(q>>8),prev.n.get(q&255))})).filter(x=>x.f>=.3).sort((x,y)=>y.n-x.n),ua=new Set(),ub=new Set(),m=new Map();for(const x of L){if(ua.has(x.a)||ub.has(x.b))continue;ua.add(x.a);ub.add(x.b);m.set(x.a,[x.b,x.f]);}return{m,L};}
function track(dir){const R={};for(const f of fs.readdirSync(dir)){const m=/^([A-Z]+)_f(\d{3})\.json$/.exec(f);if(m)(R[m[1]]=R[m[1]]||[]).push([+m[2],f]);}
  for(const r in R){let prev=null,next=1;for(const[,f]of R[r].sort((a,b)=>a[0]-b[0])){const p=path.join(dir,f),b=JSON.parse(fs.readFileSync(p,'utf8')),Z=b.zones;if(!Z)continue;const lab=unrle(Z.label,Z.nR*Z.nC),n=new Map();for(const v of lab)if(v)n.set(v,(n.get(v)||0)+1);const cur={lab,n,tid:new Map(),age:new Map()};
    const M=prev?match(prev,cur):{m:new Map(),L:[]};for(const z of Z.zones){const h=M.m.get(z.id);if(h){z.tid=prev.tid.get(h[0]);z.age=prev.age.get(h[0])+1;}else{z.tid=next++;z.age=0;const s=M.L.find(x=>x.a===z.id);if(s)z.from=prev.tid.get(s.b);}cur.tid.set(z.id,z.tid);cur.age.set(z.id,z.age);}
    fs.writeFileSync(p,JSON.stringify(b));prev=cur;}}}
module.exports={track,match,unrle};
