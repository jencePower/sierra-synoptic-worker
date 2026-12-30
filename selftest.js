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
console.log('selftest ok');
