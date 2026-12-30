/* Sierra Hotel - vertical frontal structure, experimental (VERT-0.1).
   The validated detector (ofd_v31.js) is run unchanged on theta_w at other levels. The engine takes T and RH at 850 hPa, so a theta_w field is
   handed over as the saturated 850 hPa temperature with exactly that theta_w (exact inverse by table); mathematics, smoothing and grid stay the same.
   Levels: s2 = 2 m, agl = 1 km above the model terrain (ECMWF's choice), 925, 850, 700. Below-ground points are empty (surface pressure < level + 15 hPa). */
const OFD=require('./ofd_v31.js');
const rh=(T,q,p)=>{const e=p*q/(q+.621981*(1-q)),w=611.21*Math.exp(17.502*(T-273.16)/(T-32.19)),i=611.21*Math.exp(22.587*(T-273.16)/(T+.7)),a=T<=250.16?0:T<273.16?((T-250.16)/23)**2:1;return Math.max(0,Math.min(100,100*e/(a*w+(1-a)*i)));};
const es=t=>611.21*Math.exp(17.502*(t-273.16)/(t-32.19));
const TB=(()=>{const a=[];for(let t=-90;t<=60;t+=.05)a.push(OFD.thetaW(t+273.15,100,850));return a;})();
function inv(w){if(!(w>TB[0]&&w<TB[TB.length-1]))return null;let a=0,b=TB.length-1;while(b-a>1){const m=(a+b)>>1;if(TB[m]<=w)a=m;else b=m;}return -90+.05*(a+(w-TB[a])/(TB[b]-TB[a]));}
/* everything on the detector's 0.5 deg grid. ana: 850 hPa block of the prepared file (T degC, RH, U, V, GH?, OROG), L: level file */
function levels(ana,L,z850){const nR=ana.lat.length,nC=ana.lon.length,N=nR*nC,F=L.fields,H=L.header;if(H.nLat!==nR||H.nLon!==nC||Math.abs(H.lat0-ana.lat[0])>1e-6||Math.abs(H.lon0-ana.lon[0])>1e-6)throw new Error('level file and 850 hPa grid differ');
  const mk=()=>new Float64Array(N).fill(NaN),W={s2:mk(),agl:mk(),925:mk(),850:mk(),700:mk()},U={},V={};for(const k in W){U[k]=mk();V[k]=mk();}
  for(let k=0;k<N;k++){const r=(k/nC)|0,c=k%nC,sp=F.sp[k],z0=ana.OROG[k],P=[];const t2=F['2t'][k]+273.15,d2=F['2d']?F['2d'][k]+273.15:NaN,e=es(d2),q2=.622*e/(sp-.378*e);
    if(d2===d2){W.s2[k]=OFD.thetaW(t2,Math.min(100,100*es(d2)/es(t2)),sp/100);P.push([z0+2,t2,q2,sp,F['10u'][k],F['10v'][k]]);}U.s2[k]=F['10u'][k];V.s2[k]=F['10v'][k];
    if(sp>=94000){const T=F.t925[k]+273.15,q=F.q925[k];W[925][k]=OFD.thetaW(T,rh(T,q,92500),925);U[925][k]=F.u925[k];V[925][k]=F.v925[k];P.push([F.gh925[k],T,q,92500,F.u925[k],F.v925[k]]);}
    const T8=ana.T[r][c];if(T8!=null&&T8===T8){W[850][k]=OFD.thetaW(T8+273.15,ana.RH[r][c],850);U[850][k]=ana.U[r][c];V[850][k]=ana.V[r][c];const T=T8+273.15,h=ana.RH[r][c]/100,e8=h*es(T);P.push([z850?z850[k]:NaN,T,.622*e8/(85000-.378*e8),85000,U[850][k],V[850][k]]);}
    if(sp>=71500){const T=F.t700[k]+273.15,q=F.q700[k];W[700][k]=OFD.thetaW(T,rh(T,q,70000),700);U[700][k]=F.u700[k];V[700][k]=F.v700[k];P.push([F.gh700[k],T,q,70000,U[700][k],V[700][k]]);}
    /* 850 hPa height when it is not stored: hypsometric between its neighbours */
    const zt=z0+1000;for(let i=0;i<P.length;i++)if(!(P[i][0]===P[i][0])){const a=P[i-1],b=P[i+1];P[i][0]=a&&b?a[0]+(b[0]-a[0])*Math.log(a[3]/85000)/Math.log(a[3]/b[3]):NaN;}
    let i=1;while(i<P.length&&P[i][0]<zt)i++;if(i<P.length&&P[i-1][0]<=zt&&P[i][0]>P[i-1][0]){const a=P[i-1],b=P[i],f=(zt-a[0])/(b[0]-a[0]),m=n=>a[n]+(b[n]-a[n])*f,p=a[3]*Math.pow(b[3]/a[3],f);W.agl[k]=OFD.thetaW(m(1),rh(m(1),m(2),p),p/100);U.agl[k]=m(4);V.agl[k]=m(5);}}
  return{W,U,V,nR,nC,lat:ana.lat,lon:ana.lon};}
