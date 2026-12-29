/* ===== OFD 2.0 — Objective Front Detection (Sierra Hotel) =====
   Method: Hewson (1998) thermal front parameter on 850 hPa wet-bulb potential temperature,
   as implemented by Sansom & Catto (2024, GMD 17, 6137) in front_id (MIT, (c) 2022 Phil Sansom).
   Core equations, smoothing, finite differences, contour-then-mask extraction, 170 km join and
   250 km minimum length follow the reference code. Sierra Hotel adds: below-ground masking,
   scale-aware resampling/smoothing for coarse point grids, physical-distance geometry clean-up,
   along-front class regularisation, ridge+cyclone occlusions, confidence and temporal tracking.
   Pure functions: no app globals, so the same code runs in node for validation. */
const OFD=(function(){
 const RE=6378137,D2R=Math.PI/180,NaNv=NaN;
 /* ---------- thermodynamics (compute_thetaw.R) ---------- */
 function thetaW(Tk,RH,p){ /* Tk K, RH %, p hPa -> theta_w K */
  if(!(Tk>0)||!(RH>=0))return NaNv;const C=273.15,es=6.112*Math.exp(17.67*(Tk-C)/(Tk-C+243.5)),e=Math.max(1e-3,Math.min(100,RH))/100*es,
   le=Math.log(e/6.112),td=C+243.5*le/(17.67-le),r=0.622*e/(p-e),tl=1/(1/(td-56)+Math.log(Tk/td)/800)+56,
   thl=Tk*Math.pow(1000/(p-e),287.04/1005.7)*Math.pow(Tk/tl,0.28*r),the=thl*Math.exp((3036/tl-1.78)*r*(1+0.448*r));
  if(!(the>=173.15))return the;const X=the/C,X2=X*X,X3=X2*X,X4=X3*X;
  return the-Math.exp((7.101574-20.68208*X+16.11182*X2+2.574631*X3-5.205688*X4)/(1-3.552497*X+3.781782*X2-0.6899655*X3-0.5929340*X4));}
 /* surface pressure from MSLP + terrain height (hypsometric, standard lapse) */
 function psfc(mslp,z){return z>0?mslp*Math.pow(1-2.25577e-5*z,5.25588):mslp;}
 /* ---------- grid helpers: flat Float64Array, row-major, NaN = missing ---------- */
 function grid(nR,nC,f){const a=new Float64Array(nR*nC);if(f!=null)a.fill(f);return a;}
 function fromRows(rows){const nR=rows.length,nC=rows[0].length,a=grid(nR,nC);for(let r=0;r<nR;r++)for(let c=0;c<nC;c++){const v=rows[r][c];a[r*nC+c]=(v==null||!isFinite(v))?NaN:v;}return a;}
 /* NA-aware 5-point smoother, n passes (smooth.R: interior /5, edges /4, corners /3 == mean of valid stencil members) */
 function smooth(a,nR,nC,n){let x=a,y=grid(nR,nC);for(let k=0;k<n;k++){for(let r=0;r<nR;r++)for(let c=0;c<nC;c++){const i=r*nC+c,v=x[i];if(v!==v){y[i]=NaN;continue;}let s=v,m=1,w;
    if(r>0&&(w=x[i-nC])===w){s+=w;m++;}if(r<nR-1&&(w=x[i+nC])===w){s+=w;m++;}if(c>0&&(w=x[i-1])===w){s+=w;m++;}if(c<nC-1&&(w=x[i+1])===w){s+=w;m++;}y[i]=s/m;}const t=x===a?grid(nR,nC):x;x=y;y=t;}return x===a?Float64Array.from(a):x;}
 /* first derivative along columns (dir 1) or rows (dir 0), per index step h (finite_diff.R; one-sided at edges and beside gaps) */
 function d1(a,nR,nC,dir,h){const o=grid(nR,nC,NaN),N=dir?nC:nR,st=dir?1:nC;for(let r=0;r<nR;r++)for(let c=0;c<nC;c++){const i=r*nC+c,k=dir?c:r,v=a[i];if(v!==v)continue;
   const p=k>0?a[i-st]:NaN,q=k<N-1?a[i+st]:NaN;if(p===p&&q===q)o[i]=(q-p)/(2*h);else if(q===q)o[i]=(q-v)/h;else if(p===p)o[i]=(v-p)/h;}return o;}
 /* second derivative (finite_diff2: centred, shifted 3-point stencil at edges/gaps) */
 function d2(a,nR,nC,dir,h){const o=grid(nR,nC,NaN),N=dir?nC:nR,st=dir?1:nC,ok=(k,j)=>k>=0&&k<N&&a[j]===a[j];for(let r=0;r<nR;r++)for(let c=0;c<nC;c++){const i=r*nC+c,k=dir?c:r;if(a[i]!==a[i])continue;
   if(ok(k-1,i-st)&&ok(k+1,i+st))o[i]=(a[i-st]-2*a[i]+a[i+st])/(h*h);else if(ok(k+1,i+st)&&ok(k+2,i+2*st))o[i]=(a[i]-2*a[i+st]+a[i+2*st])/(h*h);else if(ok(k-1,i-st)&&ok(k-2,i-2*st))o[i]=(a[i-2*st]-2*a[i-st]+a[i])/(h*h);}return o;}
 /* Catmull-Rom upsampling by integer factor f (NA-aware: gaps are filled for the stencil only, then re-masked) */
 function upsample(a,nR,nC,f){if(f<=1)return{a:Float64Array.from(a),nR,nC};const fill=Float64Array.from(a);
  for(let it=0;it<nR+nC;it++){let miss=0;const nx=Float64Array.from(fill);for(let r=0;r<nR;r++)for(let c=0;c<nC;c++){const i=r*nC+c;if(fill[i]===fill[i])continue;let s=0,m=0;for(const[dr,dc]of[[1,0],[-1,0],[0,1],[0,-1]]){const rr=r+dr,cc=c+dc;if(rr<0||cc<0||rr>=nR||cc>=nC)continue;const w=fill[rr*nC+cc];if(w===w){s+=w;m++;}}if(m)nx[i]=s/m;else miss++;}fill.set(nx);if(!miss)break;}
  const R=(nR-1)*f+1,Cn=(nC-1)*f+1,o=grid(R,Cn),cr=(p0,p1,p2,p3,t)=>p1+0.5*t*(p2-p0+t*(2*p0-5*p1+4*p2-p3+t*(3*(p1-p2)+p3-p0))),at=(r,c)=>fill[Math.min(nR-1,Math.max(0,r))*nC+Math.min(nC-1,Math.max(0,c))];
  for(let i=0;i<R;i++){const fr=i/f,r1=Math.min(nR-2,Math.floor(fr)),ty=fr-r1;for(let j=0;j<Cn;j++){const fc=j/f,c1=Math.min(nC-2,Math.floor(fc)),tx=fc-c1;
    /* masked if any native support corner is missing */
    const m0=a[r1*nC+c1],m1=a[r1*nC+c1+1],m2=a[(r1+1)*nC+c1],m3=a[(r1+1)*nC+c1+1];
    if((tx<0.999&&ty<0.999&&m0!==m0)||(tx>0.001&&ty<0.999&&m1!==m1)||(tx<0.999&&ty>0.001&&m2!==m2)||(tx>0.001&&ty>0.001&&m3!==m3)){o[i*Cn+j]=NaN;continue;}
    const row=k=>cr(at(k,c1-1),at(k,c1),at(k,c1+1),at(k,c1+2),tx);o[i*Cn+j]=cr(row(r1-1),row(r1),row(r1+1),row(r1+2),ty);}}
  return{a:o,nR:R,nC:Cn};}
 /* ---------- marching squares: level-0 contours of F, joined into polylines in (row,col) index space ---------- */
 function contour0(F,nR,nC){const segs=[],ek=new Map(),add=(k,s)=>{let l=ek.get(k);if(!l)ek.set(k,l=[]);l.push(s);};
  const P=(r,c,r2,c2)=>{const a=F[r*nC+c],b=F[r2*nC+c2],t=a/(a-b);return[r+(r2-r)*t,c+(c2-c)*t];},pos=v=>v>0;
  for(let r=0;r<nR-1;r++)for(let c=0;c<nC-1;c++){const A=F[r*nC+c],B=F[r*nC+c+1],Cc=F[(r+1)*nC+c+1],Dd=F[(r+1)*nC+c];if(A!==A||B!==B||Cc!==Cc||Dd!==Dd)continue;
   const code=(pos(A)?8:0)|(pos(B)?4:0)|(pos(Cc)?2:0)|(pos(Dd)?1:0);if(code===0||code===15)continue;
   const eT=[2*(r*nC+c),()=>P(r,c,r,c+1)],eR=[2*(r*nC+c+1)+1,()=>P(r,c+1,r+1,c+1)],eB=[2*((r+1)*nC+c),()=>P(r+1,c,r+1,c+1)],eL=[2*(r*nC+c)+1,()=>P(r,c,r+1,c)];
   let pairs;switch(code){case 1:case 14:pairs=[[eL,eB]];break;case 2:case 13:pairs=[[eB,eR]];break;case 3:case 12:pairs=[[eL,eR]];break;case 4:case 11:pairs=[[eT,eR]];break;case 6:case 9:pairs=[[eT,eB]];break;case 7:case 8:pairs=[[eT,eL]];break;
    case 5:case 10:{const ctr=(A+B+Cc+Dd)/4>0;pairs=(code===5)===ctr?[[eT,eL],[eB,eR]]:[[eT,eR],[eL,eB]];break;}}
   for(const[e1,e2]of pairs){const s={k1:e1[0],k2:e2[0],p1:e1[1](),p2:e2[1](),used:false};segs.push(s);add(s.k1,s);add(s.k2,s);}}
  const lines=[];for(const s0 of segs){if(s0.used)continue;s0.used=true;const pts=[s0.p1,s0.p2];let tail=s0.k2,head=s0.k1;
   const grow=(key,front)=>{for(;;){const l=ek.get(key)||[],s=l.find(x=>!x.used);if(!s)return key;s.used=true;const nk=s.k1===key?s.k2:s.k1,np=s.k1===key?s.p2:s.p1;if(front)pts.unshift(np);else pts.push(np);key=nk;}};
   tail=grow(tail,false);if(tail!==head)grow(head,true);else pts.push(pts[0].slice());lines.push(pts);}return lines;}
 function bil(F,nR,nC,r,c){if(r<0||c<0||r>nR-1||c>nC-1)return NaN;const r0=Math.min(nR-2,Math.floor(r)),c0=Math.min(nC-2,Math.floor(c)),ty=r-r0,tx=c-c0,a=F[r0*nC+c0],b=F[r0*nC+c0+1],d=F[(r0+1)*nC+c0],e=F[(r0+1)*nC+c0+1];
  return(a*(1-tx)+b*tx)*(1-ty)+(d*(1-tx)+e*tx)*ty;}
 function gcd(lon1,lat1,lon2,lat2){const a=Math.sin((lat2-lat1)*D2R/2)**2+Math.cos(lat1*D2R)*Math.cos(lat2*D2R)*Math.sin((lon2-lon1)*D2R/2)**2;return 2*RE*Math.asin(Math.sqrt(Math.min(1,a)))/1000;}
 /* ---------- default, scale-aware parameters ----------
    native grid step st (deg) -> analysis spacing dA, smoothing sigma, thresholds.
    Values for st=0.75 are the published ones; coarse-grid values come from the calibration in docs/fronts-ofd2.md */
 const CAL=[ /* st, sigma(deg), K1 (K/m^2), K2 (K/m) */ [0.75,1.34,-1.5e-11,7.3e-6],[2.25,1.6,-1.3e-11,6.2e-6],[3.75,1.6,-9e-12,6.2e-6],[6.75,1.2,-1e-12,5.6e-6],[12,1.4,-4e-14,3.3e-6]];
 function params(st,o){o=o||{};let i=0;while(i<CAL.length-2&&st>CAL[i+1][0])i++;const a=CAL[i],b=CAL[i+1],t=Math.max(0,Math.min(1,Math.log(st/a[0])/Math.log(b[0]/a[0]))),L=(x,y)=>Math.exp(Math.log(Math.abs(x))*(1-t)+Math.log(Math.abs(y))*t)*Math.sign(x);
  const f=Math.max(1,Math.min(8,Math.round(st/0.75))),sens=o.sens||1;
  return Object.assign({st,f,dA:st/f,sigma:L(a[1],b[1]),K1:L(a[2],b[2])*sens,K2:L(a[3],b[3])*Math.sqrt(sens),minLen:250,joinKm:170,clsThr:1.5,clsWin:400,minSeg:300,ds:35,occl:true},o.over||{});}
 /* ---------- one analysis time ---------- */
 function analyse(inp,prm){
  const lat=inp.lat,lon=inp.lon,nR0=lat.length,nC0=lon.length,lev=inp.lev||850,f=prm.f,lab=!!prm.lab;
  /* 1) theta_w on the native grid, masked below ground */
  const TW=grid(nR0,nC0,NaN),noRH=!inp.RH||!inp.RH.some(row=>row.some(v=>v!=null));let nBelow=0;for(let r=0;r<nR0;r++)for(let c=0;c<nC0;c++){const t=inp.T[r][c],h=noRH?70:inp.RH[r][c]; /* no humidity field at all: theta_w at a fixed 70 % */if(t==null||h==null)continue;
   if(inp.P&&inp.Z){const p=inp.P[r][c],z=inp.Z[r][c];if(p!=null&&z!=null&&psfc(p,z)<lev+15){nBelow++;continue;}}TW[r*nC0+c]=thetaW(t+273.15,h,lev);}
  /* 2) resample onto the analysis grid, 3) scale-aware smoothing (5-point passes ~ Gaussian sigma = dA*sqrt(0.4 n)) */
  const up=upsample(TW,nR0,nC0,f),nR=up.nR,nC=up.nC,dA=prm.dA,nsm=Math.max(0,Math.round(prm.sigma*prm.sigma/(0.4*dA*dA)));
  const la=i=>lat[0]+(lat[nR0-1]-lat[0])*i/(nR-1),lo=j=>lon[0]+(lon[nC0-1]-lon[0])*j/(nC-1),dLat=(lat[nR0-1]-lat[0])/(nR-1),dLon=(lon[nC0-1]-lon[0])/(nC-1);
  const tw=smooth(up.a,nR,nC,nsm),uv=k=>{if(!inp[k])return null;const g=upsample(fromRows(inp[k]),nR0,nC0,f);return smooth(g.a,nR,nC,nsm);},U=uv("U"),V=uv("V");
  /* 4) derivatives in physical distance: per-degree metres, divided along each axis */
  const mx=new Float64Array(nR);for(let i=0;i<nR;i++)mx[i]=RE*Math.cos(la(i)*D2R)*D2R;const my=RE*D2R;
  const sx=(a)=>{const o=d1(a,nR,nC,1,dLon);for(let i=0;i<nR;i++)for(let j=0;j<nC;j++)o[i*nC+j]/=mx[i];return o;},sy=a=>{const o=d1(a,nR,nC,0,dLat);for(let k=0;k<o.length;k++)o[k]/=my;return o;};
  const tx=sx(tw),ty=sy(tw),N=nR*nC,G=grid(nR,nC,NaN);for(let k=0;k<N;k++){const g=Math.hypot(tx[k],ty[k]);G[k]=g>0?g:NaN;}
  const gx=sx(G),gy=sy(G),TFP=grid(nR,nC,NaN),ABZ=grid(nR,nC,NaN),FS=grid(nR,nC,NaN),gxx=d2(G,nR,nC,1,dLon),gyy=d2(G,nR,nC,0,dLat),TFL=grid(nR,nC,NaN);
  for(let i=0;i<nR;i++)for(let j=0;j<nC;j++){const k=i*nC+j,g=G[k],gg=Math.hypot(gx[k],gy[k]);TFP[k]=(tx[k]*gx[k]+ty[k]*gy[k])/g;TFL[k]=gxx[k]/(mx[i]*mx[i])+gyy[k]/(my*my);
   ABZ[k]=gg>0?g+Math.SQRT1_2*mx[i]*gg:NaN;if(U&&V&&gg>0)FS[k]=(U[k]*gx[k]+V[k]*gy[k])/gg;}
  /* 5) contour-then-mask (extract_fronts.R) */
  const cont=contour0(TFL,nR,nC),cands=[],rej=[];
  for(const L of cont){const P=L.map(q=>({r:q[0],c:q[1],lon:lo(q[1]),lat:la(q[0])}));for(const q of P){q.tfp=bil(TFP,nR,nC,q.r,q.c);q.abz=bil(ABZ,nR,nC,q.r,q.c);q.fs=bil(FS,nR,nC,q.r,q.c);}
   const m=[];for(let i=0;i<P.length;i++)if(P[i].tfp<prm.K1&&P[i].abz>prm.K2)m.push(i);if(!m.length)continue;
   let alpha=m[0],app=false;const store=(a,b)=>{const seg=P.slice(a,b+1);if(app&&cands.length)cands[cands.length-1].pts.push(...seg);else cands.push({pts:seg});};
   for(let i=0;i<m.length-1;i++)if(m[i]+1<m[i+1]){store(alpha,m[i]);let near=true;const q0=P[m[i]];for(let k=m[i]+1;k<=m[i+1];k++)if(gcd(q0.lon,q0.lat,P[k].lon,P[k].lat)>prm.joinKm){near=false;break;}
     if(near){app=true;alpha=m[i]+1;}else{app=false;alpha=m[i+1];}}
   store(alpha,m[m.length-1]);}
  const raw=[];for(const F of cands){let len=0;for(let i=1;i<F.pts.length;i++)len+=gcd(F.pts[i-1].lon,F.pts[i-1].lat,F.pts[i].lon,F.pts[i].lat);F.len=len;(len>=prm.minLen?raw:rej).push(F);}
  const A={nR,nC,la,lo,dA,nsm,tw,G,TFP,TFL,ABZ,FS,tx,ty,U,V,mx,my,nBelow};
  /* 6) geometry, classification, occlusion, confidence */
  const fronts=raw.map(F=>finish(F,A,inp,prm)).filter(Boolean);
  const out={fronts,prm,nsm,nBelow,nRaw:raw.length};if(lab)Object.assign(out,{A,TWraw:up.a,contours:cont.map(L=>L.map(q=>[lo(q[1]),la(q[0])])),raw,rej});return out;}
 /* resample a lon/lat polyline every ds km, then a constrained smoothing (shift capped, ends fixed) */
 function geom(pts,ds,maxShift){const P=[];for(const q of pts){const l=P[P.length-1];if(!l||gcd(l[0],l[1],q.lon,q.lat)>0.5)P.push([q.lon,q.lat]);}if(P.length<2)return null;
  const cum=[0];for(let i=1;i<P.length;i++)cum.push(cum[i-1]+gcd(P[i-1][0],P[i-1][1],P[i][0],P[i][1]));const L=cum[cum.length-1],n=Math.max(2,Math.round(L/ds)+1),out=[];let j=0;
  for(let k=0;k<n;k++){const s=L*k/(n-1);while(j<P.length-2&&cum[j+1]<s)j++;const t=(s-cum[j])/((cum[j+1]-cum[j])||1);out.push([P[j][0]+(P[j+1][0]-P[j][0])*t,P[j][1]+(P[j+1][1]-P[j][1])*t]);}
  const o0=out.map(p=>p.slice());for(let it=0;it<3;it++){const prev=out.map(p=>p.slice());for(let i=1;i<out.length-1;i++){let x=(prev[i-1][0]+2*prev[i][0]+prev[i+1][0])/4,y=(prev[i-1][1]+2*prev[i][1]+prev[i+1][1])/4;
    const d=gcd(o0[i][0],o0[i][1],x,y);if(d>maxShift){const k=maxShift/d;x=o0[i][0]+(x-o0[i][0])*k;y=o0[i][1]+(y-o0[i][1])*k;}out[i]=[x,y];}}
  return{pts:out,len:L};}
 function finish(F,A,inp,prm){const g=geom(F.pts,prm.ds,Math.max(15,0.3*A.dA*111));if(!g)return null;const{nR,nC}=A,rc=p=>[(p[1]-A.la(0))/(A.la(1)-A.la(0)),(p[0]-A.lo(0))/(A.lo(1)-A.lo(0))];
  const P=g.pts.map(p=>{const[r,c]=rc(p),x=bil(A.tx,nR,nC,r,c),y=bil(A.ty,nR,nC,r,c),m=Math.hypot(x,y)||1;return{p,r,c,nx:x/m,ny:y/m,fs:bil(A.FS,nR,nC,r,c),tfp:bil(A.TFP,nR,nC,r,c),abz:bil(A.ABZ,nR,nC,r,c),G:m};});
  /* along-front Gaussian average of the front speed (window clsWin km) */
  const n=P.length,ds=g.len/(n-1||1),sg=prm.clsWin/2/ds,S=P.map((q,i)=>{let s=0,w=0;for(let k=Math.max(0,i-Math.ceil(2*sg));k<=Math.min(n-1,i+Math.ceil(2*sg));k++){const v=P[k].fs;if(v!==v)continue;const ww=Math.exp(-0.5*((k-i)/(sg||1))**2);s+=v*ww;w+=ww;}return w?s/w:NaN;});
  let cls=S.map(s=>s!==s?"uncl":s>prm.clsThr?"warm":s<-prm.clsThr?"cold":"stat");cls=regular(cls,Math.max(1,Math.round(prm.minSeg/ds)));
  const L={pts:P.map((q,i)=>({p:q.p,nx:q.nx,ny:q.ny,fs:S[i],mx:-q.nx*Math.sign(S[i]||1),my:-q.ny*Math.sign(S[i]||1)})),cls,len:g.len,speed:S,rawPts:F.pts.map(q=>[q.lon,q.lat]),diag:P};
  if(prm.occl&&inp.lows&&inp.lows.length)occlude(L,A,inp,prm,ds);conf(L,A,inp,prm);
  if(!prm.lab)delete L.diag;const sp=S.filter(v=>v===v);L.kt=sp.length?Math.round(sp.reduce((a,b)=>a+Math.abs(b),0)/sp.length*1.944):null;return L;}
 /* merge runs shorter than m points into a neighbour (no flip-flopping) */
 function regular(cls,m){for(let pass=0;pass<6;pass++){const runs=[];let a=0;for(let i=1;i<=cls.length;i++)if(i===cls.length||cls[i]!==cls[a]){runs.push([a,i,cls[a]]);a=i;}if(runs.length<2)break;
   let ch=false;for(let k=0;k<runs.length;k++){const[s,e]=runs[k];if(e-s>=m)continue;const L=runs[k-1],R=runs[k+1];let t=null;if(L&&R&&L[2]===R[2])t=L[2];else if(L&&R)t=(L[1]-L[0])>=(R[1]-R[0])?L[2]:R[2];else t=(L||R)[2];
    if(runs.length===2&&e-s>=Math.min(m,cls.length/2))continue;for(let i=s;i<e;i++)cls[i]=t;ch=true;break;}if(!ch)break;}return cls;}
 /* occlusion (vertical structure + topology, never curvature): a front run that passes close to a cyclone centre and borders a
    TONGUE of warm air - warmer just across the front, colder again further on (the warm sector is cut off at 850 hPa) - with a
    matching warm ridge at 700 hPa where that level is available (the TROWAL). */
 function occlude(L,A,inp,prm,ds){const{nR,nC}=A,P=L.pts,n=P.length,d=Math.max(150,0.5*prm.st*111),at=(F,p)=>{const r=(p[1]-A.la(0))/(A.la(1)-A.la(0)),c=(p[0]-A.lo(0))/(A.lo(1)-A.lo(0));return bil(F,nR,nC,r,c);};
  const T7=A.T7||(inp.T7?(A.T7=smooth(upsample(fromRows(inp.T7),inp.lat.length,inp.lon.length,prm.f).a,nR,nC,A.nsm)):null);
  const mv=(q,s)=>[q.p[0]+q.nx*s/(111.2*Math.cos(q.p[1]*D2R)),q.p[1]+q.ny*s/111.2];
  const tongue=q=>{const t0=at(A.tw,q.p),tc=at(A.tw,mv(q,-d)),ws=[0.5,1,2].map(k=>at(A.tw,mv(q,k*d))),far=at(A.tw,mv(q,3*d));if([t0,tc,far,...ws].some(v=>v!==v))return false;
   const wm=Math.max(...ws);if(!(wm>t0&&t0-tc>0.5&&far<wm-1))return false;if(!T7)return true;const a=[0.5,1,2].map(k=>at(T7,mv(q,k*d))),f7=at(T7,mv(q,3*d));return a.every(v=>v===v)&&f7===f7&&Math.max(...a)-f7>0.5;};
  const dLow=P.map(q=>{let b=1e9;for(const w of inp.lows)b=Math.min(b,gcd(w.lon,w.lat,q.p[0],q.p[1]));return b;}),ok=P.map((q,i)=>dLow[i]<900&&tongue(q));
  for(let i=0;i<n;){if(!ok[i]){i++;continue;}let j=i;while(j+1<n&&(ok[j+1]||(j+2<n&&ok[j+2]&&dLow[j+1]<900)))j++;
   let close=false;for(let k=i;k<=j;k++)if(dLow[k]<500)close=true;if(close&&(j-i)*ds>=200){for(let k=i;k<=j;k++)L.cls[k]="occl";L.occl=true;}i=j+1;}}
 /* confidence 0..1: thermal strength + trough + cyclonic wind shift + cyclone nearby (never moves geometry) */
 function conf(L,A,inp,prm){const{nR,nC}=A,P=L.diag;let th=0,tr=0,sh=0,n=0;
  if(!A.LP&&inp.P){const pp=smooth(upsample(fromRows(inp.P),inp.lat.length,inp.lon.length,prm.f).a,nR,nC,A.nsm),dLat=A.la(1)-A.la(0),dLon=A.lo(1)-A.lo(0),a=d2(pp,nR,nC,1,dLon),b=d2(pp,nR,nC,0,dLat);A.LP=grid(nR,nC,NaN);for(let i=0;i<nR;i++)for(let j=0;j<nC;j++){const k=i*nC+j;A.LP[k]=a[k]/(A.mx[i]*A.mx[i])+b[k]/(A.my*A.my);}}
  if(!A.ZE&&A.U&&A.V){const vx=d1(A.V,nR,nC,1,A.lo(1)-A.lo(0)),uy=d1(A.U,nR,nC,0,A.la(1)-A.la(0));A.ZE=grid(nR,nC,NaN);for(let i=0;i<nR;i++)for(let j=0;j<nC;j++){const k=i*nC+j;A.ZE[k]=(vx[k]/A.mx[i]-uy[k]/A.my)*Math.sign(A.la(i)||1);}}
  for(const q of P){if(!(q.tfp===q.tfp&&q.abz===q.abz))continue;n++;th+=Math.min(1,0.5*(q.tfp/prm.K1)+0.5*(q.abz/prm.K2-1));if(A.LP&&bil(A.LP,nR,nC,q.r,q.c)>0)tr++;if(A.ZE&&bil(A.ZE,nR,nC,q.r,q.c)>0)sh++;}
  let cy=0;if(inp.lows)for(const w of inp.lows)for(const q of P)if(gcd(w.lon,w.lat,q.p[0],q.p[1])<1500){cy=1;break;}
  n=n||1;L.conf=Math.max(0,Math.min(1,0.4*Math.max(0,th/n)+0.2*tr/n+0.2*sh/n+0.2*cy));L.support={thermal:th/n,trough:tr/n,shear:sh/n,cyclone:cy};}
 /* ---------- temporal tracking over a sequence of frames (each frame: array of fronts) ---------- */
 function track(frames,dtH,opt){opt=opt||{};let nextId=1;const dt=dtH*3600,hash=(F,cell)=>{const m=new Map();F.forEach((L,fi)=>L.pts.forEach(q=>{const k=Math.floor(q.p[0]/cell)+","+Math.floor(q.p[1]/cell);let a=m.get(k);if(!a)m.set(k,a=[]);a.push([fi,q.p]);}));return m;},
  near=(m,p,cell,R)=>{const cx=Math.floor(p[0]/cell),cy=Math.floor(p[1]/cell),w=Math.ceil(R/(111*cell*Math.max(0.2,Math.cos(p[1]*D2R)))),res=new Map();for(let i=-w;i<=w;i++)for(let j=-w;j<=w;j++){const a=m.get((cx+i)+","+(cy+j));if(a)for(const[fi,pp]of a){const d=gcd(p[0],p[1],pp[0],pp[1]);if(d<R&&(!res.has(fi)||res.get(fi)>d))res.set(fi,d);}}return res;};
  let prev=null;for(let t=0;t<frames.length;t++){const cur=frames[t];if(!prev){for(const L of cur){L.id=nextId++;L.age=0;}prev=cur;continue;}
   /* predicted previous positions: moved along the normal by the front speed (80%) */
   const pred=prev.map(L=>({pts:L.pts.map(q=>{const s=(q.fs===q.fs?q.fs:0)*0.8*dt/1000,dx=-q.nx*s,dy=-q.ny*s;return{p:[q.p[0]+dx/(111.2*Math.cos(q.p[1]*D2R)),q.p[1]+dy/111.2]};})}));
   const R=Math.max(150,Math.min(400,120+30*dtH)),cell=2,H=hash(pred,cell),ov=cur.map(L=>{const cnt=new Map();for(const q of L.pts)for(const[fi]of near(H,q.p,cell,R))cnt.set(fi,(cnt.get(fi)||0)+1);return cnt;});
   const claims=new Map();cur.forEach((L,ci)=>{let best=-1,bn=0;for(const[fi,c]of ov[ci])if(c>bn){bn=c;best=fi;}const frac=bn/L.pts.length;if(best>=0&&frac>=0.3){const a=claims.get(best)||[];a.push([ci,bn]);claims.set(best,a);}});
   for(const L of cur)L.id=null;for(const[fi,a]of claims){a.sort((x,y)=>y[1]-x[1]);const P=prev[fi];cur[a[0][0]].id=P.id;cur[a[0][0]].age=(P.age||0)+1;for(let k=1;k<a.length;k++){const L=cur[a[k][0]];L.id=nextId++;L.age=0;L.splitFrom=P.id;}}
   cur.forEach((L,ci)=>{if(L.id!=null){const m=[];for(const[fi,c]of ov[ci])if(prev[fi].id!==L.id&&c/L.pts.length>=0.25)m.push(prev[fi].id);if(m.length)L.mergedFrom=m;return;}L.id=nextId++;L.age=0;});prev=cur;}
  /* temporal class regularisation: average along-front speed with the same track at t-1 and t+1 */
  const byT=frames.map(F=>{const m=new Map();for(const L of F)m.set(L.id,L);return m;});
  for(let t=0;t<frames.length;t++)for(const L of frames[t]){const nb=[t-1,t+1].map(k=>byT[k]&&byT[k].get(L.id)).filter(Boolean);L.persist=nb.length;if(!nb.length)continue;
   const S2=L.pts.map(q=>{let s=q.fs===q.fs?2*q.fs:0,w=q.fs===q.fs?2:0;for(const M of nb){let bd=1e9,bv=NaN;for(const r of M.pts){const d=Math.abs(r.p[0]-q.p[0])*Math.cos(q.p[1]*D2R)+Math.abs(r.p[1]-q.p[1]);if(d<bd){bd=d;bv=r.fs;}}if(bd<4&&bv===bv){s+=bv;w++;}}return w?s/w:NaN;});
   L.tSpeed=S2;}
  /* hysteresis along each track: a point keeps the type it had one step earlier (same id, predicted position) unless the
     speed clearly says otherwise (enter at +-thr, leave below +-thr/2) -> no flip-flopping between frames */
  for(let t=0;t<frames.length;t++)for(const L of frames[t]){const S=L.tSpeed||L.pts.map(q=>q.fs),P=t?byT[t-1].get(L.id):null,keepOccl=L.cls.map(c=>c==="occl"),ds=L.len/(L.pts.length-1||1),thr=opt.clsThr;
   let cls=S.map((s,i)=>{if(s!==s)return"uncl";let c=s>thr?"warm":s<-thr?"cold":"stat";if(P){const q=L.pts[i];let bd=1e9,pc=null;for(let j=0;j<P.pts.length;j++){const r=P.pts[j],d=Math.abs(r.p[0]-q.p[0])*Math.cos(q.p[1]*D2R)+Math.abs(r.p[1]-q.p[1]);if(d<bd){bd=d;pc=P.cls[j];}}
     if(bd<5&&pc&&pc!=="occl"&&pc!=="uncl"){if(pc==="warm"&&s>thr/2)c="warm";else if(pc==="cold"&&s<-thr/2)c="cold";else if(pc==="stat"&&Math.abs(s)<thr*1.5)c="stat";}}return c;});
   cls=regular(cls,Math.max(1,Math.round(opt.minSeg/ds)));L.cls=cls.map((c,i)=>keepOccl[i]?"occl":c);L.pts.forEach((q,i)=>{const s=S[i];if(s===s){q.fs=s;q.mx=-q.nx*Math.sign(s||1);q.my=-q.ny*Math.sign(s||1);}});}
  /* flicker filter: short fronts seen in one frame only are dropped */
  if(frames.length>2&&dtH<=6)for(let t=0;t<frames.length;t++)frames[t]=frames[t].filter(L=>!(L.persist===0&&L.len<600));
  return frames;}
 return{thetaW,psfc,analyse,track,params,CAL,smooth,upsample,contour0,gcd,regular,fromRows};
})();
if(typeof module!=="undefined")module.exports=OFD;
