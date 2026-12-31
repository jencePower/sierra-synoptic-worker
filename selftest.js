// Known-answer tests for the bulletin parser and the scorer (synthetic input, no network).
const W=require('./wpc.js'),S=require('./score.js'),{synFilter}=require('./synfilter.js'),assert=require('assert');
const T=`ASUS02 KWBC 120725\nCODSUS\n\nCODED SURFACE FRONTAL POSITIONS\nVALID 120606Z\nCOLD 4000900 3900910\n$$\nASUS02 KWBC 121325\nVALID 120612Z\nHIGHS 1036 4391169 1037\n4051079 LOWS 998 4500800\nSTNRY 4000950 4000900\n4000850\nTROF 3500900 3400900\nCOLD WK 4000850 3800870 3600900\nOCFNT 4500800 4300790\nWARM 5001850 5101810\n$$\n`;
const b=W.at(T,'2026-12-06T12:00Z');assert.equal(W.parse(T).length,2);assert.deepEqual(b.features.map(f=>f.type),['stat','trof','cold','occl','warm']);
assert.deepEqual(b.features[0].pts,[[-95,40],[-90,40],[-85,40]]);assert.deepEqual(b.features[2].pts[2],[-90,36]);assert.equal(b.features[4].pts[0][0],175);assert.equal(W.at(T,'2026-12-06T18:00Z'),null);
assert.equal(W.at('VALID 120612Z\nCOLD 4000900 3900910\nVALID 120612Z\nWARM 4000900 3900910\n','2026-12-06T12:00Z').features[0].type,'cold');
assert.equal(W.parse('VALID 120612Z\nCOLD 4090 3991\n').length,0); // low-resolution version ignored
const ok=()=>true,L=(la,t)=>({type:t,pts:[[-100,la],[-95,la],[-90,la]]}),D=(la,t)=>({pts:L(la).pts,cls:[t,t,t]});
let r=S.summary([S.score([D(40,'cold')],[L(40,'cold')],ok)]);assert.equal(r.R100.CSI,1);assert.equal(r.type.cold.CSI,1);assert.equal(r.median_offset_km,0);
r=S.summary([S.score([D(41.5,'cold')],[L(40,'cold')],ok)]);assert.equal(r.R100.CSI,0);assert.equal(r.R250.CSI,1);assert(Math.abs(r.median_offset_km-167)<=2);
r=S.summary([S.score([D(40,'warm'),D(50,'cold')],[L(40,'cold'),L(50.2,'trof')],ok)]);assert.equal(r.R250.POD,1);assert(Math.abs(r.R250.SR-.54)<.02);assert.equal(r.type.cold.POD,0);assert.deepEqual(r.type.cold.drawn_as,{warm:1});assert.equal(r.unmatched_on_trough,1);
r=S.summary([S.score([D(40,'cold')],[L(40,'cold'),{type:'cold',pts:[[-100,30],[-95,30],[-90,30]]}],ok)]);assert(r.R100.SR===1&&Math.abs(r.R100.POD-.47)<.02);
// hook window longer than the front: must not be trimmed to nothing
const nR=41,nC=61,la=i=>60-i*.5,lo=j=>j*.5,tw=new Float64Array(nR*nC);for(let i=0;i<nR;i++)for(let j=0;j<nC;j++)tw[i*nC+j]=280-la(i)*1.0;
const pts=[];for(let k=0;k<=8;k++){const a=Math.PI*k/8;pts.push({p:[15+1.1*Math.cos(a),50+.75*Math.sin(a)],nx:0,ny:-1});}
const q=synFilter([{pts,cls:pts.map(()=>'cold'),diag:[]}],{nR,nC,la,lo,tw},{},{minLenKm:100}).records[0];assert(q.m.len_km<300&&q.m.len_after_km===q.m.len_km&&/not testable/.test(q.reasons[0]),JSON.stringify(q.reasons));
// zones: synthetic west-east fronts in a theta_w profile that only depends on latitude (km north of 45N)
{const {zoneAnalyse}=require('./zones.js');const sim=(prof,lines,dyn=1)=>{const nR=81,nC=121,la=i=>65-i*.5,lo=j=>j*.5,N=nR*nC,A={nR,nC,la,lo},y=i=>(la(i)-45)*111.2;for(const k of['tw','G','ABZ','TFP','tx','ty'])A[k]=new Float64Array(N);const X={LAPP:new Float64Array(N),ZETA:new Float64Array(N)};
  for(let i=0;i<nR;i++)for(let j=0;j<nC;j++){const k=i*nC+j,d=(prof(y(i)+5)-prof(y(i)-5))/1e4;A.tw[k]=prof(y(i));A.ty[k]=d;A.G[k]=Math.abs(d)||1e-12;A.ABZ[k]=A.G[k]*1.1;A.TFP[k]=-2e-11;X.LAPP[k]=X.ZETA[k]=dyn?1e-10:-1e-10;}
  const fr=lines.map(([km,x0,x1])=>{const pts=[];for(let x=x0;x<=x1;x+=.45)pts.push({p:[x,45+km/111.2],nx:0,ny:Math.sign(prof(km+20)-prof(km-20))});return{pts,cls:pts.map(()=>'cold'),len:(x1-x0)*78};});return zoneAnalyse(fr,A,X,{K1:-1.5e-11,K2:7.3e-6});};
 const step=(c,w,h)=>y=>-h/2*Math.tanh((y-c)/w),sum=(...f)=>y=>290+f.reduce((a,g)=>a+g(y),0);let q;
 q=sim(sum(step(0,150,14)),[[-150,10,45],[-40,14,30]]);assert(q.pairs[0].verdict==='duplicate'&&q.suppressed.join()==='f1',JSON.stringify(q.pairs[0]));               // one zone, short line beside a long one
 q=sim(sum(step(0,150,14)),[[-150,10,45],[-40,38,55]]);assert(q.suppressed.length===0,'extends beyond its partner: must stay');
 q=sim(sum(step(150,60,7),step(-150,60,7)),[[-210,10,45],[90,12,40]]);assert(q.pairs[0].verdict==='distinct'&&!q.suppressed.length&&q.zones.length===2,JSON.stringify(q.pairs[0]));  // two zones 300 km apart
 q=sim(sum(step(80,40,6),y=>-step(-80,40,6)(y)),[[40,10,45],[-40,12,40]]);assert(q.pairs[0].verdict==='tongue'&&!q.suppressed.length,JSON.stringify(q.pairs[0]));               // narrow warm sector, 80 km between the fronts
 q=sim(sum(step(0,150,14)),[[-150,10,45]],0);assert(q.fronts[0].role==='unsupported'&&q.suppressed.length===1);}
