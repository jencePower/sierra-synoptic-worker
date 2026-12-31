/* Sierra Hotel - combined evidence engine, experimental (FUSION-0.1, V38). Reads finished lines and fields; changes no other product.
   Pool       lines of the unchanged detector on theta_w at 850, 925, 700 hPa, 1 km above ground and 2 m, plus lines of highest vorticity at 925 hPa (850 hPa
              over high ground). Each line is a candidate, wherever it comes from.
   Evidence   per point, every 50 km: values within 150 km across the line, averaged 300 km along it. Groups: thermal, vertical, vorticity and trough,
              deformation, convergence and ascent, time, cyclone. A regional additive model (fusion_model.json) turns each value into plus or minus points,
              fitted jointly, so that diagnostics that say the same thing share their weight. Ground height counts in N America only, as one
              weight among many; it never rejects anything by itself. The sum is the decision; every part can be shown.
   Selection  the best candidate wins where several run along the same boundary; accepted parts grow along their own line down to a second threshold.
   Consolidation  two accepted parts are connected only where the way between them carries front evidence of its own. */
const V=require('./vertical.js'),OC=require('./occlude.js'),SY=require('./systems.js'),D2=Math.PI/180,{km,kmv}=SY;
const FN=['Gthw925','Gthw850','Gthw700','tfp','abz','zeta925','zeta700','zeta10','lapp','def925','fgthw925','fgthw850','conv925','conv10','up850','up700'];   /* fields of one step */
const FEAT=[['Gthw925','thermal'],['Gthw850','thermal'],['Gthw700','thermal'],['tfp','thermal'],['abz','thermal'],['con925','thermal'],['con850','thermal'],
  ['nlev','vertical'],['n925','vertical'],['n850','vertical'],['n700','vertical'],['nagl','vertical'],
  ['zeta925','vorticity'],['zeta700','vorticity'],['zeta10','vorticity'],['lapp','vorticity'],['dvort','vorticity'],
  ['def925','deformation'],['fgthw925','deformation'],['fgthw850','deformation'],['conv925','convergence'],['conv10','convergence'],['up850','convergence'],['up700','convergence'],
  ['shift10','time'],['dthw','time'],['pers','time'],['persmin','time'],['dlow','cyclone'],['circ','cyclone'],['F925','thermal x vorticity'],['oro','ground']];
