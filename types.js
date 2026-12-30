/* Sierra Hotel - front type diagnostics, experimental (TYPE-0.1). Geometry comes unchanged from the detector.

   SIGN     c is the speed of the boundary along n = grad(theta_w)/|grad(theta_w)|, the direction of the WARMER air, in m/s.
            c > 0: cold air gains ground -> cold front.  c < 0: warm air gains ground -> warm front.  (The detector's own FS = -c.)
   wind     A  c = -V.grad G/|grad G|,  G = |grad theta_w|: the detector's existing method with the 850 hPa wind (grad G points to the cold side)
   geo      B  the same with the geostrophic wind from Z850. No friction, no ageostrophic circulation; poor near the equator and in strong curvature
   track    C  c = distance along n between this front and its counterparts 3 h earlier and later / 6 h. Phase speed of the detected line: it also moves
               when the gradient reorganises (frontogenesis on one side), so it is not always movement of air
   trend    D  c = -(d theta_w/dt)/G, d/dt = centred over 6 h: speed at which theta_w lines move. Contains diabatic heating and vertical motion;
               compared with advection (-V.grad theta_w) the remainder shows how much is not horizontal transport
   F        frontogenesis (1/G) D|grad theta_w|/Dt from the horizontal wind, K/(100 km)/3 h: > 0 strengthening, < 0 weakening */
const D2R=Math.PI/180,RE=6371;
const TYPE_DEFAULTS={dtMaxKmH:110,orient:45,ambKm:120,backKm:80,startMs:1.5};
const km=(a,b)=>[(b[0]-a[0])*111.2*Math.cos((a[1]+b[1])/2*D2R),(b[1]-a[1])*111.2],hyp=Math.hypot;
function sampler(A){const la0=A.la(0),dla=A.la(1)-A.la(0),lo0=A.lo(0),dlo=A.lo(1)-A.lo(0),{nR,nC}=A;return(F,p)=>{if(!F)return NaN;const r=(p[1]-la0)/dla,c=(p[0]-lo0)/dlo;if(!(r>=0&&c>=0&&r<=nR-1&&c<=nC-1))return NaN;const r0=Math.min(nR-2,Math.floor(r)),c0=Math.min(nC-2,Math.floor(c)),y=r-r0,x=c-c0;return(F[r0*nC+c0]*(1-x)+F[r0*nC+c0+1]*x)*(1-y)+(F[(r0+1)*nC+c0]*(1-x)+F[(r0+1)*nC+c0+1]*x)*y;};}
/* ---- correspondence: along the thermal normal of a point, the crossing with a front of the other time whose warm side points the same way */
function lineNormalOK(f,i,o){const a=f.pts[Math.max(0,i-1)].p,b=f.pts[Math.min(f.pts.length-1,i+1)].p,v=km(a,b),l=hyp(v[0],v[1])||1,q=f.pts[i];return Math.abs(v[0]*q.nx+v[1]*q.ny)/l<Math.sin(o.orient*D2R);}
function cross(q,G,maxKm,o){const hits=[];for(let j=0;j<G.length;j++){const P=G[j].pts;let last=null;for(let k=1;k<P.length;k++){const a=km(q.p,P[k-1].p),b=km(q.p,P[k].p),fa=-a[0]*q.ny+a[1]*q.nx,fb=-b[0]*q.ny+b[1]*q.nx;if((fa>0)===(fb>0))continue;const t=fa/(fa-fb),x=a[0]+(b[0]-a[0])*t,y=a[1]+(b[1]-a[1])*t,s=x*q.nx+y*q.ny;if(Math.abs(s)>maxKm)continue;
    const m=P[t<.5?k-1:k];if(m.nx*q.nx+m.ny*q.ny<Math.cos(o.orient*D2R))continue;hits.push({j,k:t<.5?k-1:k,s});}}return hits.sort((a,b)=>Math.abs(a.s)-Math.abs(b.s));}