// types: a west-east boundary, warm air to the south, moving with a uniform wind: every method must give its speed with the right sign
{const T=require('./types.js');const fr=(h,c,v,w)=>{const nR=81,nC=81,la=i=>60-i*.5,lo=j=>j*.5,N=nR*nC,mk=()=>new Float64Array(N),A={nR,nC,la,lo,mx:new Float64Array(nR),my:111200,tw:mk(),G:mk(),tx:mk(),ty:mk(),U:mk(),V:mk()},f=y=>290-8*Math.tanh((y-c)/200);
   for(let i=0;i<nR;i++){A.mx[i]=111200*Math.cos(la(i)*Math.PI/180);for(let j=0;j<nC;j++){const k=i*nC+j,y=(la(i)-40)*111.2;A.tw[k]=f(y);A.ty[k]=(f(y+1)-f(y-1))/2e3;A.G[k]=Math.abs(A.ty[k]);A.V[k]=v;}}
   const pts=[];for(let x=8;x<=32;x+=.45)pts.push({p:[x,40+(c-150)/111.2],nx:0,ny:-1});if(w)pts.reverse();return{h,A,Ug:A.U,Vg:A.V,fronts:[{id:'f0',pts,cls:pts.map(()=>'stat')}]};};
 const go=(v,rev)=>{const d=v*10.8,F=[0,1,2].map(i=>fr(3*i,1000+i*d,v,rev)),D=T.diagnose(F,1).pts[0],m=D[20];return{m,cls:T.classify(D,38).cls};};
 for(const rev of[false,true]){let r=go(-8,rev);/* moving south, into the warm air: cold front */for(const k of['wind','geo','track','trend'])assert(Math.abs(r.m[k]-8)<.9,k+' '+r.m[k]);assert(r.m.dth<0&&r.m.adv<0&&Math.abs(r.m.dth-r.m.adv)<.3&&r.cls.every(c=>c==='cold'));
  r=go(8,rev);for(const k of['wind','geo','track','trend'])assert(Math.abs(r.m[k]+8)<.9,k+' '+r.m[k]);assert(r.m.dth>0&&r.cls.every(c=>c==='warm'));r=go(1,rev);assert(r.cls.every(c=>c==='stat'));}
 // two equally near candidates: no match
 const F=[fr(0,1000,0),fr(3,1000,0)],b=F[1].fronts[0];F[1].fronts=[-90,100].map((q,i)=>({id:'g'+i,pts:b.pts.map(p=>({...p,p:[p.p[0],p.p[1]+q/111.2]})),cls:b.cls}));assert(T.matchFrames(F[0].fronts,F[1].fronts,3,T.TYPE_DEFAULTS)[0].slice(3,-3).every(x=>x.r==='ambiguous'));
 // contradiction -> unclear; a 100 km flip in weak evidence is not drawn, a 500 km one is
 const P=(n,g)=>Array.from({length:n},(_,i)=>g(i));assert(T.classify(P(30,()=>({track:9,trend:-9,geo:0})),35).cls.every(c=>c==='uncl'));
 const q=n=>T.classify(P(60,i=>{const v=i>=30&&i<30+n?-4:6;return{track:v,trend:v,geo:v};}),35).cls.filter(c=>c==='warm').length;assert(q(3)===0&&q(15)>=11,q(3)+' '+q(15));}
{const G=require('./geometry.js');// a zigzag line is smoothed, ends stay, nothing moves more than 25 km
 const z=Array.from({length:30},(_,i)=>[i*.5,50+(i%2?.12:-.12)]),q=G.smooth(z,G.GEOM_DEFAULTS);assert(q[0]===z[0]||q[0][1]===z[0][1]);assert(q.every((p,i)=>G.gcd(p,z[i])<=25.01)&&Math.abs(q[15][1]-50)<.03);assert.deepEqual(G.fill(['cold',null,null,null,'warm']),['cold','cold','cold','warm','warm']);}
{const T=require('./types.js'),P=(n,g)=>Array.from({length:n},(_,i)=>g(i)),c=q=>new Set(T.classifyTrack(q,35).cls);
 assert.deepEqual([...c(P(30,()=>({track:6,b3:6,f3:6,trend:0,geo:0})))],['cold']);          // steady track leads
 assert.deepEqual([...c(P(30,()=>({track:1,b3:-9,f3:11,trend:-6,geo:-6})))],['warm']);      // jumpy track listens to the support
 assert.deepEqual([...c(P(30,()=>({track:NaN,b3:NaN,f3:NaN,trend:-6,geo:-5})))],['warm']);  // fallback
 assert.deepEqual([...c(P(30,()=>({track:6,b3:6,f3:6,trend:-5,geo:0})))],['uncl']);         // contradiction
 assert.deepEqual([...c(P(30,()=>({track:NaN,trend:NaN,geo:NaN})))],['uncl']);}