function detect(LV,k,prm){const{nR,nC}=LV,rows=(F,f)=>LV.lat.map((_,r)=>Array.from({length:nC},(_,c)=>{const v=F[r*nC+c];return v===v?(f?f(v):v):null;}));const p=OFD.params(.5,{over:prm});p.lab=true;const T=rows(LV.W[k],inv);
  return OFD.analyse({lat:LV.lat,lon:LV.lon,T,RH:T.map(r=>r.map(v=>v==null?null:100)),U:rows(LV.U[k]),V:rows(LV.V[k])},p);}
/* 850 hPa is the reference: exactly the published detection, from the same rounded T, humidity and wind */
function detect850(a,PRM){const q=(m,s)=>m.map(r=>r.map(v=>v==null||!isFinite(v)?null:Math.round(v*s)/s)),p=OFD.params(.5,{over:PRM});p.lab=true;return OFD.analyse({lat:a.lat,lon:a.lon,T:q(a.T,100),RH:q(a.RH,10),U:q(a.U,100),V:q(a.V,100)},p);}
const LEVEL_K={s2:[1,1],agl:[1.2,1.2],925:[1.2,1.2],850:[1,1],700:[.75,.75]};   /* factors on K1, K2 of the 850 hPa calibration; chosen on the 24 tuning dates */
/* ---- association of two neighbouring levels.
   Cold air lies as a wedge below warm air, so a boundary moves toward the cold side with height. s = distance of the UPPER front from the lower one toward the cold air, km.
   Allowed: -back..+far. back covers steep cold fronts, whose nose can lean forward, and the 1.5 deg smoothing; far is a slope of 1:400. */
