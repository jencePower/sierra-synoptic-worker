/* Sierra Hotel - multi-level frontal objects, experimental (MLF-0.1). Reads the finished analysis of vertical.js; every detected front stays as it is.
   Weak sections   The detector is run once more at 925 hPa with both thresholds times `weak`. Its line is the same zero contour of the front locator. A section
                   that only appears there is accepted as a continuation when an 850 hPa front is linked to it (vertical.js rules) and pressure trough or
                   cyclonic shear is present. The position is always the 925 hPa contour, never the 850 hPa front. Accepted sections are marked:
                   j = joins two detected fronts, e = extends one, w = stands alone.
   High ground     fronts 1 km above the terrain; a stretch that runs beside a 925 hPa line with the same warm side is the same boundary seen at another
                   level and is not drawn twice. */
const V=require('./vertical.js'),{zoneAnalyse}=require('./zones.js'),{gcd}=require('./geometry.js'),D2=Math.PI/180;
const MDEF={weak:.65,core:45,kinds:'jew',lk:.5,dyn:.7,deepNew:.7,deepAll:0,maxJoin:600,zeta:1,lapp:.1,geomGap:true,aglDup:150,seam:150,minRun:4};
const kmv=(a,b)=>[(b[0]-a[0])*111.2*Math.cos((a[1]+b[1])/2*D2),(b[1]-a[1])*111.2],med=v=>{v=v.filter(x=>x===x).sort((a,b)=>a-b);return v.length?v[v.length>>1]:NaN;};
const near=(p,A)=>{let d=1e9,k=-1;for(let i=0;i<A.length;i++){const q=A[i].p;if(Math.abs(q[1]-p[1])>4)continue;const v=kmv(p,q),h=Math.hypot(v[0],v[1]);if(h<d){d=h;k=i;}}return{d,k};};
/* is q beside one of the lines, on its own thermal normal, with the same warm side? lo..hi: distance toward the warm air */
function beside(q,lines,lo,hi){let b=null;lines.forEach((l,i)=>{const P=l.pts;for(let k=1;k<P.length;k++){if(Math.abs(P[k].p[1]-q.p[1])>8)continue;const a=kmv(q.p,P[k-1].p),c=kmv(q.p,P[k].p),fa=-a[0]*q.ny+a[1]*q.nx,fc=-c[0]*q.ny+c[1]*q.nx;if((fa>0)===(fc>0))continue;const t=fa/(fa-fc),s=(a[0]+(c[0]-a[0])*t)*q.nx+(a[1]+(c[1]-a[1])*t)*q.ny;if(s<lo||s>hi)continue;if(P[k].nx*q.nx+P[k].ny*q.ny<.7)continue;if(!b||Math.abs(s)<Math.abs(b.s))b={i,k,s};}});return b;}
function weakSections(M,ana,PRM,o,kept){const LK=V.LEVEL_K[925],A=V.detect(M.LV,'925',Object.assign({},PRM,{K1:PRM.K1*LK[0]*o.weak,K2:PRM.K2*LK[1]*o.weak})),K=V.link(M.LV,{k:'925',fronts:A.fronts,A:A.A,z:M.z[925]},M.D[850],M.X),strong=M.D[925].fronts.flatMap((f,i)=>f.pts.map((q,n)=>({p:q.p,i,n}))),at=M.at,out=[];
  A.fronts.forEach((f,i)=>{const N=f.pts.map(q=>near(q.p,strong)),core=N.map(x=>x.d<=o.core),ds=f.len/Math.max(1,f.pts.length-1);for(let a=0;a<f.pts.length;a++){if(core[a])continue;let b=a;while(b<f.pts.length-1&&!core[b+1])b++;const P=f.pts.slice(a,b+1),L=K.pts[i].slice(a,b+1),lk=L.filter(x=>x.j!=null),A0=a>0?strong[N[a-1].k]:null,B0=b<f.pts.length-1?strong[N[b+1].k]:null,ok=x=>x&&kept.has(x.i);
      const kind=ok(A0)&&ok(B0)&&A0.i!==B0.i?'j':ok(A0)||ok(B0)?'e':!A0&&!B0?'w':'x',dyn=P.filter(q=>at(M.X.LAPP,q.p)>0||at(M.X.ZETA[925],q.p)>0).length/P.length,abz=Math.min(...P.map(q=>at(A.A.ABZ,q.p)/(PRM.K2*LK[1])));
      const r={kind,pts:P,cls:f.cls.slice(a,b+1),km:Math.round(P.length*ds),lk:+(lk.length/P.length).toFixed(2),deep:+(lk.filter(x=>M.high.pts[x.j][x.k].j!=null).length/P.length).toFixed(2),dyn:+dyn.toFixed(2),abz:+abz.toFixed(2),zeta:med(P.map(q=>at(M.X.ZETA[925],q.p)))*1e5,lapp:med(P.map(q=>at(M.X.LAPP,q.p)))*1e10,a:ok(A0)?A0:null,b:ok(B0)?B0:null,over:lk.length?med(lk.map(x=>x.j)):null};
      const sup=r.lk>=o.lk&&r.dyn>=o.dyn&&r.zeta>=o.zeta&&r.lapp>=o.lapp&&r.deep>=o.deepAll&&(kind!=='j'||r.km<=o.maxJoin),geo=o.geomGap&&kind==='j'&&r.km<=600&&r.dyn>=.7&&r.abz>=.7;
      r.ok=kind!=='x'&&o.kinds.includes(kind)&&(kind==='j'?sup||geo:kind==='e'?sup:sup&&r.deep>=o.deepNew&&P.length>=o.minRun);r.why=geo&&!sup?'contour':sup?'vertical':'';out.push(r);a=b;}});
  return out;}
