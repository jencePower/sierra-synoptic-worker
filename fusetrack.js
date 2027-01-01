/* Identity of FUSION fronts through one run (FTRACK-0.1). Reads finished lines, adds names and history, never changes a line, a point or a type.
   Every point is first moved with the air: fronts travel with about 3/4 of the 925 hPa wind across them (measured on the run of 31 Dec 2026 00Z, r 0.6-0.8).
   The same boundary is there 3 h later if a front of similar direction lies within `tol` km of that place, and if the way back leads to the same front.
   No match means no continuity: a line that finds no counterpart ends, a line without predecessor is new. */
const fs=require('fs'),path=require('path');
const O={version:'FTRACK-0.1',steer:.75,tol:90,tol6:130,angle:45,share:.3,relax:15,link:.2,sys:60};
const D2R=Math.PI/180,km=(a,b)=>[(b[0]-a[0])*111.2*Math.cos((a[1]+b[1])/2*D2R),(b[1]-a[1])*111.2],hyp=Math.hypot,ddeg=(p,x,y)=>[p[0]+x/(111.2*Math.cos(p[1]*D2R)),p[1]+y/111.2];
/* points every ~50 km with length, direction, warm side and wind across (m/s, + = towards the warm side) */
function frame(h,lines){return{h,L:lines.map((l,j)=>{const P=l.pts,n=P.length,w=P.map((p,i)=>{const s=l.f2&&l.f2[i]==='1'?-1:1;return[p[2]*s,p[3]*s];}),d=P.map((p,i)=>{const a=km(P[Math.max(0,i-1)],P[Math.min(n-1,i+1)]),L=hyp(...a)||1;return[a[0]/L,a[1]/L];}),len=P.map((p,i)=>((i?hyp(...km(P[i-1],p)):0)+(i<n-1?hyp(...km(p,P[i+1])):0))/2);return{j,id:l.id,P:P.map(p=>[p[0],p[1]]),w,d,len,un:P.map((p,i)=>l.x2&&l.x2[i]?l.x2[i][2]:null),ty:l.t2||l.ty,tot:len.reduce((a,b)=>a+b,0),
   box:[Math.min(...P.map(p=>p[0])),Math.max(...P.map(p=>p[0])),Math.min(...P.map(p=>p[1])),Math.max(...P.map(p=>p[1]))]};})};}
/* nearest place on a line; null beyond max */
function nearest(p,l,max){const g=max/111.2,c=g/Math.cos(p[1]*D2R);if(p[0]<l.box[0]-c||p[0]>l.box[1]+c||p[1]<l.box[2]-g||p[1]>l.box[3]+g)return null;let b=null;for(let k=1;k<l.P.length;k++){const a=km(p,l.P[k-1]),e=km(p,l.P[k]),dx=e[0]-a[0],dy=e[1]-a[1],t=Math.max(0,Math.min(1,-(a[0]*dx+a[1]*dy)/((dx*dx+dy*dy)||1))),x=a[0]+t*dx,y=a[1]+t*dy,d=hyp(x,y);if(d<=max&&(!b||d<b.d))b={d,u:k-1+t,x,y};}return b;}
/* every point of F against G, dt hours later (or earlier): {j,u,d: km beside the expected place, s: km moved across the front, +: towards its warm side} */
function match(F,G,opt){const o=Object.assign({},O,opt),dt=G.h-F.h,tol=Math.abs(dt)>4?o.tol6:o.tol,C=Math.cos(o.angle*D2R);
 const go=(A,B,s)=>A.L.map(l=>l.P.map((p,i)=>{const v=(l.un[i]==null?0:l.un[i])*o.steer*3.6*dt*s,q=ddeg(p,l.w[i][0]*v,l.w[i][1]*v);let b=null;for(const g of B.L){const h=nearest(q,g,tol);if(!h)continue;const k=Math.min(g.P.length-1,Math.round(h.u));if(Math.abs(g.d[k][0]*l.d[i][0]+g.d[k][1]*l.d[i][1])<C)continue;if(!b||h.d<b.d)b={j:g.j,u:h.u,d:h.d,k};}return b;}));
 const f=go(F,G,1),r=go(G,F,-1),at=new Map(G.L.map((g,i)=>[g.j,i]));
 return F.L.map((l,a)=>l.P.map((p,i)=>{const m=f[a][i];if(!m)return null;const g=at.get(m.j),B=G.L[g],back=[-2,-1,0,1,2].some(z=>{const q=r[g][m.k+z];return q&&q.j===l.j&&Math.abs(q.u-i)<=4;});if(!back)return null;const t=m.u-Math.floor(m.u),A=B.P[Math.floor(m.u)],E=B.P[Math.min(B.P.length-1,Math.floor(m.u)+1)],to=[A[0]+t*(E[0]-A[0]),A[1]+t*(E[1]-A[1])],x=km(p,to);return{j:m.j,u:m.u,d:m.d,s:x[0]*l.w[i][0]+x[1]*l.w[i][1],k:m.k};}));}
