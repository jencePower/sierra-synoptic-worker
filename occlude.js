/* Sierra Hotel - occlusions, second version, experimental (SYS-0.2, stage 6.1). Reads fields only; changes no front and nothing of SYS-0.1 (systems.js).
   A. Discovery (generous, independent of a closed low):
      trough     lines of lowest pressure, open troughs included
      vorticity  lines of highest vorticity at 925 hPa (850 hPa over high ground)
      axis       the three lines per closed low of SYS-0.1
      tongue     warm ridges of theta_w at 850 and 700 hPa
   B. Confirmation (strict): the evidence score and threshold of SYS-0.1, unchanged, on the best stretch of a candidate.
      supported   the trough and the vorticity candidate confirm the same stretch, the evidence also holds 3 h before and 3 h after in the same
                  run, and where a closed low is within 300 km an axis of that low confirms it too
      ambiguous   above the threshold, but found along one pathway only or not held in time. Never drawn as an occlusion.
   Every line is a found trough or vorticity line. Nothing is extended to a low or to a front. */
const SY=require('./systems.js'),V=require('./vertical.js'),{km}=SY,D2=Math.PI/180;
const OD={version:'SYS-0.2',troughMin:4e-5,troughS:1.2,vortMin:1e-4,vortS:1.5,tongueMin:3e-5,tongueS:1.2,len:150,ds:50,min:3,same:150,share:.5,hold:0,shift:150};
const kv=SY.kmv;
function gauss(F,nR,nC,s){const r=Math.ceil(2.5*s),w=[];for(let i=-r;i<=r;i++)w.push(Math.exp(-i*i/(2*s*s)));const pass=(A,dr,dc)=>{const o=new Float64Array(A.length);for(let y=0;y<nR;y++)for(let x=0;x<nC;x++){let a=0,b=0;for(let i=-r;i<=r;i++){const yy=y+dr*i,xx=x+dc*i;if(yy<0||xx<0||yy>=nR||xx>=nC)continue;const v=A[yy*nC+xx];if(v===v){a+=v*w[i+r];b+=w[i+r];}}o[y*nC+x]=b>w[r]*1.5?a/b:NaN;}return o;};return pass(pass(F,0,1),1,0);}
/* ridge lines of a field: points where it is highest across the line (second derivative below -min per km2). sgn=-1: trough lines */
function ridges(LV,F0,o){const{nR,nC,lat,lon}=LV,F=gauss(F0,nR,nC,o.s),N=nR*nC,sg=o.sgn||1,dy=(lat[1]-lat[0])*111.2,st=new Float32Array(N),tx=new Float32Array(N),ty=new Float32Array(N),ox=new Float32Array(N),oy=new Float32Array(N);
  for(let r=2;r<nR-2;r++){const dx=(lon[1]-lon[0])*111.2*Math.cos(lat[r]*D2);for(let c=2;c<nC-2;c++){const k=r*nC+c,g=(a,b)=>sg*F[k+b*nC+a],gx=(g(1,0)-g(-1,0))/2/dx,gy=(g(0,1)-g(0,-1))/2/dy,xx=(g(1,0)-2*g(0,0)+g(-1,0))/dx/dx,yy=(g(0,1)-2*g(0,0)+g(0,-1))/dy/dy,xy=(g(1,1)-g(-1,1)-g(1,-1)+g(-1,-1))/4/dx/dy;if(!(xx===xx&&yy===yy&&xy===xy))continue;const l=(xx+yy)/2-Math.hypot((xx-yy)/2,xy);if(l>=-o.min)continue;let nx=xy,ny=l-xx;if(Math.hypot(nx,ny)<1e-14){nx=l-yy;ny=xy;}const h=Math.hypot(nx,ny)||1;nx/=h;ny/=h;const u=-(gx*nx+gy*ny)/l;if(Math.abs(u*nx)>.6*Math.abs(dx)||Math.abs(u*ny)>.6*Math.abs(dy))continue;st[k]=-l;tx[k]=-ny;ty[k]=nx;ox[k]=u*nx/dx;oy[k]=u*ny/dy;}}
  const used=new Uint8Array(N),out=[],pos=k=>[lon[k%nC]+ox[k]*(lon[1]-lon[0]),lat[(k/nC)|0]+oy[k]*(lat[1]-lat[0])];
  for(const k0 of[...st.keys()].filter(k=>st[k]>0).sort((a,b)=>st[b]-st[a])){if(used[k0])continue;used[k0]=1;const half=d0=>{const L=[];let k=k0,d=d0;for(;;){let b=-1,bv=1e9,bd=null;const p=pos(k);for(let y=-2;y<=2;y++)for(let x=-2;x<=2;x++){if(!x&&!y)continue;const j=k+y*nC+x;if(!(st[j]>0)||used[j])continue;const v=kv(p,pos(j)),h=Math.hypot(...v)||1,c=(v[0]*d[0]+v[1]*d[1])/h;if(c<.6)continue;let t=[tx[j],ty[j]];if(t[0]*d[0]+t[1]*d[1]<0)t=[-t[0],-t[1]];const ct=t[0]*d[0]+t[1]*d[1];if(ct<.5)continue;const w=h*(2-c)*(1.5-.5*ct);if(w<bv){bv=w;b=j;bd=t;}}
        if(b<0)break;used[b]=1;L.push(b);const r=(b/nC)|0,c=b%nC;for(let y=-1;y<=1;y++)for(let x=-1;x<=1;x++){const j=b+y*nC+x;if(st[j]>0&&Math.abs(x*bd[1]-y*bd[0])>.9)used[j]=1;}k=b;d=bd;if(r<3||c<3||r>nR-4||c>nC-4)break;}return L;};
    const a=half([tx[k0],ty[k0]]),b=half([-tx[k0],-ty[k0]]),K=[...b.reverse(),k0,...a];let P=K.map(pos);P=P.map((p,i)=>i&&i<P.length-1?[(P[i-1][0]+2*p[0]+P[i+1][0])/4,(P[i-1][1]+2*p[1]+P[i+1][1])/4]:p);let len=0;for(let i=1;i<P.length;i++)len+=Math.hypot(...kv(P[i-1],P[i]));if(len>=o.len)out.push(P);}
  return out;}