// vertical structure: a west-east front, cold air to the north, displaced toward the cold air by a given distance at every level
{const V=require('./vertical.js'),S=require('./score.js'),nR=90,nC=120,N=nR*nC,lat=Array.from({length:nR},(_,i)=>64.875-i*.5),lon=Array.from({length:nC},(_,i)=>-60+i*.5),F=g=>Float32Array.from({length:N},(_,k)=>g((lat[(k/nC)|0]-44)*111.2,k)),R=a=>lat.map((_,r)=>Array.from(a.slice(r*nC,r*nC+nC)));
 const go=(d9,d8,d7,sp,amp7)=>{const T=(t,d,a)=>F(y=>t-(a==null?7:a)*Math.tanh((y-d)/220)),rh=.7,q=(t,p)=>{const e=rh*611.21*Math.exp(17.502*t/(t+273.15-32.19));return .622*e/(p-.378*e);},t9=T(8,d9),t8=T(4,d8),t7=T(-4,d7,amp7),t2=T(12,d9),c=v=>F(()=>v);
  const fields={t925:t9,q925:t9.map(t=>q(t,92500)),t700:t7,q700:t7.map(t=>q(t,70000)),'2t':t2,'2d':t2.map(t=>t-5),sp:F((y,k)=>sp),gh925:c(780),gh700:c(3030)};for(const l of['925','700']){fields['u'+l]=c(10);fields['v'+l]=c(0);}fields['10u']=c(5);fields['10v']=c(0);
  const ana={lat,lon,T:R(t8),RH:R(c(70)),U:R(c(10)),V:R(c(0)),OROG:Array(N).fill(100),MASK:Array(N).fill(0),LAPP:Array(N).fill(1e-10),ZETA:Array(N).fill(1e-5)};return V.analyse(ana,{header:{nLat:nR,nLon:nC,lat0:lat[0],lon0:lon[0],d:.5},fields},S.PRM);};
 const all=(M,c)=>{const v=M.cls850.flat();return v.filter(x=>x===c).length/v.length;};
 let M=go(0,100,300,101000);assert(all(M,'deep')>.8,'deep '+all(M,'deep'));let l=M.links.find(x=>x.lo==='925');assert(Math.abs(l.s-100)<15&&l.coh>.6,JSON.stringify(l));l=M.links.find(x=>x.lo==='850');assert(Math.abs(l.s-200)<20);assert(M.sid('925',0)===M.sid('700',0));
 M=go(0,-400,-400,101000);assert(!M.links.some(x=>x.lo==='925'),'a boundary leaning 400 km into the warm air is not one front');
 M=go(0,100,300,101000,0);assert(M.D[700].fronts.length===0&&all(M,'low')>.8);
 M=go(0,100,300,90000);assert(M.D[925].fronts.length===0&&all(M,'terrain')>.99,'below ground is not called elevated');
 for(const t of[250,270,285,295])assert(Math.abs(require('./ofd_v31.js').thetaW(V.inv(t)+273.15,100,850)-t)<.01);}