const TYF=['wn925','wn850','trend925','trend850','disp','con850','con925','rid925','rid850','rid700','occ','tilt','zeta925','lowE','lowN','dlow','up700','def925'];
const SRC=['850','925','700','agl','s2','vort'];
/* ---- one step: fields on the 0.5 deg grid, all smoothed alike (gaussian, 1.2 cells) */
function step(M,L,a,meta){const F=L.fields,{nR,nC,lat,lon}=M.LV,N=nR*nC,g=f=>OC.gauss(f,nR,nC,1.2),dyy=(lat[1]-lat[0])*111200,mk=()=>new Float64Array(N).fill(NaN),each=fn=>{const z=mk();for(let k=0;k<N;k++)z[k]=fn(k);return z;};
  const dx=(f,k)=>{const r=(k/nC)|0,c=k%nC;return c<1||c>nC-2?NaN:(f[k+1]-f[k-1])/(2*(lon[1]-lon[0])*111200*Math.cos(lat[r]*D2));},dy=(f,k)=>{const r=(k/nC)|0;return r<1||r>nR-2?NaN:(f[k+nC]-f[k-nC])/(2*dyy);},flat=m=>{const z=mk();for(let r=0;r<nR;r++)for(let c=0;c<nC;c++){const v=m[r][c];if(v!=null)z[r*nC+c]=v;}return z;},low=(f,p)=>each(k=>F.sp[k]>=p?f[k]:NaN);
  const W={925:g(M.LV.W[925]),850:g(M.LV.W[850]),700:g(M.LV.W[700])},U={925:g(low(F.u925,94000)),850:g(flat(a.U)),700:g(low(F.u700,71500)),10:g(F['10u'])},Y={925:g(low(F.v925,94000)),850:g(flat(a.V)),700:g(low(F.v700,71500)),10:g(F['10v'])},o={},K8=M.D[850].A;
  for(const k of[925,850,700])o['Gthw'+k]=each(i=>Math.hypot(dx(W[k],i),dy(W[k],i))*1e5);o.tfp=each(i=>-K8.TFP[i]*1e10);o.abz=each(i=>K8.ABZ[i]*1e5);
  for(const k of[925,700,10])o['zeta'+k]=each(i=>(dx(Y[k],i)-dy(U[k],i))*1e5);for(const k of[925,10])o['conv'+k]=each(i=>-(dx(U[k],i)+dy(Y[k],i))*1e5);o.def925=each(i=>Math.hypot(dx(U[925],i)-dy(Y[925],i),dx(Y[925],i)+dy(U[925],i))*1e5);
  for(const k of[925,850])o['fgthw'+k]=each(i=>{const x=dx(W[k],i),y=dy(W[k],i),m=Math.hypot(x,y);return m<1e-9?0:-(x*x*dx(U[k],i)+y*y*dy(Y[k],i)+x*y*(dx(Y[k],i)+dy(U[k],i)))/m*1e5*10800;});
  o.up850=g(each(k=>-F.w850[k]));o.up700=g(each(k=>-F.w700[k]));o.lapp=g(each(k=>M.X.LAPP[k]*1e10));
  const z85=each(i=>(dx(Y[850],i)-dy(U[850],i))*1e5),vz=each(i=>o.zeta925[i]===o.zeta925[i]?o.zeta925[i]:z85[i]);   /* 850 hPa where 925 lies below ground */
  const LN={};for(const s of['850','925','700','agl','s2'])LN[s]=M.D[s].fronts.map(f=>f.pts.map(q=>q.p));LN.vort=OC.ridges(M.LV,vz,{s:.8,min:1e-9,len:200});
  const lw=SY.lows(M,F.msl);
  return{H:Object.assign({nR,nC,lat:[...lat],lon:[...lon]},meta),F:Object.assign(Object.fromEntries(FN.map(n=>[n,o[n]])),{w925:W[925],w850:W[850],w700:W[700],u10:U[10],v10:Y[10],u925:U[925],v925:Y[925],u850:U[850],v850:Y[850],u700:U[700],v700:Y[700],msl:Float64Array.from(F.msl),oro:each(k=>a.OROG[k]||0),z925:M.X.ZETA[925],z850:M.X.ZETA[850],z700:M.X.ZETA[700],LAPP:M.X.LAPP,tw925:M.D[925].A.tw,tw850:M.D[850].A.tw,tw700:M.D[700].A.tw}),lines:LN,lows:lw.list.map(l=>({p:l.p,msl:l.msl}))};}
