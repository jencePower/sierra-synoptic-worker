/* Sierra Hotel - continuity and drawing geometry, experimental (GEOM-0.1). A separate product; the detected fronts stay as they are.
   Continuation: two fronts are joined only along the detector's OWN line (zero contour of the front locator TFL) that already runs from one to the
     other and was cut because it narrowly missed the thresholds. All of this must hold in the gap: TFP keeps its sign, ABZ >= abz of the threshold,
     gap <= gapKm, trough or cyclonic shear at >= dyn of its points, and both fronts belong to the zone-aware product. Joined pieces are marked.
     On the development set such gaps match forecasters' fronts as often as detected fronts do; gaps without trough or shear do not (14 % within 250 km).
   Smoothing: 1-2-1 along the 35 km points, no point further than maxShift from where it was detected, ends fixed. */
const GEOM_DEFAULTS={gapKm:600,abz:.7,dyn:.7,passes:8,maxShift:25,ds:35};
const D2R=Math.PI/180,gcd=(a,b)=>{const h=Math.sin((b[1]-a[1])*D2R/2)**2+Math.cos(a[1]*D2R)*Math.cos(b[1]*D2R)*Math.sin((b[0]-a[0])*D2R/2)**2;return 12742*Math.asin(Math.min(1,Math.sqrt(h)));};
function continuations(R,Z,X,K,opt){const o=Object.assign({},GEOM_DEFAULTS,opt||{}),A=R.A,la0=A.la(0),dla=A.la(1)-la0,lo0=A.lo(0),dlo=A.lo(1)-lo0,{nR,nC}=A;
  const s=(F,p)=>{const r=(p[1]-la0)/dla,c=(p[0]-lo0)/dlo;if(!(r>=0&&c>=0&&r<=nR-1&&c<=nC-1))return NaN;const i=Math.min(nR-2,Math.floor(r)),j=Math.min(nC-2,Math.floor(c)),y=r-i,x=c-j;return(F[i*nC+j]*(1-x)+F[i*nC+j+1]*x)*(1-y)+(F[(i+1)*nC+j]*(1-x)+F[(i+1)*nC+j+1]*x)*y;};
  const key=x=>x[0].toFixed(6)+','+x[1].toFixed(6),at=new Map();R.contours.forEach((L,i)=>L.forEach((x,k)=>{const q=key(x);if(!at.has(q))at.set(q,[i,k]);}));const by=new Map();
  if(R.raw.length!==R.fronts.length)return{joins:[],tested:0};R.raw.forEach((f,i)=>{const P=f.pts,a=at.get(key([P[0].lon,P[0].lat])),b=at.get(key([P[P.length-1].lon,P[P.length-1].lat]));if(!a||!b||a[0]!==b[0]||b[1]<=a[1])return;if(!by.has(a[0]))by.set(a[0],[]);by.get(a[0]).push([a[1],b[1],i]);});
  const joins=[];let tested=0;for(const[c,l]of by){l.sort((x,y)=>x[0]-y[0]);for(let i=1;i<l.length;i++){const g=R.contours[c].slice(l[i-1][1],l[i][0]+1);if(g.length<2)continue;let km=0;for(let k=1;k<g.length;k++)km+=gcd(g[k-1],g[k]);if(km>o.gapKm)continue;tested++;
      const fa=Z.fronts[l[i-1][2]],fb=Z.fronts[l[i][2]];if(Z.suppressed.includes(fa.id)||Z.suppressed.includes(fb.id))continue;
      let tf=Infinity,ab=Infinity,n=0;for(const x of g){tf=Math.min(tf,s(A.TFP,x)/K.K1);ab=Math.min(ab,s(A.ABZ,x)/K.K2);if(s(X.LAPP,x)>0||s(X.ZETA,x)*Math.sign(x[1])>0)n++;}
      if(!(tf>0&&ab>=o.abz&&n/g.length>=o.dyn))continue;joins.push({a:l[i-1][2],b:l[i][2],km:Math.round(km),tfp:+tf.toFixed(2),abz:+ab.toFixed(2),dyn:+(n/g.length).toFixed(2),pts:g});}}
  return{joins,tested,s};}