// multi-level objects: parallel fronts of one level never share an id, structures are named by their levels, memory keeps weak links
{const ML=require('./multilevel.js'),T=require('./types.js'),ln=(y,x0,x1)=>({pts:Array.from({length:Math.round((x1-x0)/.5)+1},(_,k)=>({p:[x0+k*.5,y],nx:0,ny:-1})),st:''}),L=(lo,i,up,j,share,coh)=>({lo,i,up,j,share,coh:coh||.8,n:20});
 const rep=(f,c)=>Object.assign(f,{st:c.repeat(f.pts.length)});
 let fr={925:[ln(45,-40,-20),ln(47,-40,-20)],850:[rep(ln(46.5,-40,-20),'D')],700:[ln(48,-40,-20)]},O=ML.objects(fr,[L('925',0,'850',0,.9,.7),L('925',1,'850',0,.9,.9),L('850',0,'700',0,.9)]);
 assert(O.of('925',0)!==O.of('925',1)&&O.of('925',1)===O.of('850',0)&&O.refused.length===1,'parallel fronts stay two objects');const w=x=>ML.structure(O.list.find(q=>q.id===x).m,fr);assert(w(O.of('850',0))==='deep'&&w(O.of('925',0))==='shallow');
 fr={925:[ln(45,-40,-31),ln(45,-30,-20)],850:[rep(ln(45.5,-40,-20),'L')],700:[]};O=ML.objects(fr,[L('925',0,'850',0,.9),L('925',1,'850',0,.9)]);assert(O.list.length===1,'two pieces in a row are one object');
 fr={925:[],850:[rep(ln(45,-40,-20),'E')],700:[ln(46,-40,-20)]};O=ML.objects(fr,[L('850',0,'700',0,.9)]);assert(ML.structure(O.list[0].m,fr)==='elevated');fr[850][0].st='T'.repeat(41);assert(ML.structure(O.list[0].m,fr)==='ambiguous');
 const mk=(h,y,sh,prev)=>{const F={h,fr:{925:[ln(y,-40,-20)],850:[rep(ln(y+.5,-40,-20),'L')],700:[]}};F.obj=ML.objects(F.fr,[L('925',0,'850',0,sh)],null,ML.memory(prev,F,T));return F;},a=mk(0,45,.9,null),b=mk(3,44.5,.2,a),c=mk(3,44.5,.2,null);assert(b.obj.list.length===1&&c.obj.list.length===2,'memory');const st={next:1,last:new Map()};ML.trackObjects(null,a,T,st);const id=ML.trackObjects(a,b,T,st);assert([...id.values()][0].oid===1&&[...id.values()][0].h0===0);}