/* even spacing, normals across the line */
function resample(P,ds){const o=[P[0]];let acc=0;for(let i=1;i<P.length;i++){let a=P[i-1],h=Math.hypot(...kv(a,P[i]));while(acc+h>=ds){const t=(ds-acc)/h;a=[a[0]+(P[i][0]-a[0])*t,a[1]+(P[i][1]-a[1])*t];o.push(a);h=Math.hypot(...kv(a,P[i]));acc=0;}acc+=h;}return o.map((p,i)=>{const v=kv(o[Math.max(0,i-1)],o[Math.min(o.length-1,i+1)]),h=Math.hypot(...v)||1;return{p,nx:-v[1]/h,ny:v[0]/h};});}
const vort=M=>Float64Array.from(M.X.ZETA[925],(v,k)=>(v===v?v:M.X.ZETA[850][k])*1e5);
/* cyclone centres of three kinds: closed low (SYS-0.1), minimum of the unsmoothed pressure, vorticity maximum */
function centres(M,msl,LW){const{nR,nC,lat,lon}=M.LV,Z=vort(M),o=LW.list.map((l,i)=>({kind:'closed low',p:l.p,low:i,msl:l.msl}));for(let r=2;r<nR-2;r++)for(let q=2;q<nC-2;q++){const k=r*nC+q;let u=Z[k]>2,z=Z[k]>5;for(let y=-2;y<=2&&(u||z);y++)for(let x=-2;x<=2;x++)if(x||y){const j=k+y*nC+x;if(msl[j]<=msl[k])u=false;if(!(Z[j]<Z[k]))z=false;}if(u)o.push({kind:'unclosed pressure minimum',p:[lon[q],lat[r]],msl:msl[k]/100});if(z)o.push({kind:'vorticity centre',p:[lon[q],lat[r]],z:Z[k]});}return o;}
/* A. discovery */
function discover(M,msl,LW,o=OD){const L=(F,x)=>ridges(M.LV,F,Object.assign({len:o.len},x)).map(p=>resample(p,o.ds)),line=(P,path)=>({path,pts:P.map(q=>Object.assign({},q,{e:q.e||SY.evidence(M,q.p,q.nx,q.ny)}))});
  return[...L(Float64Array.from(msl,v=>v/100),{s:o.troughS,min:o.troughMin,sgn:-1}).map(p=>line(p,'trough')),...L(vort(M),{s:o.vortS,min:o.vortMin}).map(p=>line(p,'vorticity')),...SY.axisLines(M,LW).map(a=>({path:'axis',low:a.low,pts:a.pts})),...['850','700'].flatMap(k=>L(M.D[k].A.tw,{s:o.tongueS,min:o.tongueMin}).map(p=>line(p,'tongue')))];}