/* temporary file of a step: header, then float32 planes */
function pack(S){const names=Object.keys(S.F),H=Buffer.from(JSON.stringify({H:S.H,names,lines:S.lines,lows:S.lows})),n=Buffer.alloc(4);n.writeUInt32LE(H.length);return Buffer.concat([n,H,...names.map(k=>{const f=Float32Array.from(S.F[k],v=>v==null?NaN:v);return Buffer.from(f.buffer);})]);}
function unpack(b){const n=b.readUInt32LE(0),J=JSON.parse(b.subarray(4,4+n)),N=J.H.nR*J.H.nC,F={};let o=4+n;for(const k of J.names){const f=new Float32Array(N);Buffer.from(f.buffer).set(b.subarray(o,o+4*N));F[k]=Float64Array.from(f);o+=4*N;}if(o!==b.length)throw new Error('size of a fusion file');return{H:J.H,F,lines:J.lines,lows:J.lows};}
const wrap=S=>{const LV={nR:S.H.nR,nC:S.H.nC,lat:S.H.lat,lon:S.H.lon};return{at:V.smp(LV),D:{925:{A:{tw:S.F.tw925}},850:{A:{tw:S.F.tw850}},700:{A:{tw:S.F.tw700}}},X:{ZETA:{925:S.F.z925,850:S.F.z850,700:S.F.z700},LAPP:S.F.LAPP},LV};};
/* fast nearest point: buckets of 2 deg */
function index(L){const B=new Map();L.forEach((l,i)=>l.forEach((q,n)=>{const p=q.p||q,k=Math.floor(p[0]/3)+','+Math.floor(p[1]/2);if(!B.has(k))B.set(k,[]);B.get(k).push({p,i,n,q});}));return(p,max)=>{const mx=max/(111.2*Math.max(.15,Math.cos(p[1]*D2)))/3,my=max/111.2/2;let b=null,m=max;for(let x=Math.floor(p[0]/3-mx);x<=Math.floor(p[0]/3+mx);x++)for(let y=Math.floor(p[1]/2-my);y<=Math.floor(p[1]/2+my);y++)for(const q of B.get(x+','+y)||[]){const d=km(q.p,p);if(d<m){m=d;b=q;}}return b?{d:m,...b}:null;};}
const RS=P=>OC.resample(P,50),RSN=P=>P.map((p,i)=>{const v=kmv(P[Math.max(0,i-1)],P[Math.min(P.length-1,i+1)]),h=Math.hypot(...v)||1;return{p,nx:-v[1]/h,ny:v[0]/h};});
/* ---- candidates with raw evidence. prev, next: the same for 3 h before and after, null at the ends of a run */
function candidates(S,prev,next,ok){const M=wrap(S),at=M.at,sg=[-150,-100,-50,0,50,100,150],C=[],R={},IX={};for(const s of SRC){R[s]=S.lines[s].filter(l=>l.length>1).map(RS).filter(l=>l.length>=4);IX[s]=index(R[s]);}
  const nb=[prev,next].map(x=>x&&{S:x,at:V.smp({nR:x.H.nR,nC:x.H.nC,lat:x.H.lat,lon:x.H.lon}),ix:index(SRC.filter(s=>s!=='s2').flatMap(s=>x.lines[s].filter(l=>l.length>1).map(RS)))}),ends=[nb[0]||{S,at,ix:null},nb[1]||{S,at,ix:null}],span=(nb[0]?3:0)+(nb[1]?3:0);
  const lw=(p)=>{let b=null,m=1500;for(const l of S.lows){const d=km(l.p,p);if(d<m){m=d;b=l;}}return[m,b];};
  const one=(s,li,L)=>{const pts=L.map(q=>{const P=sg.map(t=>V.shift(q.p,q.nx,q.ny,t)),mx=f=>{let m=-1e9;for(const p of P){const v=at(f,p);if(v>m)m=v;}return m>-1e8?m:NaN;},x={};for(const n of FN)x[n]=mx(S.F[n]);const X={p:q.p,nx:q.nx,ny:q.ny};
      const c=k=>{const f=S.F['w'+k],a=at(f,V.shift(q.p,q.nx,q.ny,250)),b=at(f,V.shift(q.p,q.nx,q.ny,-250));return a-b;},c8=c(850),c9=c(925);x.con850=Math.abs(c8);x.con925=Math.abs(c9);
      /* vertical: which other levels have a line of similar direction within 200 km */let nl=0;for(const k of['925','850','700','agl']){const h=k===s?{d:0,q}:IX[k](q.p,200),y=h&&Math.abs(h.q.nx*q.nx+h.q.ny*q.ny)>.64?1:0;x['n'+k]=y;nl+=y;}x.nlev=nl;const v=s==='vort'?{d:0}:IX.vort(q.p,300);x.dvort=v?v.d:300;
      const u0=ends[0],u1=ends[1],mv=[];if(span){x.shift10=-1;x.dthw=-1;for(const p of P){const a=Math.hypot(u1.at(u1.S.F.u10,p)-u0.at(u0.S.F.u10,p),u1.at(u1.S.F.v10,p)-u0.at(u0.S.F.v10,p))*6/span,b=Math.abs(u1.at(u1.S.F.w925,p)-u0.at(u0.S.F.w925,p))*6/span;if(a>x.shift10)x.shift10=a;if(b>x.dthw)x.dthw=b;}if(x.shift10<0)x.shift10=NaN;if(x.dthw<0)x.dthw=NaN;}else x.shift10=x.dthw=NaN;
      const ps=nb.map(b=>{if(!b)return null;const h=b.ix(q.p,300);return h?{d:h.d,s:kmv(q.p,h.p)[0]*q.nx+kmv(q.p,h.p)[1]*q.ny}:{d:300,s:NaN};}),pd=ps.filter(Boolean).map(z=>z.d);x.pers=pd.length?pd.reduce((a,b)=>a+b,0)/pd.length:NaN;x.persmin=pd.length?Math.max(...pd):NaN;
      const[dl,lo]=lw(q.p);x.dlow=dl;let u=at(S.F.u925,q.p),w=at(S.F.v925,q.p);if(u!==u){u=at(S.F.u850,q.p);w=at(S.F.v850,q.p);}const r=lo?kmv(lo.p,q.p):[0,1],h=Math.hypot(...r)||1;x.circ=lo?(-r[1]*u+r[0]*w)/h:0;x.F925=Math.max(0,x.zeta925)*x.Gthw925;x.oro=at(S.F.oro,q.p);
      X.x=FEAT.map(([n])=>x[n]);
      /* type evidence, signed along the thermal normal (toward the warmer air) */const sn=(c8===c8?c8:c9)>=0?1:-1,wn=k=>sn*(at(S.F['u'+k],q.p)*q.nx+at(S.F['v'+k],q.p)*q.ny),tr=k=>span?(u1.at(u1.S.F['w'+k],q.p)-u0.at(u0.S.F['w'+k],q.p))*6/span:NaN,sd=ps[0]&&ps[1]&&ps[0].s===ps[0].s&&ps[1].s===ps[1].s?sn*(ps[1].s-ps[0].s)/6:NaN,e=SY.evidence(M,q.p,q.nx,q.ny),i9=IX['925'](q.p,300),i7=IX['700'](q.p,300),sh=z=>{const m=kmv(q.p,z.p);return sn*(m[0]*q.nx+m[1]*q.ny);};
      X.y=[wn(925),wn(850),tr(925),tr(850),sd,Math.abs(c8),Math.abs(c9),e.rid925,e.rid850,e.rid700,SY.logit(e),i9&&i7?sh(i7)-sh(i9):NaN,x.zeta925,lo?r[0]/h:0,lo?r[1]/h:0,dl,x.up700,x.def925];X.sn=sn;return X;});
    /* mean over 300 km along the line */const n=pts.length,nf=FEAT.length;for(let f=0;f<nf;f++){let s=0,c=0;const v=pts.map(q=>q.x[f]);pts.forEach((q,i)=>{s=0;c=0;for(let j=Math.max(0,i-3);j<=Math.min(n-1,i+3);j++)if(v[j]===v[j]){s+=v[j];c++;}(q.m=q.m||[])[f]=c?s/c:NaN;});}
    const ny=TYF.length;for(let f=0;f<ny;f++){const v=pts.map(q=>q.y[f]);pts.forEach((q,i)=>{let s=0,c=0;for(let j=Math.max(0,i-3);j<=Math.min(n-1,i+3);j++)if(v[j]===v[j]){s+=v[j];c++;}(q.ym=q.ym||[])[f]=c?s/c:NaN;});}
    return{src:s,i:li,pts};};
  for(const s of SRC)R[s].forEach((L,li)=>{if(!ok||L.some(q=>ok(q.p)))C.push(one(s,li,L));});C.eval=(s,P)=>one(s,-1,RSN(P));return C;}