// cyclones: a synthetic low with an occluded warm tongue; the same low with a one-sided contrast must not be called occluded; ids persist
{const SY=require('./systems.js'),V=require('./vertical.js'),nR=100,nC=120,N=nR*nC,lat=Array.from({length:nR},(_,i)=>74.875-i*.5),lon=Array.from({length:nC},(_,i)=>-60+i*.5),lc=[-30,52];
 const mk=f=>Float64Array.from({length:N},(_,k)=>{const p=[lon[k%nC],lat[(k/nC)|0]],x=(p[0]-lc[0])*111.2*Math.cos(p[1]*Math.PI/180),y=(p[1]-lc[1])*111.2;return f(x,y);}),run=tw=>{const D={};for(const k of['925','850','700'])D[k]={A:{tw:mk(tw(k)),U:mk((x,y)=>-y/40),V:mk((x,y)=>x/40)},fronts:[]};
  const z=mk((x,y)=>1e-5*(9*Math.exp(-(x*x+y*y)/3e5)+7*Math.exp(-((y+.4*x)**2)/2e4)*(x>0?Math.exp(-x/600):0))),lp=mk((x,y)=>1e-10*(1.6*Math.exp(-(x*x+y*y)/3e5)+1.2*Math.exp(-((y+.4*x)**2)/2e4)*(x>0?Math.exp(-x/600):0))),LV={lat,lon,nR,nC};
  return{LV,D,X:{ZETA:{925:z,850:z,700:z},LAPP:lp},at:V.smp(LV)};},msl=Float32Array.from(mk((x,y)=>98000+2200*(1-Math.exp(-(x*x+y*y)/5e5))));
 const deep=Array.from({length:30},(_,i)=>V.shift(V.shift(lc,1,0,i*30),0,1,-.4*i*30));
 let G=SY.diagnose(run(k=>(x,y)=>280+(k==='925'?1.5:3)*Math.exp(-((y+.4*x)**2)/2e4)*(x>-50?1:0)),msl,deep);assert(G.lows.length===1&&SY.km(G.lows[0].p,lc)<60,'one low');const s=G.occ.filter(o=>o.ok);assert(s.length===1&&s[0].pts.length>=3,'warm tongue in trough and vorticity: occluded');
 G=SY.diagnose(run(k=>(x,y)=>284-6*Math.tanh((y+.4*x)/200)),msl,deep);assert(!G.occ.some(o=>o.ok),'one-sided contrast is an ordinary front, however curved the flow');
 G=SY.diagnose(run(k=>(x,y)=>280+3*Math.exp(-((y+.4*x)**2)/2e4)*(x>-50?1:0)),msl,[]);assert(!G.occ.some(o=>o.ok),'without a deep front nothing is diagnosed');
 const q=(h,x,m)=>({h,sys:{lows:[{i:0,p:[x,50],msl:m},{i:1,p:[x+20,50],msl:1000}],occ:[],sec:[],as:[]}}),R=[q(0,-30,990),q(3,-28,987),q(6,-26,984)];SY.trackRun(R);assert(R[2].sys.lows[0].lid===R[0].sys.lows[0].lid&&R[1].sys.lows[0].stage==='deepening'&&R[2].sys.lows[0].hist.length===3);}
