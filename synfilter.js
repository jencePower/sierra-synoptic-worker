/* Sierra Hotel — SYNOPTIC display filter, experimental (SYN-0.1).
   Operates on the finished raw objective fronts of the validated OFD engine. It never moves, joins, extends or creates a
   front: it only accepts, rejects or trims terminal hooks, and records every decision with the measured values.
   All thresholds are explicit and configurable; they are NOT validated yet (needs the 10-20 case study). */
const SYNF_DEFAULTS={
  minLenKm:400,            // insignificant short features
  loopEndKm:150,           // closed loop: ends closer than this ...
  loopMaxLenKm:2500,       // ... for fronts shorter than this
  selfCrossKm:60,          // self-crossing: two points >= 400 km apart along the line closer than this
  hookWindowKm:300,        // terminal hook: turning within the last 300 km ...
  hookTurnDeg:120,         // ... above this; trimmed when the hook part is unsupported
  contrastWarmKm:100,      // cross-front contrast: theta_w(warm side +100 km) - theta_w(cold side -300 km)
  contrastColdKm:300,
  minContrastK:2.0,        // median cross-front contrast below this -> reject
  orogM:800,               // orography: points over terrain above 800 m ...
  maskNearKm:75,           // ... or within 75 km of below-ground 850 hPa points
  maxOrogFrac:0.4,         // ... more than 40 % of the front -> reject
  minSupport:0.3,          // trough / cyclonic-shear support fraction ...
  weakContrastK:3.0,       // ... below 0.3 only rejects when contrast is also below 3 K
  dupKm:250, dupFrac:0.5, dupAngleDeg:30   // parallel duplicate of a stronger front
};
function synFilter(fronts,A,X,opt){
  const o=Object.assign({},SYNF_DEFAULTS,opt||{}),D2R=Math.PI/180,R=6371;
  const nR=A.nR,nC=A.nC,la0=A.la(0),dla=A.la(1)-A.la(0),lo0=A.lo(0),dlo=A.lo(1)-A.lo(0);
  const bil=(F,lon,lat)=>{const r=(lat-la0)/dla,c=(lon-lo0)/dlo;if(!(r>=0&&c>=0&&r<=nR-1&&c<=nC-1))return NaN;const r0=Math.min(nR-2,Math.floor(r)),c0=Math.min(nC-2,Math.floor(c)),ty=r-r0,tx=c-c0;
    return(F[r0*nC+c0]*(1-tx)+F[r0*nC+c0+1]*tx)*(1-ty)+(F[(r0+1)*nC+c0]*(1-tx)+F[(r0+1)*nC+c0+1]*tx)*ty;};
  const gcd=(a,b)=>{const h=Math.sin((b[1]-a[1])*D2R/2)**2+Math.cos(a[1]*D2R)*Math.cos(b[1]*D2R)*Math.sin((b[0]-a[0])*D2R/2)**2;return 2*R*Math.asin(Math.min(1,Math.sqrt(h)));};
  const mv=(p,nx,ny,km)=>[p[0]+nx*km/(111.2*Math.cos(p[1]*D2R)),p[1]+ny*km/111.2];
  const brg=(a,b)=>Math.atan2(b[1]-a[1],(b[0]-a[0])*Math.cos((a[1]+b[1])/2*D2R));
  const lenOf=P=>{let s=0;for(let i=1;i<P.length;i++)s+=gcd(P[i-1].p,P[i].p);return s;};
  const turn=P=>{let t=0;for(let i=1;i<P.length-1;i++){const d=brg(P[i].p,P[i+1].p)-brg(P[i-1].p,P[i].p);t+=Math.atan2(Math.sin(d),Math.cos(d));}return Math.abs(t)/D2R;};
  const med=a=>{const v=a.filter(x=>x===x).sort((x,y)=>x-y);return v.length?v[v.length>>1]:NaN;};
  // per-point diagnostics
  const contrastAt=q=>bil(A.tw,...mv(q.p,q.nx,q.ny,o.contrastWarmKm))-bil(A.tw,...mv(q.p,q.nx,q.ny,-o.contrastColdKm));
  const maskPts=[];if(X.MASK)for(let i=0;i<nR;i++)for(let j=0;j<nC;j++)if(X.MASK[i*nC+j])maskPts.push([A.lo(j),A.la(i)]);
  const nearMask=p=>{for(const m of maskPts)if(Math.abs(m[1]-p[1])<1.2&&gcd(p,m)<o.maskNearKm)return true;return false;};
  const out=[];
  fronts.forEach((L,idx)=>{
    const rec={idx,accepted:true,reasons:[],m:{}};let P=L.pts.map((q,i)=>Object.assign({},q,{cls:L.cls[i]}));
    rec.m.len_km=Math.round(lenOf(P));
    // 1 closed loops / self crossing
    const ends=gcd(P[0].p,P[P.length-1].p);let cross=false;
    for(let i=0;i<P.length&&!cross;i+=2){let along=0;for(let j=i+1;j<P.length;j++){along+=gcd(P[j-1].p,P[j].p);if(along>=400&&gcd(P[i].p,P[j].p)<o.selfCrossKm){cross=true;break;}}}
    if((ends<o.loopEndKm&&rec.m.len_km<o.loopMaxLenKm)||(cross&&rec.m.len_km<3000)){rec.accepted=false;rec.reasons.push(cross?"self-crossing loop":"small closed loop (ends "+Math.round(ends)+" km apart)");}
    // 2 orography / below-ground mask edge
    let orog=0;for(const q of P){const z=X.OROG?bil(X.OROG,q.p[0],q.p[1]):0;if(z>o.orogM||nearMask(q.p))orog++;}rec.m.orog_frac=+(orog/P.length).toFixed(2);
    if(rec.m.orog_frac>o.maxOrogFrac){rec.accepted=false;rec.reasons.push("orographic / below-ground edge ("+Math.round(rec.m.orog_frac*100)+" % of points)");}
    // 3 contrast and support, measured on the whole front first
    const C=P.map(contrastAt);rec.m.contrast_K=+med(C).toFixed(2);
    let tr=0,sh=0,nn=0;for(const q of P){const lp=X.LAPP?bil(X.LAPP,q.p[0],q.p[1]):NaN,z=X.ZETA?bil(X.ZETA,q.p[0],q.p[1]):NaN;if(lp!==lp&&z!==z)continue;nn++;if(lp>0)tr++;if(z*Math.sign(q.p[1])>0)sh++;}
    rec.m.trough_frac=nn?+(tr/nn).toFixed(2):null;rec.m.shear_frac=nn?+(sh/nn).toFixed(2):null;rec.m.support=nn?Math.max(tr,sh)/nn:0;
    // 4 terminal hooks: trim only when the hooked part is weaker than the rest (unsupported)
    for(const end of[0,1]){if(!rec.accepted)break;const seq=end?P.slice().reverse():P;let acc=0,k=1;while(k<seq.length&&acc<o.hookWindowKm){acc+=gcd(seq[k-1].p,seq[k].p);k++;}
      const part=seq.slice(0,k);if(part.length<4)continue;const tt=turn(part);if(tt<=o.hookTurnDeg)continue;
      const hc=med(part.map(contrastAt)),rest=med(seq.slice(k).map(contrastAt));
      if(rest!==rest){rec.reasons.push("terminal hook not testable: the window covers the whole front ("+Math.round(tt)+"°)");continue;} // nothing to compare with: leave it to the length rule
      if(!(hc>=0.7*rest&&hc>=o.minContrastK)){const cut=k-1;P=end?P.slice(0,P.length-cut):P.slice(cut);rec.reasons.push("terminal hook trimmed ("+Math.round(tt)+"°, "+Math.round(acc)+" km, contrast "+(hc===hc?hc.toFixed(1):"?")+" K vs "+(rest===rest?rest.toFixed(1):"?")+" K)");}
      else rec.reasons.push("terminal hook kept: supported ("+Math.round(tt)+"°, contrast "+hc.toFixed(1)+" K)");}
    rec.m.len_after_km=Math.round(lenOf(P));
    if(rec.accepted&&rec.m.len_after_km<o.minLenKm){rec.accepted=false;rec.reasons.push("short ("+rec.m.len_after_km+" km < "+o.minLenKm+")");}
    if(rec.accepted&&!(rec.m.contrast_K>=o.minContrastK)){rec.accepted=false;rec.reasons.push("weak cross-front contrast ("+rec.m.contrast_K+" K < "+o.minContrastK+")");}
    if(rec.accepted&&rec.m.support<o.minSupport&&rec.m.contrast_K<o.weakContrastK){rec.accepted=false;rec.reasons.push("no trough / cyclonic-shear support ("+Math.round(rec.m.support*100)+" %) and contrast "+rec.m.contrast_K+" K");}
    rec.m.support=+rec.m.support.toFixed(2);
    rec.P=P;rec.strength=med(L.diag?L.diag.map(q=>q.abz):[])||0;out.push(rec);});
  // 5 parallel duplicates among the survivors: keep the stronger (ABZ), then the longer
  const live=out.filter(r=>r.accepted).sort((a,b)=>(b.strength-a.strength)||(b.m.len_after_km-a.m.len_after_km));
  for(let i=0;i<live.length;i++){const a=live[i];if(!a.accepted)continue;for(let j=0;j<i;j++){const b=live[j];if(!b.accepted)continue;let near=0;
    for(let k=1;k<a.P.length-1;k++){let bd=1e9,bk=-1;for(let m=1;m<b.P.length-1;m++){const d=gcd(a.P[k].p,b.P[m].p);if(d<bd){bd=d;bk=m;}}
      if(bd<o.dupKm&&bk>0){let d=Math.abs(brg(a.P[k-1].p,a.P[k+1].p)-brg(b.P[bk-1].p,b.P[bk+1].p))%Math.PI;d=Math.min(d,Math.PI-d);if(d<o.dupAngleDeg*D2R)near++;}}
    const f=near/Math.max(1,a.P.length-2);if(f>=o.dupFrac){a.accepted=false;a.reasons.push("parallel duplicate of a stronger front ("+Math.round(f*100)+" % within "+o.dupKm+" km)");a.dupOf=b.idx;break;}}}
  for(const r of out)if(r.accepted&&!r.reasons.length)r.reasons.push("accepted: "+r.m.len_after_km+" km, contrast "+r.m.contrast_K+" K, support "+Math.round(r.m.support*100)+" %");
  return{opt:o,records:out};}
if(typeof module!=="undefined")module.exports={synFilter,SYNF_DEFAULTS};
