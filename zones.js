/* Sierra Hotel - frontal zone intelligence, experimental (ZONE-0.1).
   Reads the finished fronts and the smoothed fields of the validated detector (theta_w, |grad theta_w| = G, TFP, ABZ) plus
   MSLP Laplacian and vorticity. It never moves, joins, creates or re-types a front: it groups fronts into baroclinic zones,
   compares neighbours and states, with numbers, which candidate adds nothing to a stronger one.

   Zones    watershed of G: cells above zoneMinG grouped around gradient maxima. Two maxima belong to one zone when G between
            them stays above `relaxSame` of the weaker one. The axis of a warm or cold tongue has G near 0, so it always separates.
   Pairs    at every point (~35 km) of a front, a section to its neighbour: does G relax in between, does the warm side point the same
            way, what theta_w step does each front own, do TFP/ABZ hold, does each have its own pressure trough or shear line.
   Rank     seven physical criteria, each a win when better by 10 %; more wins = primary; equal = the warm edge (where fronts are drawn).
            With evidence this close (one win) a front that continues beyond the other stays, the piece beside it is the candidate.
   Duplicate only when ALL tests hold (see `dup` below). Distance and parallelism alone never decide.
   Unsupported: a thermal boundary with neither pressure trough nor cyclonic shear along it. It is real air-mass structure at 850 hPa,
            but not a surface front; the experimental product leaves it out, Front Lab still shows it. */
const ZONE_DEFAULTS={
  zoneMinG:0.5e-5,        // K/m: a zone cell has at least 0.5 K / 100 km
  relaxSame:0.75,         // G between two maxima >= 75 % of the weaker: one zone
  relaxSplit:0.5,         // G falls below half of the weaker maximum: two zones
  ridgeKm:350,            // the gradient maximum of a front is searched this far on its cold side
  sectKm:500,             // neighbours up to this distance are examined (not a duplicate criterion)
  crossDeg:50,            // the section must cross the front, not run along it
  ownStepK:2.0,           // theta_w step that makes a candidate a boundary of its own
  dupSame:0.75,           // share of compared points that must be "same zone"
  dupOverlap:0.6,         // share of the candidate that runs beside the primary
  dupFreeKm:250,          // the part without a partner must be shorter than the detector's minimum front length
  winTol:0.1,
  dynMin:0.3,             // trough share AND cyclonic-shear share both below this (the value SYN-0.1 already used) ...
  dynRunKm:500};          // ... and no stretch this long with trough or shear: a thermal boundary without surface-front evidence