function matchFrames(F,G,dtH,o){/* F -> G; a match counts only when it is unique, points back to where it came from and is shared by its neighbours */
  const max=o.dtMaxKmH*dtH,raw=F.map((f,i)=>f.pts.map((q,k)=>{if(!lineNormalOK(f,k,o))return{r:"line runs along the gradient"};const h=cross(q,G,max,o);if(!h.length)return{r:"no counterpart"};
    if(h[1]&&Math.abs(h[1].s)-Math.abs(h[0].s)<o.ambKm&&(h[1].j!==h[0].j||Math.abs(h[1].k-h[0].k)>3))return{r:"ambiguous",c:h.slice(0,2)};
    const b=cross(G[h[0].j].pts[h[0].k],F,max,o)[0];if(!b||b.j!==i||hyp(...km(q.p,F[i].pts[b.k].p))>o.backKm+Math.abs(h[0].s)*.5)return{r:"not mutual"};return{j:h[0].j,k:h[0].k,s:h[0].s};}));
  raw.forEach(m=>{for(let k=0;k<m.length;k++){if(m[k].j==null)continue;let a=k,b=k;while(a>0&&m[a-1].j===m[k].j)a--;while(b<m.length-1&&m[b+1].j===m[k].j)b++;if(b-a+1<3)for(let q=a;q<=b;q++)m[q]={r:"isolated match"};k=b;}});
  return raw;}
/* segment links with their share, and what happened: formed, decayed, split, merged */
function links(F,G,M){const L=[];M.forEach((m,i)=>{const n=new Map();m.forEach((x,k)=>{if(x.j!=null){const a=n.get(x.j)||{n:0,a:k,b:k};a.n++;a.b=k;n.set(x.j,a);}});for(const[j,a]of n)L.push({i,j,n:a.n,from:[a.a,a.b],fi:a.n/F[i].pts.length,fj:a.n/G[j].pts.length});});return L;}
/* ---- fields */
function fieldsAt(fr,prev,next){const A=fr.A,s=sampler(A),{nR,nC}=A,N=nR*nC,P=prev&&prev.A,Q=next&&next.A,dt=((next?next.h:fr.h)-(prev?prev.h:fr.h))*3600,T=new Float64Array(N).fill(NaN);
  if(dt>0){const a=(P||A).tw,b=(Q||A).tw;for(let k=0;k<N;k++)T[k]=(b[k]-a[k])/dt;}
  const F=new Float64Array(N).fill(NaN),d=(X,k,a,h)=>(X[k+a]-X[k-a])/(2*h);const dla=(A.la(1)-A.la(0)),dlo=(A.lo(1)-A.lo(0));
  for(let i=1;i<nR-1;i++)for(let j=1;j<nC-1;j++){const k=i*nC+j,hx=dlo*A.mx[i],hy=dla*A.my,ux=d(A.U,k,1,hx),vx=d(A.V,k,1,hx),uy=d(A.U,k,nC,hy),vy=d(A.V,k,nC,hy),tx=A.tx[k],ty=A.ty[k];F[k]=-(tx*tx*ux+ty*ty*vy+tx*ty*(vx+uy))/A.G[k];}
  return{s,T,F,centred:!!(prev&&next)};}