function consolidate(M,ana,PRM,opt){const o=Object.assign({},MDEF,opt||{}),SF=V.surface(M,ana,PRM),f9=M.D[925].fronts,off=new Set(SF.off925),kept=new Set(f9.map((f,i)=>i).filter(i=>!off.has('f'+i))),W=weakSections(M,ana,PRM,o,kept);
  /* chains of detected fronts and accepted sections; ends only */
  const nodes=new Map(),L=[];for(const i of kept)nodes.set(i,{pts:f9[i].pts.map((q,n)=>({p:q.p,nx:q.nx,ny:q.ny,o:'d',src:'925',f:i,n,c:f9[i].cls[n]})),ids:[i]});
  const endOf=(i,n)=>{const F=f9[i].pts.length;return n<=2?0:n>=F-3?1:-1;},piece=(r,rev)=>{const a=r.pts.map((q,k)=>({p:q.p,nx:q.nx,ny:q.ny,o:r.kind,src:'925',f:-1,n:-1,c:r.cls[k]}));return rev?a.reverse():a;},owner=new Map([...kept].map(i=>[i,i])),find=i=>{while(owner.get(i)!==i)i=owner.get(i);return i;},used=new Set();
  const isEnd=(N,x)=>{const h=N.pts[0],t=N.pts[N.pts.length-1];if(h.f===x.i&&Math.abs(h.n-x.n)<=2)return 0;if(t.f===x.i&&Math.abs(t.n-x.n)<=2)return 1;return-1;};
  const extra=[];for(const r of W.filter(r=>r.ok).sort((x,y)=>'jew'.indexOf(x.kind)-'jew'.indexOf(y.kind)||x.km-y.km)){if(r.kind==='j'){const ia=find(r.a.i),ib=find(r.b.i),A=nodes.get(ia),B=nodes.get(ib),ea=isEnd(A,r.a),eb=isEnd(B,r.b);if(ia!==ib&&ea>=0&&eb>=0){const pa=ea===1?A.pts:A.pts.slice().reverse(),pb=eb===0?B.pts:B.pts.slice().reverse();A.pts=[...pa,...piece(r),...pb];A.ids.push(...B.ids);nodes.delete(ib);owner.set(ib,ia);continue;}}
    if(r.kind==='e'||r.kind==='j'){const x=r.a||r.b,A=nodes.get(find(x.i)),e=isEnd(A,x);if(e>=0){const q=piece(r,(r.a!=null)===(e===0));A.pts=e===1?[...A.pts,...q]:[...q,...A.pts];continue;}if(r.pts.length>=o.minRun)extra.push({pts:piece(r),ids:[]});continue;}extra.push({pts:piece(r),ids:[]});}
  const lines=[...nodes.values(),...extra];
  /* high ground */
  const seen=SF.lines.filter(l=>l.src==='agl'),A9=lines.slice(),dup=[];for(const l of seen){const F=M.D.agl.fronts[+l.id.slice(1)],b=l.pts.map(q=>o.aglDup?!!beside(q,A9,-o.aglDup,o.aglDup):false);for(let a=0;a<l.pts.length;a++){if(b[a]){dup.push(l.pts[a]);continue;}let e=a;while(e<l.pts.length-1&&!b[e+1])e++;if(e-a+1>=o.minRun){const P=l.pts.slice(a,e+1).map((q,k)=>({p:q.p,nx:q.nx,ny:q.ny,o:'d',src:'agl',f:+l.id.slice(1),n:F.pts.indexOf(q),c:l.cls[a+k]}));
        /* follow the same detected front over low ground until it reaches a 925 hPa line */
        if(o.seam)for(const dir of[-1,1]){const add=[];let n=(dir<0?P[0]:P[P.length-1]).n+dir,s=0,hit=null;while(n>=0&&n<F.pts.length&&s<=o.seam){const q=F.pts[n],x=near(q.p,A9.flatMap(l=>l.pts));add.push({p:q.p,nx:q.nx,ny:q.ny,o:'s',src:'agl',f:+l.id.slice(1),n,c:F.cls[n]});s+=35;if(x.d<=60){hit=x;break;}n+=dir;}if(hit&&add.length)dir<0?P.unshift(...add.reverse()):P.push(...add);}
        lines.push({pts:P,ids:[]});}a=e;}}
  lines.forEach((l,i)=>{l.id='m'+i;l.len=0;for(let k=1;k<l.pts.length;k++)l.len+=gcd(l.pts[k-1].p,l.pts[k].p);});
  /* elevated: 850 hPa fronts (zone rules kept) without a line below them on the warm side, within a slope of 1:400 */
  const z8=new Set(zoneAnalyse(M.D[850].fronts,M.D[850].A,{OROG:ana.OROG,MASK:ana.MASK,LAPP:ana.LAPP,ZETA:M.X.ZETA[850]},{K1:PRM.K1,K2:PRM.K2}).suppressed),el=[];M.D[850].fronts.forEach((f,i)=>{if(z8.has('f'+i))return;const free=f.pts.map((q,n)=>M.down[i][n].j==null&&!beside(q,lines,-100,300));for(let a=0;a<f.pts.length;a++){if(!free[a])continue;let b=a;while(b<f.pts.length-1&&free[b+1])b++;if(b-a+1>=o.minRun){const P=f.pts.slice(a,b+1),hi=M.high.pts[i].slice(a,b+1);el.push({id:'e'+el.length,f:i,from:a,pts:P,cls:f.cls.slice(a,b+1),up:+(hi.filter(x=>x.j!=null).length/P.length).toFixed(2),ground:M.down[i].slice(a,b+1).filter(x=>x.r==='ground').length/P.length,weak:M.down[i].slice(a,b+1).filter(x=>x.r!=='nothing').length/P.length});}a=b;}});
  return{version:'MLF-0.1',opt:o,lines,sections:W,elevated:el,base:SF,dup:dup.length};}