/* shared length per pair of lines, in km and as part of both */
function links(F,G,M){const n=new Map(),tot=new Map(G.L.map(g=>[g.j,g.tot]));F.L.forEach((l,a)=>l.P.forEach((p,i)=>{const m=M[a][i];if(m){const k=l.j+'|'+m.j,c=n.get(k)||{i:l.j,j:m.j,km:0};c.km+=l.len[i];n.set(k,c);}}));const ti=new Map(F.L.map(l=>[l.j,l.tot]));return[...n.values()].map(c=>Object.assign(c,{fi:c.km/(ti.get(c.i)||1),fj:Math.min(1,c.km/(tot.get(c.j)||1))})).filter(c=>c.km>=75);}
/* fronts that touch in one step form one system */
function groups(F,o){const p=F.L.map((_,i)=>i),root=i=>p[i]===i?i:(p[i]=root(p[i]));F.L.forEach((l,i)=>{for(const e of[l.P[0],l.P[l.P.length-1]])F.L.forEach((g,k)=>{if(k!==i&&nearest(e,g,o.sys))p[root(i)]=root(k);});});return F.L.map((_,i)=>root(i));}
/* frames in time order (holes of one step are allowed) -> per frame a Map line j -> {tid,since,ev,an,move,sid} and what ended.
   edge(p): true near the border of the area, so that a front walking in or out is not called formed or dissolved */