const VDEF={back:{925:100,850:150},far:400,orient:45,ambKm:100,minRun:4,contrastKm:150,ratio:.3,minContrast:1,weakG:7.3e-6};
const D2=Math.PI/180,hyp=Math.hypot,kmv=(a,b)=>[(b[0]-a[0])*111.2*Math.cos((a[1]+b[1])/2*D2),(b[1]-a[1])*111.2],shift=(p,nx,ny,d)=>[p[0]+nx*d/(111.2*Math.cos(p[1]*D2)),p[1]+ny*d/111.2];
const smp=LV=>{const la0=LV.lat[0],dla=LV.lat[1]-la0,lo0=LV.lon[0],dlo=LV.lon[1]-lo0,{nR,nC}=LV;return(F,p)=>{const r=(p[1]-la0)/dla,c=(p[0]-lo0)/dlo;if(!(r>=0&&c>=0&&r<=nR-1&&c<=nC-1))return NaN;const r0=Math.min(nR-2,Math.floor(r)),c0=Math.min(nC-2,Math.floor(c)),y=r-r0,x=c-c0;return(F[r0*nC+c0]*(1-x)+F[r0*nC+c0+1]*x)*(1-y)+(F[(r0+1)*nC+c0]*(1-x)+F[(r0+1)*nC+c0+1]*x)*y;};};
/* crossings of the thermal normal of q with the fronts G; e = +1: distance counted toward the warm side, -1: toward the cold side */
function hits(q,G,lo,hi,e,o){const H=[];for(let j=0;j<G.length;j++){const P=G[j].pts;for(let k=1;k<P.length;k++){if(Math.abs(P[k].p[1]-q.p[1])>8)continue;const a=kmv(q.p,P[k-1].p),b=kmv(q.p,P[k].p),fa=-a[0]*q.ny+a[1]*q.nx,fb=-b[0]*q.ny+b[1]*q.nx;if((fa>0)===(fb>0))continue;const t=fa/(fa-fb),s=e*((a[0]+(b[0]-a[0])*t)*q.nx+(a[1]+(b[1]-a[1])*t)*q.ny);if(s<lo||s>hi)continue;const m=P[t<.5?k-1:k],cs=m.nx*q.nx+m.ny*q.ny;if(cs<Math.cos(o.orient*D2))continue;H.push({j,k:t<.5?k-1:k,s,cs});}}return H.sort((a,b)=>Math.abs(a.s)-Math.abs(b.s));}
/* fields: at(F,p); lo/up = {k, fronts, A (detector fields), z (height field)} ; X = {LAPP, ZETA per level} */
function link(LV,lo,up,X,opt){const o=Object.assign({},VDEF,opt||{}),at=smp(LV),back=o.back[lo.k],con=(L,q)=>{const a=at(L.A.tw,shift(q.p,q.nx,q.ny,o.contrastKm)),b=at(L.A.tw,shift(q.p,q.nx,q.ny,-o.contrastKm));return a-b;};
  const raw=lo.fronts.map((f,i)=>f.pts.map((q,n)=>{const zl=at(lo.z,q.p),zu=at(up.z,q.p),dz=zu-zl;if(!(dz>0))return{r:'ground'};if(!(at(up.A.tw,q.p)===at(up.A.tw,q.p)))return{r:'ground'};const far=dz*o.far/1000,h=hits(q,up.fronts,-back,far,-1,o);
    if(!h.length){let g=0;for(let d=-back;d<=far;d+=50){const v=at(up.A.G,shift(q.p,-q.nx,-q.ny,d));if(v>g)g=v;}return{r:g>=o.weakG?'gradient only':'nothing',dz};}
    const c=h[0],c2=h.find(x=>x.j!==c.j);if(c2&&Math.abs(c2.s)-Math.abs(c.s)<o.ambKm&&Math.abs(c2.s-c.s)>50)return{r:'ambiguous',dz};
    const u=up.fronts[c.j].pts[c.k],b=hits(u,lo.fronts,-back,far,1,o)[0];if(!b||b.j!==i)return{r:'ambiguous',dz};
    const ca=con(lo,q),cb=con(up,u);if(!(ca>=o.minContrast&&cb>=o.minContrast&&Math.min(ca,cb)/Math.max(ca,cb)>=o.ratio))return{r:'contrast differs',dz,ca,cb};
    const mid=[(q.p[0]+u.p[0])/2,(q.p[1]+u.p[1])/2],gm=hyp(at(lo.A.tx,mid)+at(up.A.tx,mid),at(lo.A.ty,mid)+at(up.A.ty,mid))/2,w=[at(X.ZETA[lo.k],q.p)>0,at(X.ZETA[up.k],u.p)>0,at(X.LAPP,q.p)>0];
    return{j:c.j,k:c.k,s:c.s,dz,ev:{orient:(c.cs-Math.cos(o.orient*D2))/(1-Math.cos(o.orient*D2)),contrast:Math.min(ca,cb)/Math.max(ca,cb),between:Math.min(1,gm/o.weakG||0),wind:(w[0]+w[1]+w[2])/3,slope:c.s>=0?1:1+c.s/back},ca,cb};}));
  raw.forEach(m=>{for(let k=0;k<m.length;k++){if(m[k].j==null)continue;let b=k;while(b<m.length-1&&m[b+1].j===m[k].j)b++;if(b-k+1<Math.min(o.minRun,m.length))for(let q=k;q<=b;q++)m[q]={r:'isolated',dz:m[q].dz};k=b;}});
  const med=v=>{v=v.slice().sort((a,b)=>a-b);return v[v.length>>1];},L=[];raw.forEach((m,i)=>{const by=new Map();m.forEach((x,n)=>{if(x.j!=null){const a=by.get(x.j)||[];a.push([n,x]);by.set(x.j,a);}});for(const[j,a]of by){const sh=Math.min(1,a.length/Math.min(lo.fronts[i].pts.length,up.fronts[j].pts.length)),s=med(a.map(x=>x[1].s)),dz=med(a.map(x=>x[1].dz)),ev={overlap:sh};for(const k in a[0][1].ev)ev[k]=a.reduce((q,x)=>q+x[1].ev[k],0)/a.length;const v=Object.values(ev);
    L.push({lo:lo.k,up:up.k,i,j,n:a.length,from:[a[0][0],a[a.length-1][0]],to:[Math.min(...a.map(x=>x[1].k)),Math.max(...a.map(x=>x[1].k))],s:Math.round(s),spread:Math.round(med(a.map(x=>Math.abs(x[1].s-s)))),dz:Math.round(dz),slope:s>10?Math.round(s*1000/dz):null,share:+sh.toFixed(2),ev:Object.fromEntries(Object.entries(ev).map(([k,x])=>[k,+x.toFixed(2)])),coh:+(v.reduce((x,y)=>x+y,0)/v.length).toFixed(2)});}});
  return{pts:raw,links:L};}