/* ---- objects: one id for the same boundary seen at several levels. fr = {925:[{pts}],850:..,700:..}, links as in vertical.js.
   Links are taken strongest first. A link is refused when it would put two fronts of ONE level into one object although they run side by side
   (same warm side, 30 % of the shorter one, up to 500 km apart): those are two boundaries, whatever lies above or below them. */
const LV3=['925','850','700'];
function objects(fr,links,opt,was){const o=Object.assign({share:.5,shareKept:.1,keep:3,side:.3,sideKm:500},opt||{}),par=new Map(),mem=new Map(),find=x=>{while(par.get(x)!==x)x=par.get(x);return x;},refused=[];for(const k of LV3)fr[k].forEach((_,i)=>{par.set(k+':'+i,k+':'+i);mem.set(k+':'+i,[[k,i]]);});
  const memo=new Map(),side=(k,i,j)=>{const q=k+i+'|'+j;if(memo.has(q))return memo.get(q);const A=fr[k][i],B=fr[k][j],[s,l]=A.pts.length<=B.pts.length?[A,B]:[B,A],r=s.pts.filter(p=>beside(p,[l],-o.sideKm,o.sideKm)).length/s.pts.length>=o.side;memo.set(q,r);memo.set(k+j+'|'+i,r);return r;};
  const old=l=>!!(was&&was(l.lo,l.i,l.up,l.j)),w=l=>l.coh*l.n*(old(l)?o.keep||1:1);
  for(const l of links.filter(l=>l.share>=(old(l)?o.shareKept:o.share)).sort((a,b)=>w(b)-w(a))){const a=find(l.lo+':'+l.i),b=find(l.up+':'+l.j);if(a===b)continue;const A=mem.get(a),B=mem.get(b);if(A.some(x=>B.some(y=>x[0]===y[0]&&side(x[0],x[1],y[1])))){refused.push(l);continue;}par.set(b,a);mem.set(a,[...A,...B]);mem.delete(b);}
  return{of:(k,i)=>find(k+':'+i),list:[...mem].map(([id,m])=>({id,m})),refused};}