function track(S,opt,edge){const o=Object.assign({},O,opt),st={tid:1,sid:1},out=[];let prev=null,miss=[];
 const cum=l=>{const c=[0];for(let i=1;i<l.P.length;i++)c.push(c[i-1]+hyp(...km(l.P[i-1],l.P[i])));return c;},at=(c,u)=>{const i=Math.min(c.length-2,Math.floor(u));return c[i]+(u-i)*(c[i+1]-c[i]);},isE=l=>edge&&(edge(l.P[0])||edge(l.P[l.P.length-1]));
 const med=a=>{a=a.filter(x=>x!=null).sort((x,y)=>x-y);return a.length?a[a.length>>1]:null;};
 /* place markers (km): every point of a front inherits the marker of the point it came from, so symbols drawn at fixed markers ride along. A front that
    stretches gets them pulled back towards even spacing (relax: weight of evenness against inheritance) */
 const even=l=>{const c=cum(l),m=c[c.length-1]/2;return c.map(x=>x-m);};
 const marks=(pl,pm,cl,M)=>{const c=cum(cl),n=c.length,t=new Array(n).fill(null);let d=0;M.forEach((m,i)=>{if(!m||m.j!==cl.j)return;const k=m.k;/* marker at the nearest point of the new line: shift by the rest along the line */
   const dir=(pl.d[i][0]*cl.d[k][0]+pl.d[i][1]*cl.d[k][1]<0?-1:1)*(pm[pm.length-1]>=pm[0]?1:-1),v=pm[i]+dir*(c[k]-at(c,m.u));d+=dir;const q=t[k];if(!q)t[k]=[v,1];else{q[0]+=v;q[1]++;}});if(!t.some(Boolean))return even(cl);d=d<0?-1:1;
  /* tridiagonal: sum (m-t)^2 + relax * sum (dm - d ds)^2 */const A=new Array(n).fill(0),B=new Array(n).fill(0),Y=new Array(n).fill(0),w=o.relax;for(let i=0;i<n;i++){if(t[i]){A[i]+=1;Y[i]+=t[i][0]/t[i][1];}if(i){const g=d*(c[i]-c[i-1]);A[i]+=w;A[i-1]+=w;B[i]=-w;Y[i]+=w*g;Y[i-1]-=w*g;}}
  for(let i=1;i<n;i++){const f=B[i]/A[i-1];A[i]-=f*B[i];Y[i]-=f*Y[i-1];}const m=new Array(n);m[n-1]=Y[n-1]/A[n-1];for(let i=n-2;i>=0;i--)m[i]=(Y[i]-B[i+1]*m[i+1])/A[i];
  /* never run backwards or bunch up: between 2/3 and 3/2 of the real length */const mid=n>>1,r=m.slice();for(let i=mid+1;i<n;i++){const g=c[i]-c[i-1];r[i]=r[i-1]+d*Math.min(1.5*g,Math.max(g/1.5,d*(m[i]-r[i-1])));}for(let i=mid-1;i>=0;i--){const g=c[i+1]-c[i];r[i]=r[i+1]-d*Math.min(1.5*g,Math.max(g/1.5,d*(r[i+1]-m[i])));}return r;};
 for(const F of S){if(prev&&F.h-prev.F.h>6)prev=null;if(!prev)miss=[];const res=new Map(),used=new Set(),M=prev?match(prev.F,F,o):null,L=prev?links(prev.F,F,M).sort((a,b)=>b.km-a.km):[],pi=prev?new Map(prev.F.L.map((l,i)=>[l.j,i])):null,ci=new Map(F.L.map((l,i)=>[l.j,i]));
  const give=(c,pl,t,m,extra)=>res.set(c.j,{tid:t.tid,since:t.since,ev:extra||[],mk:marks(pl,t.mk,c,m),move:med(m.map(x=>x&&x.j===c.j?x.s:null)),from:pl.j});
  for(const x of L){if(used.has(x.i)||res.has(x.j)||Math.max(x.fi,x.fj)<o.share)continue;used.add(x.i);const q=pi.get(x.i);give(F.L[ci.get(x.j)],prev.F.L[q],prev.r.get(x.i),M[q]);}
  /* absent for one step only: same test over 6 h; the front was not drawn in between and is not invented */
  const open=miss.filter(m=>F.h-m.h<=6);if(open.length){const A={h:open[0].h,L:open.map(m=>m.l)},B={h:F.h,L:F.L.filter(l=>!res.has(l.j))};if(B.L.length){const N=match(A,B,o);for(const x of links(A,B,N).sort((a,b)=>b.km-a.km)){const q=open.findIndex(m=>m.l.j===x.i&&!m.done);if(q<0||res.has(x.j)||Math.max(x.fi,x.fj)<o.share)continue;open[q].done=true;give(F.L[ci.get(x.j)],open[q].l,open[q].t,N[q],['back']);}}}
  for(const l of F.L)if(!res.has(l.j)){const p=L.filter(x=>x.j===l.j&&x.fj>=o.link&&prev.r.get(x.i))[0],c=even(l);res.set(l.j,{tid:st.tid++,since:F.h,ev:[!prev?'start':p?'split '+prev.r.get(p.i).tid:isE(l)?'entered':'formed'],mk:c,move:null,from:null});}
  /* ended: taken up by another front, left the area, or dissolved */const gone=[];if(prev){miss=[];for(const l of prev.F.L){if(used.has(l.j))continue;const t=prev.r.get(l.j),m=L.filter(x=>x.i===l.j&&x.fi>=o.link)[0];if(m){const q=res.get(m.j);q.ev.push('merged '+t.tid);gone.push([t.tid,'merged']);}else{gone.push([t.tid,isE(l)?'left':'dissolved']);miss.push({h:prev.F.h,l,t});}}}
  /* systems keep the number of the predecessor they share most length with */const g=groups(F,o),G=new Map();F.L.forEach((l,i)=>{(G.get(g[i])||G.set(g[i],[]).get(g[i])).push(l);});const V=[];for(const[k,A]of G){const n=new Map();for(const l of A){const t=res.get(l.j),q=prev&&t.from!=null&&prev.r.get(t.from);if(q&&q.tid===t.tid)n.set(q.sid,(n.get(q.sid)||0)+l.tot);}for(const[sid,w]of n)V.push([w,k,sid]);}
  const sg=new Map(),us=new Set();for(const[w,k,sid]of V.sort((a,b)=>b[0]-a[0])){if(sg.has(k)||us.has(sid))continue;sg.set(k,sid);us.add(sid);}for(const k of G.keys())if(!sg.has(k))sg.set(k,st.sid++);F.L.forEach((l,i)=>{res.get(l.j).sid=sg.get(g[i]);});
  out.push({h:F.h,r:res,gone,M});prev={F,r:res};}
 return out;}