/* the same status seen from the upper front: which of its points are reached by an accepted link */
function fromAbove(up,lo,K,at,opt){const o=Object.assign({},VDEF,opt||{}),back=o.back[lo.k],m=up.fronts.map(f=>f.pts.map(()=>null));for(const l of K.links)for(let k=l.to[0];k<=l.to[1];k++)m[l.j][k]={j:l.i,s:l.s,coh:l.coh};
  return up.fronts.map((f,i)=>f.pts.map((q,n)=>{if(m[i][n])return m[i][n];if(!(at(lo.A.tw,q.p)===at(lo.A.tw,q.p)))return{r:'ground'};const dz=at(up.z,q.p)-at(lo.z,q.p),h=hits(q,lo.fronts,-back,dz*o.far/1000,1,o);if(h.length)return{r:'ambiguous'};let g=0;for(let d=-back;d<=dz*o.far/1000;d+=50){const v=at(lo.A.G,shift(q.p,q.nx,q.ny,d));if(v>g)g=v;}return{r:g>=o.weakG?'gradient only':'nothing'};}));}
/* ---- whole analysis */
function analyse(ana,L,PRM,opt){const LV=levels(ana,L),N=LV.nR*LV.nC,F=L.fields,at=smp(LV),z8=new Float64Array(N);for(let k=0;k<N;k++)z8[k]=F.gh925[k]+(F.gh700[k]-F.gh925[k])*Math.log(925/850)/Math.log(925/700);
  const Z={925:F.gh925,850:z8,700:F.gh700},D={};for(const k of['s2','agl','925','850','700']){const A=k==='850'?detect850(ana,PRM):detect(LV,k,Object.assign({},PRM,{K1:PRM.K1*LEVEL_K[k][0],K2:PRM.K2*LEVEL_K[k][1]}));D[k]={k,fronts:A.fronts,A:A.A,z:Z[k]};}
  /* vorticity of the smoothed wind of each level */
  const ZETA={};for(const k of['925','850','700']){const A=D[k].A,z=ZETA[k]=new Float64Array(N).fill(NaN),{nR,nC}=A,dla=A.la(1)-A.la(0),dlo=A.lo(1)-A.lo(0);for(let r=1;r<nR-1;r++)for(let c=1;c<nC-1;c++){const q=r*nC+c;z[q]=((A.V[q+1]-A.V[q-1])/(2*dlo*A.mx[r])-(A.U[q+nC]-A.U[q-nC])/(2*dla*A.my))*Math.sign(LV.lat[r]);}}
  const X={ZETA,LAPP:ana.LAPP},a=link(LV,D[925],D[850],X,opt),b=link(LV,D[850],D[700],X,opt),dn=fromAbove(D[850],D[925],a,at,opt);
  const cls850=D[850].fronts.map((f,i)=>f.pts.map((q,n)=>{const lo=dn[i][n],hi=b.pts[i][n],L1=lo.j!=null,H1=hi.j!=null;return L1&&H1?'deep':L1?'low':lo.r==='ground'?(H1?'terrain':'terrain'):lo.r==='nothing'?(H1?'elevated':'single'):H1?'amb-up':'amb';}));
  const cls925=D[925].fronts.map((f,i)=>a.pts[i].map(x=>x.j!=null?(b.pts[x.j][x.k].j!=null?'deep':'low'):x.r==='nothing'?'shallow':'amb'));
  /* structures: fronts joined by links that cover at least 30 % of the shorter one */
  const id=new Map(),find=x=>{while(id.has(x)&&id.get(x)!==x)x=id.get(x);return x;};for(const k of['925','850','700'])D[k].fronts.forEach((_,i)=>id.set(k+':'+i,k+':'+i));for(const l of[...a.links,...b.links])if(l.share>=.3)id.set(find(l.up+':'+l.j),find(l.lo+':'+l.i));
  return{version:'VERT-0.1',LV,D,X,links:[...a.links,...b.links],low:a,high:b,down:dn,cls850,cls925,sid:(k,i)=>find(k+':'+i),at,z:Z};}