/* occlusions 6.1: an open trough counts, no closed low is needed; one kind of line alone, a one-sided contrast, or evidence that does not last do not confirm */
{const OC=require('./occlude.js'),OB=require('./occbuild.js'),SY=require('./systems.js'),V=require('./vertical.js'),nR=90,nC=110,lat=Array.from({length:nR},(_,i)=>72.875-i*.5),lon=Array.from({length:nC},(_,i)=>-55+i*.5),lc=[-30,52];
 const mk=f=>{const a=new Float64Array(nR*nC);for(let r=0;r<nR;r++)for(let c=0;c<nC;c++){const d=SY.kmv(lc,[lon[c],lat[r]]);a[r*nC+c]=f(d[0],d[1]);}return a;},L=(x,y)=>Math.exp(-(y*y)/3e4)*(1/(1+Math.exp((Math.abs(x)-500)/60)));
 const M=(tw,z)=>{const LV={nR,nC,lat,lon},D={};for(const k of['925','850','700'])D[k]={A:{tw:mk(tw)}};const zf=mk((x,y)=>z*1e-5*L(x,y));return{LV,D,X:{ZETA:{925:zf,850:zf,700:zf},LAPP:mk((x,y)=>1.6e-10*L(x,y))},at:V.smp(LV)};};
 const open=mk((x,y)=>100000+.9*y-600*Math.exp(-(y*y)/3e4)/(1+Math.exp((Math.abs(x)-500)/200))+1.2*x),ridge=(x,y)=>280+2.5*Math.exp(-(y*y)/2e4),A=M(ridge,9);
 let G=OC.diagnose(A,open,A,A);assert(G.lows.length===0,'open trough: no closed low');const s=G.occ.filter(x=>x.v==='supported');assert(s.length===1&&s[0].Q.length>=8&&s[0].Q.every(q=>Math.abs(SY.kmv(lc,q.p)[1])<80),'occlusion in an open trough, on the trough');
 G=OC.diagnose(A,open,A,M(ridge,0));assert(!G.occ.some(x=>x.v==='supported')&&G.occ.some(x=>x.why.includes('evidence not held 3 h later')),'evidence has to last');
 G=OC.diagnose(A,open,null,null);assert(!G.occ.some(x=>x.v==='supported'),'a single step confirms nothing');
 G=OC.diagnose(A,mk((x,y)=>100000+.9*y+1.2*x),A,A);assert(!G.occ.some(x=>x.v==='supported'),'vorticity without a trough is not enough');
 const W=M((x,y)=>284-7*Math.tanh(y/150),5);G=OC.diagnose(W,open,W,W);assert(!G.occ.some(x=>x.v==='supported'),'one-sided contrast is an ordinary front');
 assert(OB.check({occ:[{i:0,v:'supported',why:[],found:{trough:.4,vorticity:1},held:[1,1],pts:[1,2,3]}]}).length===1,'an unproven line is caught');}