function resample(P,ds){const c=[0];for(let i=1;i<P.length;i++)c.push(c[i-1]+gcd(P[i-1],P[i]));const L=c[c.length-1],n=Math.max(1,Math.round(L/ds)),out=[];let j=0;for(let k=1;k<n;k++){const t=L*k/n;while(j<P.length-2&&c[j+1]<t)j++;const u=(t-c[j])/((c[j+1]-c[j])||1);out.push([P[j][0]+(P[j+1][0]-P[j][0])*u,P[j][1]+(P[j+1][1]-P[j][1])*u]);}return out;}
function smooth(P,o){let Q=P.map(p=>p.slice());for(let it=0;it<o.passes;it++){const q=Q.map(p=>p.slice());for(let i=1;i<P.length-1;i++){let x=(q[i-1][0]+2*q[i][0]+q[i+1][0])/4,y=(q[i-1][1]+2*q[i][1]+q[i+1][1])/4;const d=gcd(P[i],[x,y]);if(d>o.maxShift){const k=o.maxShift/d;x=P[i][0]+(x-P[i][0])*k;y=P[i][1]+(y-P[i][1])*k;}Q[i]=[x,y];}}return Q;}
/* chains of kept fronts -> lines. Each vertex knows its origin: front number and vertex, or -1 for a joined piece */
function build(R,Z,X,K,opt){const o=Object.assign({},GEOM_DEFAULTS,opt||{}),C=continuations(R,Z,X,K,o),A=R.A,nxt=new Map(),prv=new Map();for(const j of C.joins)if(!nxt.has(j.a)&&!prv.has(j.b)){nxt.set(j.a,j);prv.set(j.b,j);}
  /* no rings */for(const[a]of nxt){let k=a,n=0;while(nxt.has(k)&&n++<99){k=nxt.get(k).b;if(k===a){prv.delete(a);nxt.forEach((j,q)=>{if(j.b===a)nxt.delete(q);});break;}}}
  const lines=[];R.fronts.forEach((f,i)=>{if(Z.suppressed.includes('f'+i)||prv.has(i))return;const V=[],parts=[],used=[];let k=i;for(;;){const F=R.fronts[k];parts.push('f'+k);F.pts.forEach((q,n)=>V.push({p:q.p,q,k,n}));const j=nxt.get(k);if(!j)break;used.push(j);for(const p of resample([F.pts[F.pts.length-1].p,...j.pts,R.fronts[j.b].pts[0].p],o.ds)){const x=C.s(A.tx,p),y=C.s(A.ty,p),m=Math.hypot(x,y)||1;V.push({p,q:{nx:x/m,ny:y/m,mx:-x/m,my:-y/m,fs:null},k:-1,n:-1});}k=j.b;}
    const S=smooth(V.map(v=>v.p),o);let mv=0;V.forEach((v,n)=>{v.s=S[n];mv=Math.max(mv,gcd(v.p,v.s));});let L=0;for(let n=1;n<S.length;n++)L+=gcd(S[n-1],S[n]);lines.push({id:'c'+lines.length,parts,V,len:Math.round(L),shift:Math.round(mv),joins:used.map(j=>({a:'f'+j.a,b:'f'+j.b,km:j.km,tfp:j.tfp,abz:j.abz,dyn:j.dyn}))});});
  return{lines,tested:C.tested,opt:o};}
/* type along a line: the joined piece takes the type of the nearer end */
function fill(cls){const o=cls.slice();for(let i=0;i<o.length;i++)if(o[i]==null){let a=i,b=i;while(a>=0&&cls[a]==null)a--;while(b<o.length&&cls[b]==null)b++;o[i]=a<0?cls[b]:b>=o.length?cls[a]:i-a<=b-i?cls[a]:cls[b];}return o;}
module.exports={build,continuations,smooth,fill,gcd,GEOM_DEFAULTS};