/* ---- estimated surface fronts (SFC-0.1): the 925 hPa fronts where 925 hPa is above ground, the fronts 1 km above the terrain elsewhere, both after the
   unchanged zone rules (ZONE-0.1: trough or cyclonic shear, duplicates). No extrapolation: on the tuning dates moving a front down the measured
   slope made the position worse at every distance. ev per point: l = linked to 850 hPa, a = unclear, s = nothing above, t = high ground */
function surface(M,ana,PRM){const{zoneAnalyse}=require('./zones.js'),off=k=>{const d=M.D[k],r=zoneAnalyse(d.fronts,d.A,{OROG:ana.OROG,MASK:ana.MASK,LAPP:ana.LAPP,ZETA:k==='agl'?ana.ZETA:M.X.ZETA[k]},{K1:PRM.K1*LEVEL_K[k][0],K2:PRM.K2*LEVEL_K[k][1]});return new Set(r.suppressed);},o=[],z9=off('925'),za=off('agl'),{lat,lon,nC}=M.LV,W=M.LV.W[925],
  low=p=>{const v=W[Math.round((p[1]-lat[0])/(lat[1]-lat[0]))*nC+Math.round((p[0]-lon[0])/(lon[1]-lon[0]))];return v===v;};
  M.D[925].fronts.forEach((f,i)=>{if(z9.has('f'+i))return;o.push({id:'s'+i,src:'925',pts:f.pts,cls:f.cls,ev:M.cls925[i].map(c=>c==='deep'||c==='low'?'l':c==='shallow'?'s':'a')});});
  M.D.agl.fronts.forEach((f,i)=>{if(za.has('f'+i))return;for(let a=0;a<f.pts.length;a++){if(low(f.pts[a].p))continue;let b=a;while(b<f.pts.length-1&&!low(f.pts[b+1].p))b++;if(b-a+1>=4)o.push({id:'h'+i,src:'agl',pts:f.pts.slice(a,b+1),cls:f.cls.slice(a,b+1),ev:f.pts.slice(a,b+1).map(()=>'t')});a=b;}});
  return{version:'SFC-0.1',lines:o,off925:[...z9]};}
module.exports={levels,detect,detect850,analyse,surface,link,smp,shift,inv,rh,LEVEL_K,VDEF};