/* all steps of one region: adds tid, sid, since, ev, mk (place markers, km), move (km in the last 3 h) to v.fus.lines */
function run(dir,r){const A=[],st={r,steps:0,tracks:0};for(const f of fs.readdirSync(dir).filter(f=>new RegExp('^'+r+'_f\\d{3}\\.vert$').test(f)).sort()){const v=JSON.parse(fs.readFileSync(path.join(dir,f),'utf8'));if(v.fus)A.push({f,v,F:frame(v.step_h,v.fus.lines.map((l,i)=>Object.assign({},l,{n:i})).filter(l=>l.pts.length>1))});}
 if(!A.length)return st;const g=A[0].v.grid,la0=g.lat0-(g.nR-1)*g.d,lo1=g.lon0+(g.nC-1)*g.d,E=2,edge=p=>p[0]<g.lon0+E||p[0]>lo1-E||p[1]>g.lat0-E||p[1]<la0+E,T=track(A.map(a=>a.F),null,edge),ids=new Set();
 /* per: share of the front (%) that is there 3 h before and after; null where there is no such step. Of fronts present both times 67-72 % lie near an
    analysed front, of the others 43-54 % (development and test charts alike), so this is a measured sign of certainty */
 const near=(F,G,M)=>F.L.map((l,j)=>G&&Math.abs(G.h-F.h)<=3?Math.round(100*l.len.reduce((s,w,i)=>s+(M[j][i]?w:0),0)/(l.tot||1)):null),per=A.map((a,i)=>{const p=A[i-1]&&A[i-1].F,n=A[i+1]&&A[i+1].F,x=near(a.F,p,p?match(a.F,p):null),y=near(a.F,n,n?match(a.F,n):null);return x.map((q,j)=>[q,y[j]]);});
 A.forEach(({f,v,F},i)=>{const K=v.fus.lines.filter(l=>l.pts.length>1);K.forEach((l,j)=>{const t=T[i].r.get(j);ids.add(t.tid);Object.assign(l,{tid:t.tid,sid:t.sid,since:t.since,ev:t.ev,per:per[i][j],mk:t.mk.map(x=>Math.round(x)),move:t.move==null?null:Math.round(t.move)});});v.fus.track={version:O.version,gone:T[i].gone,opt:{steer:O.steer,tol:O.tol,share:O.share}};const b=check(v.fus);if(b.length)throw new Error(f+': '+b[0]);});
 for(const{f,v}of A)fs.writeFileSync(path.join(dir,f),JSON.stringify(v));st.steps=A.length;st.tracks=ids.size;return st;}
function check(f){if(!f.track)return[];const b=[],s=new Set();for(const l of f.lines){if(l.pts.length<2)continue;if(!l.tid||!l.sid||l.since==null||!Array.isArray(l.ev)||!l.mk||l.mk.length!==l.pts.length||l.mk.some(x=>!isFinite(x)))b.push('fusion line '+l.id+' has no identity');if(s.has(l.tid))b.push('identity '+l.tid+' used twice');s.add(l.tid);}return b;}
module.exports={O,frame,nearest,match,links,groups,track,run,check,km,ddeg};
if(require.main===module){const[dir,r]=process.argv.slice(2);for(const R of r?[r]:[...new Set(fs.readdirSync(dir).filter(f=>f.endsWith('.vert')).map(f=>f.split('_')[0]))])console.log(JSON.stringify(run(dir,R)));}