/* ---- regional model */
const GRP=[...new Set(FEAT.map(f=>f[1]))],FI=new Map(FEAT.map(([n],i)=>[n,i])),YI=new Map(TYF.map((n,i)=>[n,i]));
const bend=(v,k,w)=>{if(!(v===v))return 0;if(v<=k[0])return w[0];const n=k.length;if(v>=k[n-1])return w[n-1];let i=1;while(k[i]<v)i++;return w[i-1]+(w[i]-w[i-1])*(v-k[i-1])/(k[i]-k[i-1]);};
/* points per group; W = [[model, share], ...]: over the Atlantic the NOAA and the DWD model fade into each other between 40 and 25 W */
function points(m,mods){const g=Object.fromEntries(GRP.map(x=>[x,0]));let b=0;for(const[M,s]of mods){b+=s*M.b;for(const n in M.f){const i=FI.get(n);g[FEAT[i][1]]+=s*bend(m[i],M.f[n].k,M.f[n].w);}}let z=b;for(const x in g)z+=g[x];return{z,b,g};}
function typeOf(ym,mods){const P={};for(const[M,s]of mods){const T=M.types,z=T.b.slice();for(const n in T.f){const v=ym[YI.get(n)];for(let q=0;q<z.length;q++)z[q]+=bend(v,T.f[n].k,T.f[n].w[q]);}const mx=Math.max(...z),e=z.map(x=>Math.exp(x-mx)),t=e.reduce((a,b)=>a+b,0);T.cl.forEach((c,q)=>P[c]=(P[c]||0)+s*e[q]/t);}return P;}
const models=(J,region)=>{const R=J.regions;return region==='NAM'?()=>[[R.nam,1]]:region==='WPC'?()=>[[R.nat,1]]:region==='EU'||region==='EAT'?()=>[[R.eu,1]]:p=>{const e=Math.max(0,Math.min(1,(p[0]+40)/15));return e<=0?[[R.nat,1]]:e>=1?[[R.eu,1]]:[[R.nat,1-e],[R.eu,e]];};};
const CDEF={R:200,minRun:3,minPts:4,gap:300,gapZ:-1.6,turn:45,sure:.5,open:-1.6};
const lenOf=P=>{let s=0;for(let i=1;i<P.length;i++)s+=km(P[i-1].p,P[i].p);return s;};
/* same boundary: near, similar direction, warm air on the same side (or hardly any contrast) */
const same=(a,b,d,R)=>{if(d>=R)return false;const c=(a.nx*b.nx+a.ny*b.ny)*a.sn*b.sn;return c>.5||d<60||Math.min(a.con,b.con)<1.5&&Math.abs(c)>.5;};
function decide(C,mod,o){o=Object.assign({},CDEF,o||{});const con=FI.get('con850'),A=[],prim=new Set();
  for(const c of C)for(const q of c.pts){const m=mod(q.p),r=points(q.m,m);q.z=r.z;q.g=r.g;q.b=r.b;q.con=q.m[con]===q.m[con]?q.m[con]:0;q.hi=m.reduce((s,[M,w])=>s+w*M.hi,0);q.lo=m.reduce((s,[M,w])=>s+w*M.lo,0);q.use=m.some(([M])=>M.src.includes(c.src));}
  /* accepted stretches of a line: at least 100 km above the first threshold, continued along the same line down to the second */
  for(const c of C){const P=c.pts,n=P.length;c.acc=[];for(let i=0;i<n;i++){if(!P[i].use||P[i].z<P[i].lo)continue;let e=i;while(e<n-1&&P[e+1].use&&P[e+1].z>=P[e+1].lo)e++;let run=0,mx=0;for(let k=i;k<=e;k++){run=P[k].z>=P[k].hi?run+1:0;mx=Math.max(mx,run);}if(mx>=o.minRun){const v=P.slice(i,e+1).map(q=>q.z).sort((a,b)=>a-b);A.push({c,a:i,e,score:v[v.length>>1]+(c.src==='vort'?3:0)});}i=e;}}
  A.sort((x,y)=>y.score-x.score);const out=[],grid=()=>index(out.map(l=>l.pts));let ix=grid();
  for(const s of A){const P=s.c.pts,near=k=>{const q=P[k];let b=null;for(let j=0;j<out.length;j++){const l=out[j];if(l.box&&(q.p[0]<l.box[0]||q.p[0]>l.box[1]||q.p[1]<l.box[2]||q.p[1]>l.box[3]))continue;for(let n=0;n<l.pts.length;n++){const w=l.pts[n];if(Math.abs(w.p[1]-q.p[1])>2)continue;const d=km(w.p,q.p);if(same(q,w,d,o.R)&&(!b||d<b.d))b={d,j,n};}}return b;},D=[];for(let k=s.a;k<=s.e;k++)D[k]=near(k);const add=[];
    for(let i=s.a;i<=s.e;i++){if(D[i])continue;let e=i;while(e<s.e&&!D[e+1])e++;if(e-i+1>=o.minPts)add.push([i,e]);i=e;}
    for(const[i,e]of add){const l={src:s.c.src,ci:C.indexOf(s.c),a:i,e,pts:P.slice(i,e+1).map(q=>Object.assign({src:s.c.src,o:'d'},q)),tail:[null,null]};
      /* the line itself ran on, beside an accepted one: follow it to the closest approach and note where it arrives */
      for(const side of[0,1]){let k=side?e:i,b=side?e<s.e:i>s.a;if(!b)continue;const T=[];let best=null;for(let t=0;t<8;t++){k+=side?1:-1;if(k<s.a||k>s.e||!D[k])break;if(best&&D[k].d>best.d+10)break;T.push(k);if(!best||D[k].d<best.d)best={...D[k],k,t:T.length};if(D[k].d<30)break;}if(best)l.tail[side]={j:best.j,n:best.n,d:Math.round(best.d),pts:T.slice(0,best.t).map(k=>Object.assign({src:s.c.src,o:'f'},P[k]))};}
      out.push(l);const X=l.pts.map(q=>q.p[0]),Y=l.pts.map(q=>q.p[1]),m=Math.cos(Math.max(...Y.map(Math.abs))*D2);l.box=[Math.min(...X)-1.9/m,Math.max(...X)+1.9/m,Math.min(...Y)-1.9,Math.max(...Y)+1.9];}}
  return{lines:out,opt:o};}