/* best stretch: largest summed evidence above the threshold of SYS-0.1. An axis has to start near its low, the others may lie anywhere */
function best(c,o=OD){const L=c.pts.map(q=>SY.logit(q.e)),n=L.length,S=L.map((x,i)=>.25*L[Math.max(0,i-1)]+.5*x+.25*L[Math.min(n-1,i+1)]);let b=null;for(let s=0;s<(c.path==='axis'?Math.min(SY.ODEF.start,n):n);s++){let t=0;for(let e=s;e<n;e++){t+=S[e];if(!b||t>b.t+1e-9)b={t,a:s,b:e};}}return b&&b.t>0&&b.b-b.a+1>=o.min?Object.assign({path:c.path,low:c.low,t:b.t,Q:c.pts.slice(b.a,b.b+1)}):null;}
const share=(Q,X,d)=>X.length?Q.filter(q=>X.some(x=>x.Q.some(w=>Math.abs(w.p[1]-q.p[1])<3&&km(w.p,q.p)<d))).length/Q.length:0;
/* evidence of the same stretch in another step of the same run; the system may have moved up to `shift` km across the line */
function held(M,Q,o=OD){let s=0;for(const q of Q){let b=-99;for(let t=-o.shift;t<=o.shift;t+=50){const l=SY.logit(SY.evidence(M,V.shift(q.p,q.nx,q.ny,t),q.nx,q.ny));if(l>b)b=l;}s+=b;}return s/Q.length;}
/* B. confirmation. before, after: the same analysis 3 h earlier and later (null at the ends of a run) */
function diagnose(M,msl,before,after,opt){const o=Object.assign({},OD,opt||{}),LW=SY.lows(M,msl),C=discover(M,msl,LW,o),B=C.map(c=>best(c,o)).filter(Boolean),of=k=>B.filter(b=>b.path===k).sort((a,b)=>b.t-a.t),T=of('trough'),Z=of('vorticity'),A=of('axis'),W=of('tongue'),ce=centres(M,msl,LW),U=[];
  for(const X of[T,Z,A])for(const b of X)if(share(b.Q,U,o.same)<=o.share)U.push(b);
  const occ=U.map(b=>{const f={trough:share(b.Q,T,o.same),vorticity:share(b.Q,Z,o.same),axis:share(b.Q,A,o.same),tongue:share(b.Q,W,o.same)},h=[before,after].map(m=>m?+held(m,b.Q,o).toFixed(2):null),why=[];
    if(!(f.trough>o.share))why.push('no pressure trough line');if(!(f.vorticity>o.share))why.push('no vorticity line');h.forEach((v,i)=>{if(v!=null&&v<o.hold)why.push('evidence not held 3 h '+(i?'later':'earlier'));});if(h[0]==null&&h[1]==null)why.push('no neighbouring step to compare with');
    const d=ce.map(c=>[Math.min(...b.Q.map(q=>km(q.p,c.p))),c]).sort((x,y)=>x[0]-y[0]),cl=d.find(x=>x[1].kind==='closed low'&&x[0]<=300),n=cl||d[0];if(cl&&!(f.axis>o.share))why.push('not confirmed outward from the closed low');return{v:why.length?'ambiguous':'supported',why,path:b.path,found:f,held:h,t:b.t,Q:b.Q,centre:n&&n[0]<=500?{kind:n[1].kind,d:Math.round(n[0]),p:n[1].p,low:n[1].low}:null};});
  return{version:o.version,lows:LW.list,LW,cand:C,occ};}
module.exports={diagnose,discover,best,held,centres,ridges,resample,gauss,OD};