/* ---- all diagnostics for the fronts of frame k. frame: {h, A, Ug, Vg (smoothed like A.U), fronts:[{id,pts:[{p,nx,ny}],cls}]} */
function diagnose(frames,k,opt){const o=Object.assign({},TYPE_DEFAULTS,opt||{}),fr=frames[k],prev=frames[k-1]||null,next=frames[k+1]||null,A=fr.A,fl=fieldsAt(fr,prev,next),s=fl.s;
  const gG=(()=>{const{nR,nC}=A,gx=new Float64Array(nR*nC).fill(NaN),gy=gx.slice(),dla=A.la(1)-A.la(0),dlo=A.lo(1)-A.lo(0);for(let i=1;i<nR-1;i++)for(let j=1;j<nC-1;j++){const q=i*nC+j;gx[q]=(A.G[q+1]-A.G[q-1])/(2*dlo*A.mx[i]);gy[q]=(A.G[q+nC]-A.G[q-nC])/(2*dla*A.my);}return[gx,gy];})();
  const MP=prev&&matchFrames(fr.fronts,prev.fronts,fr.h-prev.h,o),MN=next&&matchFrames(fr.fronts,next.fronts,next.h-fr.h,o);
  const out=fr.fronts.map((f,i)=>f.pts.map((q,n)=>{const gx=s(gG[0],q.p),gy=s(gG[1],q.p),g=hyp(gx,gy)||NaN,G=s(A.G,q.p),u=s(A.U,q.p),v=s(A.V,q.p),ug=s(fr.Ug,q.p),vg=s(fr.Vg,q.p),t=s(fl.T,q.p),tx=s(A.tx,q.p),ty=s(A.ty,q.p),adv=-(u*tx+v*ty);
    const a=MP&&MP[i][n],b=MN&&MN[i][n],da=a&&a.j!=null?a.s:null,db=b&&b.j!=null?b.s:null;let track=NaN,how=null;if(da!=null&&db!=null){track=(db-da)*1e3/((next.h-prev.h)*3600);how="both";}else if(db!=null){track=db*1e3/((next.h-fr.h)*3600);how="next";}else if(da!=null){track=-da*1e3/((fr.h-prev.h)*3600);how="prev";}
    return{b3:da!=null?-da*1e3/((fr.h-prev.h)*3600):NaN,f3:db!=null?db*1e3/((next.h-fr.h)*3600):NaN,wind:-(u*gx+v*gy)/g,windN:u*q.nx+v*q.ny,geo:-(ug*gx+vg*gy)/g,geoN:ug*q.nx+vg*q.ny,track,how,why:track===track?null:(b&&b.r)||(a&&a.r)||"no neighbouring time",trend:-t/G,adv:adv*108e2,dth:t*108e2,F:s(fl.F,q.p)*1e5*108e2,bend:Math.abs(Math.atan2(gx*q.ny-gy*q.nx,-(gx*q.nx+gy*q.ny)))/D2R};}));
  return{pts:out,back:MP,fwd:MN};}
/* ---- combined type: the sequence of types along the front that contradicts the diagnostics least.
   At each point a type costs how far each speed lies outside its range (cold c > thr, stationary |c| <= thr, warm c < -thr), in units of sig,
   capped, averaged over the diagnostics. The 5-knot limit is the forecasters' definition of a stationary front, not a tuned value. The actual wind
   does not vote: on the tuning cases it says "warm" for fronts that stand still (median 2.2 m/s toward the cold air at 850 hPa). Every change of type costs `change` km of one full unit, so a short flip needs strong evidence and a
   long one little: genuine waves and stationary sections survive. "Unclear" has a fixed cost and wins where the diagnostics contradict. */