/* ---- persistence through time. frames: [{h,fr,obj}] in order. An object continues when any of its fronts has a counterpart (types.js, same level) in an object
   of the next time; one to one, largest shared length first */
function trackObjects(prev,cur,T,st){const n=new Map();if(prev)for(const k of LV3){const M=T.matchFrames(cur.fr[k],prev.fr[k],cur.h-prev.h,T.TYPE_DEFAULTS);for(const l of T.links(cur.fr[k],prev.fr[k],M)){const q=cur.obj.of(k,l.i)+'|'+prev.obj.of(k,l.j);n.set(q,(n.get(q)||0)+l.n);}}
  const size=(F,x)=>x.m.reduce((s,[k,i])=>s+F.fr[k][i].pts.length,0),S=new Map(cur.obj.list.map(x=>[x.id,size(cur,x)])),P=new Map(prev?prev.obj.list.map(x=>[x.id,size(prev,x)]):[]),out=new Map(),ub=new Set();
  for(const[q,v]of[...n].sort((a,b)=>b[1]-a[1])){const[a,b]=q.split('|');if(out.has(a)||ub.has(b)||Math.max(v/S.get(a),v/P.get(b))<.3)continue;ub.add(b);const t=st.last.get(b);out.set(a,{oid:t.oid,h0:t.h0});}
  for(const x of cur.obj.list)if(!out.has(x.id))out.set(x.id,{oid:st.next++,h0:cur.h});st.last=out;return out;}
/* memory for objects(): were the predecessors (3 h earlier) of these two fronts one object? */
function memory(prev,cur,T){if(!prev)return null;const m={};for(const k of LV3){m[k]=new Map();const L=T.links(cur.fr[k],prev.fr[k],T.matchFrames(cur.fr[k],prev.fr[k],cur.h-prev.h,T.TYPE_DEFAULTS));for(const l of L.sort((a,b)=>b.n-a.n))if(!m[k].has(l.i))m[k].set(l.i,prev.obj.of(k,l.j));}return(a,i,b,j)=>{const x=m[a].get(i),y=m[b].get(j);return x!=null&&x===y;};}
/* structure of an object. fr[850][i].st: D deep, L linked down, E nothing at 925 but linked up, S 850 only, T 925 below ground, A/B partner below unclear */
function structure(m,fr){const h=k=>m.some(x=>x[0]===k),st=m.filter(x=>x[0]==='850').map(x=>fr['850'][x[1]].st||'').join(''),n=c=>[...st].filter(x=>c.includes(x)).length/Math.max(1,st.length);
  return h('925')?(h('850')&&h('700')?'deep':h('700')?'ambiguous':'shallow'):!h('850')?'elevated':n('ES')>=.5?'elevated':'ambiguous';}
/* consistency of one published .vert file: list of problems. publish.js leaves a faulty file out instead of stopping the forecast.
   A detected point may be missing from the level lists only where the map edge cut its front down to a single point. */
function check(v){const bad=[],key=q=>q[0]+','+q[1],set=k=>new Set(v.lev[k].flatMap(l=>l.pts.map(key))),at={9:set('925'),h:set('agl')},f8=set('850');
  for(const l of v.mlf.lines){const miss=l.pts.filter((q,n)=>(l.o[n]==='d'||l.o[n]==='s')&&!at[l.src[n]].has(key(q)));if(miss.length>1||miss.length&&![l.pts[0],l.pts[l.pts.length-1]].includes(miss[0]))bad.push('surface line '+l.id+' has unmarked points that were not detected');}
  for(const l of v.mlf.elevated)if(l.pts.some(q=>!f8.has(key(q))))bad.push('elevated front '+l.id+' is not an 850 hPa detection');
  if(!v.objects)bad.push('no object ids');else{const o=new Set(v.objects.map(x=>x.oid));if(o.size!==v.objects.length||LV3.some(k=>v.lev[k].some(l=>!o.has(l.oid))))bad.push('object ids');}return bad;}
module.exports={check,structure,memory,consolidate,weakSections,objects,trackObjects,beside,near,MDEF,LV3};