/* ---- consolidation. ev(points) gives the evidence of any path. Two ways, each with its proof. (Bridging a weak stretch of the same line was tried and dropped:
   only 35 % of such stretches lay within 250 km of an analysed front.)
   f  the line itself ran on beside an accepted one: it is followed to where the two meet
   c  two ends face each other and the direct way between them carries evidence of its own */
function consolidate(D,C,ev){const o=D.opt,L=D.lines.map((l,i)=>({id:i,pts:l.pts.slice(),n0:l.pts.length,l})),J=[],end=(l,s)=>l.pts[s?l.pts.length-1:0],dir=(l,s)=>{const P=l.pts,n=P.length,a=s?P[Math.max(0,n-4)]:P[Math.min(n-1,3)],b=s?P[n-1]:P[0],v=kmv(a.p,b.p),h=Math.hypot(...v)||1;return[v[0]/h,v[1]/h];};
  const own=L.map((_,i)=>i),find=i=>{while(own[i]!==i)i=own[i];return i;},grp=new Map(L.map(l=>[l.id,{pts:l.pts,ends:[[l.id,0],[l.id,1]],parts:[l.id]}]));
  /* chain two groups at given ends with a connecting path (may be empty) */
  const link=(i,si,j,sj,mid,kind,zz)=>{const a=find(i),b=find(j);if(a===b)return false;const A=grp.get(a),B=grp.get(b),ea=A.ends.findIndex(e=>e&&e[0]===i&&e[1]===si),eb=B.ends.findIndex(e=>e&&e[0]===j&&e[1]===sj);if(ea<0||eb<0)return false;let P=ea===1?A.pts:A.pts.slice().reverse(),Q=eb===0?B.pts:B.pts.slice().reverse();const ends=[A.ends[1-ea],B.ends[1-eb]];const flip=(p,r)=>r?p.map(q=>Object.assign({},q,{nx:-q.nx,ny:-q.ny,sn:-q.sn})):p;P=flip(P,ea===0);Q=flip(Q,eb===1);const G={pts:[...P,...mid,...Q],ends,parts:[...A.parts,...B.parts]};own[b]=a;grp.set(a,G);grp.delete(b);J.push({kind,a:i,b:j,km:Math.round(lenOf([P[P.length-1],...mid,Q[0]])),z:zz});return true;};
  const mz=P=>P.length?P.reduce((s,q)=>s+q.z,0)/P.length:null;
  D.lines.forEach((l,i)=>[0,1].forEach(s=>{const t=l.tail[s];if(!t)return;const T=D.lines[t.j],n=T.pts.length,atEnd=t.n<=3?0:t.n>=n-4?1:null,mid=s?t.pts:t.pts;if(atEnd!=null&&T.tail&&find(i)!==find(t.j)){const e=end(L[t.j],atEnd),u=dir(L[i],s),w=dir(L[t.j],atEnd);/* not a hairpin */if(u[0]*w[0]+u[1]*w[1]<.3&&link(i,s,t.j,atEnd,mid,'f',mz(mid)))return;}
    /* arrives in the middle of the other line: a junction, both keep their own identity */const g=grp.get(find(i)),k=g.ends.findIndex(e=>e&&e[0]===i&&e[1]===s);if(k<0)return;const touch=T.pts[t.n];const add=[...mid,Object.assign({},touch,{o:'t'})];if(k===1)g.pts=[...g.pts,...add];else g.pts=[...add.slice().reverse(),...g.pts];g.ends[k]=null;J.push({kind:'t',a:i,b:t.j,km:Math.round(lenOf(add)),z:mz(mid)});}));
  if(ev){const E=[];for(const g of grp.values())g.ends.forEach((e,k)=>{if(e)E.push([g,k,e]);});const T=[];for(let a=0;a<E.length;a++)for(let b=a+1;b<E.length;b++){const[ga,ka,ea]=E[a],[gb,kb,eb]=E[b];if(ga===gb)continue;const p=ka?ga.pts[ga.pts.length-1]:ga.pts[0],q=kb?gb.pts[gb.pts.length-1]:gb.pts[0],d=km(p.p,q.p);if(d>o.gap||d<1)continue;const u=dir(ga,ka),w=dir(gb,kb),v=kmv(p.p,q.p),c=Math.cos(o.turn*D2);if((u[0]*v[0]+u[1]*v[1])/d<c||-(w[0]*v[0]+w[1]*v[1])/d<c)continue;T.push([d,ea,eb,p,q]);}
    T.sort((x,y)=>x[0]-y[0]);for(const[d,a,b,p,q]of T){if(find(a[0])===find(b[0]))continue;const n=Math.max(1,Math.round(d/50));if(n<2){link(a[0],a[1],b[0],b[1],[],'c',Math.min(p.z,q.z));continue;}const X=[];for(let k=0;k<=n;k++)X.push([p.p[0]+(q.p[0]-p.p[0])*k/n,p.p[1]+(q.p[1]-p.p[1])*k/n]);const M=ev(X).slice(1,-1),z=mz(M);J.tested=(J.tested||0)+1;/* warm air stays on one side */const s=(a_,b_)=>(a_.nx*b_.nx+a_.ny*b_.ny)*a_.sn*b_.sn;if(z>=o.gapZ&&M.every(m=>m.con<1||s(m,p)>-.3&&s(m,q)>-.3))link(a[0],a[1],b[0],b[1],M.map(m=>Object.assign({src:'path',o:'c'},m)),'c',z);}}
  return{lines:[...grp.values()].map((g,i)=>({id:i,parts:g.parts,pts:g.pts})),joins:J};}
/* ---- one step. ok: map area */
function diagnose(S,prev,next,J,region,ok,opt){const C=candidates(S,prev,next,ok),mod=models(J,region),D=decide(C,mod,opt),ev=X=>{const c=C.eval('path',X);for(const q of c.pts){const m=mod(q.p),r=points(q.m,m);q.z=r.z;q.g=r.g;q.b=r.b;q.con=q.m[FI.get('con850')]||0;}return c.pts;},K=opt&&opt.raw?{lines:D.lines.map((l,i)=>({id:i,parts:[i],pts:l.pts})),joins:[]}:consolidate(D,C,ev);
  for(const l of K.lines)for(const q of l.pts){const P=typeOf(q.ym,mod(q.p)),b=Object.entries(P).sort((x,y)=>y[1]-x[1]);q.tp=P;q.ty=b[0][1]>=D.opt.sure?b[0][0]:'uncl';}
  return{version:J.version,C,parts:D.lines,lines:K.lines,joins:K.joins,opt:D.opt};}
module.exports={FN,FEAT,TYF,SRC,GRP,step,pack,unpack,candidates,index,wrap,points,typeOf,models,decide,consolidate,diagnose,lenOf,CDEF};