/* combined evidence: the live file format reproduces the engine exactly; evidence decides, not the source; a line is never drawn without it */
{const FU=require('./fusion.js'),SY=require('./systems.js'),J=JSON.parse(require('fs').readFileSync(__dirname+'/fusion_model.json')),nR=80,nC=100,N=nR*nC,lat=Array.from({length:nR},(_,i)=>70.25-i*.5),lon=Array.from({length:nC},(_,i)=>-35+i*.5),c0=[-10,50],mk=f=>{const a=new Float64Array(N);for(let r=0;r<nR;r++)for(let c=0;c<nC;c++){const d=SY.kmv(c0,[lon[c],lat[r]]);a[r*nC+c]=f(d[0],d[1]);}return a;},B=(x,y)=>Math.exp(-(y*y)/2e4)/(1+Math.exp((Math.abs(x)-900)/60));
 const S=k=>{const F={};for(const n of FU.FN)F[n]=mk((x,y)=>k*B(x,y)*({zeta925:10,zeta700:8,zeta10:7,Gthw850:4,Gthw925:4,Gthw700:3,tfp:2,abz:3,lapp:1.5,def925:10,fgthw925:1,fgthw850:1,conv925:3,conv10:4,up850:.5,up700:.5})[n]);const tw=mk((x,y)=>284-k*5*Math.tanh(y/150));Object.assign(F,{w925:tw,w850:tw,w700:tw,tw925:tw,tw850:tw,tw700:tw,u10:mk((x,y)=>k*y/60),v10:mk(()=>3),u925:mk((x,y)=>-k*y/50),v925:mk(()=>4),u850:mk(()=>5),v850:mk(()=>4),oro:mk(()=>0),z925:mk((x,y)=>k*1e-4*B(x,y)),z850:mk((x,y)=>k*1e-4*B(x,y)),z700:mk((x,y)=>k*8e-5*B(x,y)),LAPP:mk((x,y)=>k*1.5e-10*B(x,y))});const L=Array.from({length:33},(_,i)=>[-22+i*.75,50]);return{H:{nR,nC,lat,lon,run:'x'},F,lines:{850:[L],925:[L],700:[L],agl:[L],s2:[],vort:[L]},lows:[{p:[-22,51],msl:980}]};};
 const A=S(1),X=FU.diagnose(A,A,A,J,'EU'),U=FU.unpack(FU.pack(A)),Y=FU.diagnose(U,U,U,J,'EU');assert(X.lines.length===1&&FU.lenOf(X.lines[0].pts)>1000,'one boundary seen by five sources is one line');assert(Math.abs(X.lines[0].pts[9].z-Y.lines[0].pts[9].z)<1e-3,'file format keeps the evidence');
 const q=X.lines[0].pts[9];assert(Math.abs(q.b+Object.values(q.g).reduce((a,b)=>a+b,0)-q.z)<1e-9,'the shown parts add up to the decision');const Z=S(0),W=FU.diagnose(Z,Z,Z,J,'EU');assert(W.lines.length===0,'lines without evidence are not drawn, whatever their source');assert(X.C.length===5&&X.C.some(c=>c.src==='vort'),'every source is evaluated');}
/* front types V38.1: no point is moved; cold and warm need a thermal orientation; three steps outvote one; evidence adds up */
{const FT=require('./fusetype.js'),J=JSON.parse(require('fs').readFileSync(__dirname+'/ftype_model.json')),mk=()=>({pts:Array.from({length:12},(_,i)=>({p:[-10+i*.75,50],nx:0,ny:1,wx:0,wy:1})),}),X=(rel,con)=>[Array.from({length:12},()=>FT.FT.map(k=>k==='rel'?rel:k==='conT'?con:NaN))],P=q=>[Array.from({length:12},()=>({P:q.slice(),why:{}}))],l=mk(),before=JSON.stringify(l.pts),run=(x,p,a,b)=>FT.decide({lines:[l],P:P(p)},x,a&&{lines:[mk()],P:P(a)},b&&{lines:[mk()],P:P(b)},J)[0];
 assert(run(X(.9,8),[.7,.1,.1,.1]).every(q=>q.ty==='cold')&&JSON.stringify(l.pts)===before,'types never touch the line');assert(run(X(.2,8),[.7,.1,.1,.1]).every(q=>q.ty==='uncl'&&q.best==='cold')&&run(X(.9,.5),[.1,.7,.1,.1]).every(q=>q.ty==='uncl'),'no cold or warm label without thermal orientation');assert(run(X(.2,1),[.1,.1,.7,.1]).every(q=>q.ty==='stat'),'stationary is a finding of its own');assert(run(X(.9,8),[.28,.26,.24,.22]).every(q=>q.ty==='uncl'),'no majority stays open');
 assert(run(X(.9,8),[.45,.5,.03,.02],[.8,.1,.05,.05],[.8,.1,.05,.05]).every(q=>q.ty==='cold'),'the same boundary 3 h before and after counts');const c=FT.chances(X(.9,8)[0][0],[[J.regions.eu,1]],J);assert(Math.abs(c.P.reduce((a,b)=>a+b,0)-1)<1e-9&&c.P[2]===0,'chances add up; Europe has no stationary truth');}
console.log('selftest ok');