const CLASS_DEFAULTS={thr:2.57,sig:2.5,cap:2,change:150,unclear:0.55,win:200,w:{track:1,trend:1,geo:.5}};
function gauss(v,ds,win){const sg=win/2/ds;return v.map((_,i)=>{let s=0,w=0;for(let k=Math.max(0,Math.ceil(i-2*sg));k<=Math.min(v.length-1,i+2*sg);k++){const x=v[k];if(x==null||x!==x)continue;const g=Math.exp(-.5*((k-i)/(sg||1))**2);s+=x*g;w+=g;}return w>.3?s/w:NaN;});}
const ST=["cold","warm","stat","uncl"];
function classify(P,ds,opt){const o=Object.assign({},CLASS_DEFAULTS,opt||{}),K=Object.keys(o.w).filter(k=>o.w[k]>0),V={};for(const k of K)V[k]=gauss(P.map(p=>p[k]),ds,o.win);
  const n=P.length,C=[],sp=[];for(let i=0;i<n;i++){let W=0,c=[0,0,0],m=0;for(const k of K){const v=V[k][i];if(!(v===v))continue;const w=o.w[k],q=x=>w*Math.min(o.cap,Math.max(0,x)/o.sig);c[0]+=q(o.thr-v);c[1]+=q(v+o.thr);c[2]+=q(Math.abs(v)-o.thr);m+=w*v;W+=w;}
    if(!W){C.push([0,0,0,0]);sp.push(NaN);continue;}C.push([c[0]/W,c[1]/W,c[2]/W,o.unclear]);sp.push(m/W);}
  const B=[],J=C.length?[C[0].map(x=>x*ds)]:[];for(let i=1;i<n;i++){const p=J[i-1],b=[],r=[];let mn=0;for(let s=1;s<4;s++)if(p[s]<p[mn])mn=s;for(let s=0;s<4;s++){const stay=p[s],go=p[mn]+o.change;if(stay<=go){r.push(stay+C[i][s]*ds);b.push(s);}else{r.push(go+C[i][s]*ds);b.push(mn);}}J.push(r);B.push(b);}
  let s=0;for(let q=1;q<4;q++)if(J[n-1][q]<J[n-1][s])s=q;const cls=new Array(n);for(let i=n-1;i>=0;i--){cls[i]=s;if(i)s=B[i-1][s];}
  return{cls:cls.map(q=>ST[q]),speed:sp,cost:C.map((c,i)=>c[cls[i]]),V,why:cls.map((q,i)=>{const t=K.map(k=>{const v=V[k][i];return v===v?(v>o.thr?"cold":v<-o.thr?"warm":"stat"):null;}).filter(Boolean),d=new Set(t);return{agree:t.filter(x=>x===ST[q]).length,of:t.length,conflict:d.has("cold")&&d.has("warm")};})};}
/* ---- TRACK-LED (TYPE-0.2): the tracked speed leads. Its own error is known at every point: half the difference between the speeds of the
   last and the next 3 hours (not below s0; s1 when only one side was matched). The support, mean of theta_w trend and geostrophic speed,
   differs from a well-determined track by sup m/s. Both are weighted by 1/error^2, so a steady track hardly listens to the support and a jumpy
   one (split, merger, reorganising gradient) does. Without a track the support stands alone ("fallback"). Where track and trend, or track and
   geostrophic wind, say cold against warm the type stays unclear. s0, s1, sup are measured on the development set, not tuned on scores. */
const TRACK_DEFAULTS={thr:2.57,s0:.8,s1:2,sup:1.9,sig:2.5,change:150,unclear:.55,win:200};
function classifyTrack(P,ds,opt){const o=Object.assign({},TRACK_DEFAULTS,opt||{}),ok=v=>v===v&&v!=null,n=P.length;
  const V=P.map(p=>{const q=[p.trend,p.geo].filter(ok),s=q.length?q.reduce((a,b)=>a+b,0)/q.length:NaN;if(!ok(p.track))return{v:s,e:ok(s)?Math.hypot(o.sup,o.s1):NaN,src:ok(s)?'f':'-'};const e=ok(p.b3)&&ok(p.f3)?Math.max(o.s0,Math.abs(p.b3-p.f3)/2):o.s1;if(!ok(s))return{v:p.track,e,src:'t'};const a=e*e/(e*e+o.sup*o.sup);return{v:p.track+(s-p.track)*a,e:e*o.sup/Math.hypot(e,o.sup),src:'t'};});
  const c=classify(V.map(x=>({v:x.v})),ds,{thr:o.thr,sig:o.sig,change:o.change,unclear:o.unclear,win:o.win,w:{v:1}}),g=k=>gauss(P.map(p=>p[k]),ds,o.win),tr=g('track'),td=g('trend'),ge=g('geo'),opp=(a,b)=>a>o.thr&&b<-o.thr||a<-o.thr&&b>o.thr;
  const con=P.map((p,i)=>ok(p.track)&&(opp(tr[i],td[i])||opp(tr[i],ge[i])));return{cls:c.cls.map((x,i)=>con[i]||V[i].src==='-'?'uncl':x),speed:c.speed,err:V.map(x=>x.e),src:V.map((x,i)=>con[i]?'x':x.src)};}
module.exports={classifyTrack,TRACK_DEFAULTS,classify,CLASS_DEFAULTS,gauss,diagnose,matchFrames,links,TYPE_DEFAULTS,sampler,km};