function zoneAnalyse(fronts,A,X,K,opt){
  const o=Object.assign({},ZONE_DEFAULTS,opt||{}),D2R=Math.PI/180,{nR,nC}=A,N=nR*nC,la0=A.la(0),dla=A.la(1)-A.la(0),lo0=A.lo(0),dlo=A.lo(1)-A.lo(0);X=X||{};
  const bil=(F,p)=>{if(!F)return NaN;const r=(p[1]-la0)/dla,c=(p[0]-lo0)/dlo;if(!(r>=0&&c>=0&&r<=nR-1&&c<=nC-1))return NaN;const r0=Math.min(nR-2,Math.floor(r)),c0=Math.min(nC-2,Math.floor(c)),ty=r-r0,tx=c-c0;
    return(F[r0*nC+c0]*(1-tx)+F[r0*nC+c0+1]*tx)*(1-ty)+(F[(r0+1)*nC+c0]*(1-tx)+F[(r0+1)*nC+c0+1]*tx)*ty;};
  const km=(a,b)=>{const x=(b[0]-a[0])*111.2*Math.cos((a[1]+b[1])/2*D2R),y=(b[1]-a[1])*111.2;return[x,y];},mv=(p,ux,uy,s)=>[p[0]+ux*s/(111.2*Math.cos(p[1]*D2R)),p[1]+uy*s/111.2];
  const med=a=>{const v=a.filter(x=>x===x&&x!=null).sort((x,y)=>x-y);return v.length?v[v.length>>1]:NaN;},rd=(x,n)=>x===x&&x!=null?+x.toFixed(n):null;
  /* ---- 1 zones: flood from the strongest gradient down */
  const lab=new Int32Array(N).fill(-1),par=[],peak=[],find=i=>{while(par[i]!==i){par[i]=par[par[i]];i=par[i];}return i;},ord=[];for(let k=0;k<N;k++)if(A.G[k]>=o.zoneMinG)ord.push(k);ord.sort((a,b)=>A.G[b]-A.G[a]);
  for(const k of ord){const i=(k/nC)|0,j=k%nC,nb=new Set();for(let a=-1;a<=1;a++)for(let b=-1;b<=1;b++){const r=i+a,c=j+b;if((a||b)&&r>=0&&c>=0&&r<nR&&c<nC&&lab[r*nC+c]>=0)nb.add(find(lab[r*nC+c]));}
    if(!nb.size){lab[k]=par.length;par.push(par.length);peak.push(A.G[k]);continue;}
    const L=[...nb].sort((a,b)=>peak[b]-peak[a]);lab[k]=L[0];for(let q=1;q<L.length;q++)if(A.G[k]>=o.relaxSame*peak[L[q]])par[L[q]]=find(L[0]);}
  const Z=new Map();for(const k of ord){const z=lab[k]=find(lab[k]),i=(k/nC)|0,area=111.2*111.2*Math.abs(dla*dlo)*Math.cos(A.la(i)*D2R);let q=Z.get(z);if(!q)Z.set(z,q={area:0,pk:0,s:0,n:0,x:0,y:0,la:0,lo:0,fr:[]});q.area+=area;q.pk=Math.max(q.pk,A.G[k]);q.s+=A.G[k];q.n++;q.x+=A.tx[k];q.y+=A.ty[k];q.la+=A.la(i);q.lo+=A.lo(k%nC);}
  const labAt=p=>{const r=Math.round((p[1]-la0)/dla),c=Math.round((p[0]-lo0)/dlo);return r>=0&&c>=0&&r<nR&&c<nC?lab[r*nC+c]:-1;};
  /* own gradient maximum of a front point: first maximum of G on the cold side */
  const ridge=(p,nx,ny)=>{let b=bil(A.G,p),bp=p,bs=0;for(let s=25;s<=o.ridgeKm;s+=25){const q=mv(p,-nx,-ny,s),g=bil(A.G,q);if(g!==g)break;if(g>b){b=g;bp=q;bs=s;}else if(g<0.93*b)break;}return{g:b,p:bp,s:bs};};
  const F=fronts.map((f,i)=>{const P=f.pts,c=new Map(),R=P.map(q=>ridge(q.p,q.nx,q.ny));R.forEach(r=>{const z=labAt(r.p);if(z>=0)c.set(z,(c.get(z)||0)+1);});const s=[...c].sort((a,b)=>b[1]-a[1]);
    const cs=P.map(q=>bil(A.tw,mv(q.p,q.nx,q.ny,100))-bil(A.tw,mv(q.p,q.nx,q.ny,-300)));
    const F0={i,id:f.id!=null?f.id:"f"+i,P,len:f.len,zone:s.length?s[0][0]:-1,zf:s.length?s[0][1]/P.length:0,also:s.slice(1).filter(x=>x[1]/P.length>=.2).map(x=>x[0]),R,
      peakG:med(R.map(r=>r.g)),contrast:med(cs),abz:med(P.map(q=>bil(A.ABZ,q.p))),tfp:-med(P.map(q=>bil(A.TFP,q.p))),
      trough:X.LAPP?P.filter(q=>bil(X.LAPP,q.p)>0).length/P.length:null,shear:X.ZETA?P.filter(q=>bil(X.ZETA,q.p)*Math.sign(q.p[1])>0).length/P.length:null};if(F0.zone>=0)Z.get(F0.zone).fr.push(i);return F0;});
  /* dynamic support: a surface front lies in a pressure trough and in cyclonic shear */
  for(const f of F){const ds=f.len/Math.max(1,f.P.length-1);let run=0,best=0;for(const q of f.P){const y=bil(X.LAPP,q.p)>0||bil(X.ZETA,q.p)*Math.sign(q.p[1])>0;run=y?run+ds:0;best=Math.max(best,run);}f.run=best;f.unsup=f.trough!=null&&f.shear!=null&&f.trough<o.dynMin&&f.shear<o.dynMin&&best<o.dynRunKm;}
  /* ---- 2 neighbours */
  const segNear=(p,Q)=>{let b=null;for(let k=1;k<Q.length;k++){const a=km(p,Q[k-1].p),e=km(p,Q[k].p),dx=e[0]-a[0],dy=e[1]-a[1],t=Math.max(0,Math.min(1,-(a[0]*dx+a[1]*dy)/((dx*dx+dy*dy)||1))),x=a[0]+dx*t,y=a[1]+dy*t,d=Math.hypot(x,y);if(!b||d<b.d)b={d,x,y,k:t<.5?k-1:k,end:(k===1&&t<=0)||(k===Q.length-1&&t>=1)};}return b;};
  const station=(q,S,T)=>{const n=segNear(q.p,T.P);if(!n||n.d>o.sectKm||n.d<8)return null;const m=T.P[n.k],ux=n.x/n.d,uy=n.y/n.d,al=ux*q.nx+uy*q.ny;if(Math.abs(al)<Math.cos(o.crossDeg*D2R)||n.end&&Math.abs(al)<Math.cos(25*D2R))return null;
    const same=q.nx*m.nx+q.ny*m.ny,D=n.d,sgn=Math.sign(al);/* x: from the colder to the warmer of the two (same orientation), else from S to T */
    const base=same>0&&sgn<0?mv(q.p,ux,uy,D):q.p,vx=same>0&&sgn<0?-ux:ux,vy=same>0&&sgn<0?-uy:uy,at=(V,s)=>bil(V,mv(base,vx,vy,s)),cold=same>0?(sgn<0?"T":"S"):null;
    let gm=Infinity,sm=0,am=Infinity;for(let s=0;s<=D+1e-6;s+=Math.max(5,D/20)){const g=at(A.G,s),a=at(A.ABZ,s);if(g<gm){gm=g;sm=s;}if(a<am)am=a;}
    let pc=-1,pw=-1;for(let s=-o.ridgeKm;s<=sm;s+=20){const g=at(A.G,s);if(g>pc&&s>-o.ridgeKm)pc=g;}for(let s=sm;s<=D+(same>0?0:o.ridgeKm);s+=10){const g=at(A.G,s);if(g>pw)pw=g;}
    if(same>0){/* cold front of the pair: its maximum is the first one on its own cold side */const C=sgn<0?m:q,r=ridge(C.p,C.nx,C.ny);pc=Math.max(r.g,at(A.G,0));}
    const relax=pc>0&&pw>0&&gm<Infinity?gm/Math.min(pc,pw):NaN,tM=at(A.tw,sm),tW=at(A.tw,D+60),tC=at(A.tw,-300),stepW=same>0?tW-tM:null,stepC=same>0?tM-tC:null;
    const two=V=>{if(!V)return null;const a=at(V,0),b=at(V,D);let mn=Infinity;for(let s=0;s<=D;s+=Math.max(5,D/20))mn=Math.min(mn,at(V,s)*(1));if(!(a>0)||!(b>0))return false;return mn<.5*Math.min(a,b);};
    const sg=Math.sign(q.p[1])||1,tr2=two(X.LAPP),sh2=X.ZETA?(()=>{const a=at(X.ZETA,0)*sg,b=at(X.ZETA,D)*sg;let mn=Infinity;for(let s=0;s<=D;s+=Math.max(5,D/20))mn=Math.min(mn,at(X.ZETA,s)*sg);return a>0&&b>0&&mn<.5*Math.min(a,b);})():null;
    /* ABZ below the detector's own threshold splits only together with a relaxing gradient: at a weak front ABZ dips there anyway */
    const v=!(relax===relax)?"amb":same<=0?"opp":relax>=o.relaxSame?(am>.85*K.K2?"same":"amb"):relax<o.relaxSplit||am<K.K2?"split":"amb";
    return{v,D,relax,am,same,cold,stepS:cold==="S"?stepC:stepW,stepT:cold==="S"?stepW:stepC,tr2,sh2,a:q.p,b:mv(q.p,ux,uy,D)};};
  const rel=(S,T)=>{const st=S.P.map(q=>station(q,S,T)),ok=st.filter(Boolean);if(ok.length<3)return null;const n=ok.length,fr=f=>ok.filter(f).length/n,ds=S.len/Math.max(1,S.P.length-1);
    return{n,overlap:n/S.P.length,freeKm:(S.P.length-n)*ds,same:fr(s=>s.v==="same"),split:fr(s=>s.v==="split"),opp:fr(s=>s.v==="opp"),amb:fr(s=>s.v==="amb"),D:med(ok.map(s=>s.D)),relax:med(ok.map(s=>s.relax)),abzMin:med(ok.map(s=>s.am)),stepS:med(ok.map(s=>s.stepS)),stepT:med(ok.map(s=>s.stepT)),
      angle:med(ok.map(s=>Math.acos(Math.max(-1,Math.min(1,s.same)))/D2R)),warmer:fr(s=>s.cold==="T")>=.5,tr2:X.LAPP?fr(s=>s.tr2):null,sh2:X.ZETA?fr(s=>s.sh2):null,links:ok.filter((s,k)=>k%3===1).map(s=>[s.a,s.b,s.v])};};
  const rank=(S,T,r)=>{const w=[],cmp=(name,a,b)=>{if(!(a===a&&b===b)||a==null||b==null)return;const t=o.winTol*Math.max(Math.abs(a),Math.abs(b));w.push([name,a>b+t?1:b>a+t?-1:0,a,b]);};
    cmp("gradient",S.peakG*1e5,T.peakG*1e5);cmp("own step",r.stepS,r.stepT);cmp("ABZ",S.abz*1e5,T.abz*1e5);cmp("TFP",S.tfp*1e10,T.tfp*1e10);cmp("trough",S.trough,T.trough);cmp("shear",S.shear,T.shear);cmp("length",S.len,T.len);
    const s=w.reduce((q,x)=>q+x[1],0);return{w,score:s,first:s>0||(s===0&&r.warmer)};};
  const pairs=[];for(let i=0;i<F.length;i++)for(let j=i+1;j<F.length;j++){const a=rel(F[i],F[j]),b=rel(F[j],F[i]);if(!a&&!b)continue;
    /* S = the candidate that would have to go: the lower ranked one */
    const ra=a&&rank(F[i],F[j],a),rb=b&&rank(F[j],F[i],b);let iFirst=ra?ra.first:!rb.first;
    /* evidence nearly equal (one win at most) and only the lower ranked one continues beyond the other: the continuous front stays */
    {const lo=iFirst?b:a,hi=iFirst?a:b,sc=Math.abs((ra||rb).score);if(sc<=1&&lo&&hi&&lo.freeKm>=o.dupFreeKm&&hi.freeKm<o.dupFreeKm&&hi.overlap>=o.dupOverlap)iFirst=!iFirst;}
    const P=iFirst?F[i]:F[j],S=iFirst?F[j]:F[i],r=iFirst?(b||a):(a||b),rk=iFirst?rb||ra:ra||rb,own=iFirst?!!b:!!a;
    const p={prim:P.i,sec:S.i,r,wins:rk.w,winSec:own?rk.score:-rk.score,why:[]},pc=x=>Math.round(100*x)+" %",f1=x=>x===x&&x!=null?x.toFixed(1):"?";
    const f=[];/* tests against "duplicate" */
    if(!own)f.push("candidate has no section of its own to the primary");
    if(r.opp>.1)f.push("warm sides oppose at "+pc(r.opp)+" of points");
    if(r.same<o.dupSame)f.push("gradient stays continuous at only "+pc(r.same)+" of points (median "+f1(r.relax*100)+" % of the weaker maximum)");
    if(r.overlap<o.dupOverlap)f.push("runs beside the primary for only "+pc(r.overlap)+" of its length");
    if(r.freeKm>=o.dupFreeKm)f.push(Math.round(r.freeKm)+" km of it has no partner");
    if(own&&r.stepS>=o.ownStepK&&r.relax<.9)f.push("owns a "+f1(r.stepS)+" K step");
    if(r.tr2>=.5||r.sh2>=.5)f.push("separate "+(r.tr2>=.5?"pressure trough":"shear line")+" at "+pc(Math.max(r.tr2||0,r.sh2||0))+" of points");
    p.verdict=!f.length?"duplicate":r.opp>=.5?"tongue":r.split>=.5?"distinct":r.same>=.5?"same-zone":"ambiguous";
    p.why=!f.length?["same gradient zone at "+pc(r.same)+" of points (minimum between "+f1(r.relax*100)+" % of the weaker maximum)","adds "+f1(r.stepS)+" K of its own","runs beside the primary for "+pc(r.overlap)+", "+Math.round(r.freeKm)+" km free"]:f;
    p.bestD=r.D;pairs.push(p);}
  /* ---- 3 roles: a duplicate needs a primary that itself stays */
  const role=F.map(f=>({role:f.zone<0?"no zone":"primary",of:null}));const dups=pairs.filter(p=>p.verdict==="duplicate").sort((a,b)=>a.winSec-b.winSec||a.bestD-b.bestD);
  const gone=new Set(),holds=new Set();for(const p of dups){if(F[p.prim].unsup&&!F[p.sec].unsup){p.verdict="same-zone";p.why.unshift("kept: the primary has no trough or shear, the candidate has");continue;}if(gone.has(p.prim)||gone.has(p.sec)||holds.has(p.sec)){if(!gone.has(p.sec)){p.verdict="same-zone";p.why.unshift(holds.has(p.sec)?"kept: it is the primary of another candidate":"kept: its primary was itself removed");}continue;}gone.add(p.sec);holds.add(p.prim);role[p.sec]={role:"duplicate",of:p.prim};}
  for(const f of F)if(f.unsup&&role[f.i].role!=="duplicate")role[f.i]={role:"unsupported",of:null};
  for(const p of pairs)if(p.verdict==="same-zone"&&role[p.sec].role==="primary")role[p.sec]={role:"secondary",of:p.prim};
  for(const p of pairs)if(p.verdict==="ambiguous"&&role[p.sec].role==="primary")role[p.sec]={role:"ambiguous",of:p.prim};
  /* ---- output */
  const keep=[...Z].filter(([,q])=>q.fr.length||q.area>=3e5).sort((a,b)=>b[1].pk*b[1].area-a[1].pk*a[1].area),num=new Map(keep.map(([k],i)=>[k,i+1]));
  const zones=keep.map(([k,q])=>({id:num.get(k),area:Math.round(q.area/1e3),peakG:rd(q.pk*1e5,2),meanG:rd(q.s/q.n*1e5,2),warm:Math.round((Math.atan2(q.x,q.y)/D2R+360)%360),c:[rd(q.lo/q.n,1),rd(q.la/q.n,1)],fronts:q.fr.map(i=>F[i].id)}));
  const out=F.map(f=>({id:f.id,zone:num.get(f.zone)||null,share:rd(f.zf,2),also:f.also.map(z=>num.get(z)).filter(Boolean),role:role[f.i].role,of:role[f.i].of==null?null:F[role[f.i].of].id,len:Math.round(f.len),peakG:rd(f.peakG*1e5,2),contrast:rd(f.contrast,1),abz:rd(f.abz*1e5,2),tfp:rd(f.tfp*1e10,2),trough:rd(f.trough,2),shear:rd(f.shear,2),run:Math.round(f.run)}));
  const lb=new Uint8Array(N);for(let k=0;k<N;k++)lb[k]=lab[k]>=0?Math.min(255,num.get(lab[k])||0):0;
  return{version:"ZONE-0.1",opt:o,zones,fronts:out,label:lb,nR,nC,pairs:pairs.map(p=>({prim:F[p.prim].id,sec:F[p.sec].id,verdict:p.verdict,why:p.why,D:Math.round(p.r.D),relax:rd(p.r.relax,2),abzMin:rd(p.r.abzMin*1e5,2),same:rd(p.r.same,2),split:rd(p.r.split,2),opp:rd(p.r.opp,2),overlap:rd(p.r.overlap,2),freeKm:Math.round(p.r.freeKm),angle:Math.round(p.r.angle),stepSec:rd(p.r.stepS,1),stepPrim:rd(p.r.stepT,1),tr2:rd(p.r.tr2,2),sh2:rd(p.r.sh2,2),wins:p.wins.map(w=>[w[0],w[1],rd(w[2],2),rd(w[3],2)]),links:p.r.links.map(l=>[[rd(l[0][0],2),rd(l[0][1],2)],[rd(l[1][0],2),rd(l[1][1],2)],l[2]])})),
    suppressed:F.filter(f=>gone.has(f.i)||f.unsup).map(f=>f.id)};}
if(typeof module!=="undefined")module.exports={zoneAnalyse,ZONE_DEFAULTS};
