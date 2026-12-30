// Scores objective fronts against fronts drawn by forecasters, by length. Changes nothing: engine and filter run as published.
// usage: node score.js LIBDIR [--split tune|test|all] [--region NAM] [--json out.json]
// Truth: <case>/wpc.txt (North America) or <case>/chart_<REGION>.json {"source":"...","valid":"ISO","fronts":[{"type":"cold","pts":[[lon,lat],...]}]}
// POD = share of the forecasters' front length with a detected front within R km; SR = share of the detected length with a
// forecaster's front within R km; CSI = 1/(1/POD+1/SR-1). Troughs are not fronts, but unmatched detections lying on one are counted.
// Only where 850 hPa is above ground and the point is well inside the analysed area.
const fs=require('fs'),path=require('path'),zlib=require('zlib'),OFD=require('./ofd_v31.js'),{synFilter}=require('./synfilter.js'),WPC=require('./wpc.js');
const PRM={st:0.5,f:1,dA:0.5,sigma:Math.sqrt(1.55*1.55-0.5*0.5/12),K1:-1.5e-11,K2:7.3e-6,minLen:250,joinKm:170,clsThr:1.5,occl:false};
const R_KM=[50,100,150,250],AREA={NAM:[-122,-68,27,51],NAT:[-58,4,31,61],EU:[-17,25,35,65]},DS=25;
const gcd=(a,b)=>OFD.gcd(a[0],a[1],b[0],b[1]);
function samples(fr,ok){const out=[];for(const f of fr)for(let i=1;i<f.pts.length;i++){const a=f.pts[i-1],b=f.pts[i],d=gcd(a,b),n=Math.max(1,Math.round(d/DS));
  for(let k=0;k<n;k++){const t=(k+.5)/n,p=[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t];if(ok(p))out.push({p,w:d/n,type:f.cls?f.cls[t<.5?i-1:i]:f.type});}}return out;}
function near(S,T){for(const s of S){s.d=Infinity;s.nt=null;s.byType={};for(const t of T){if(Math.abs(t.p[1]-s.p[1])>5)continue;const d=gcd(s.p,t.p);if(d<s.d){s.d=d;s.nt=t.type;}if(!(s.byType[t.type]<=d))s.byType[t.type]=d;}}}
const csi=(p,s)=>p>0&&s>0?1/(1/p+1/s-1):0;
function score(det,truth,ok){const D=samples(det,ok),F=samples(truth.filter(f=>f.type!=='trof'),ok),Tr=samples(truth.filter(f=>f.type==='trof'),ok);near(D,F);near(F,D);D.forEach(s=>{s.tr=Tr.some(t=>Math.abs(t.p[1]-s.p[1])<3&&gcd(s.p,t.p)<100);});return{D,F};}
function summary(P){const D=P.flatMap(x=>x.D),F=P.flatMap(x=>x.F),W=(a,f)=>a.reduce((s,x)=>s+(f(x)?x.w:0),0),o={cases:P.length,truth_km:Math.round(W(F,()=>1)),detected_km:Math.round(W(D,()=>1))};
  if(!o.truth_km||!o.detected_km)return o;
  for(const R of R_KM){const p=W(F,x=>x.d<=R)/W(F,()=>1),s=W(D,x=>x.d<=R)/W(D,()=>1);o['R'+R]={POD:+p.toFixed(3),SR:+s.toFixed(3),CSI:+csi(p,s).toFixed(3)};}
  const h=F.filter(x=>x.d<=250).map(x=>x.d).sort((a,b)=>a-b);o.median_offset_km=h.length?Math.round(h[h.length>>1]):null;
  o.unmatched_on_trough=+(W(D,x=>x.d>250&&x.tr)/Math.max(1,W(D,x=>x.d>250))).toFixed(3);
  o.type={};for(const t of['cold','warm','stat','occl']){const f=F.filter(x=>x.type===t),d=D.filter(x=>x.type===t),p=f.length?W(f,x=>x.byType[t]<=250)/W(f,()=>1):null,s=d.length?W(d,x=>x.byType[t]<=250)/W(d,()=>1):null;
    const c={};f.filter(x=>x.d<=250).forEach(x=>c[x.nt]=(c[x.nt]||0)+x.w);const n=Object.values(c).reduce((a,b)=>a+b,0);
    o.type[t]={truth_km:Math.round(W(f,()=>1)),POD:p==null?null:+p.toFixed(3),SR:s==null?null:+s.toFixed(3),CSI:p==null||s==null?null:+csi(p,s).toFixed(3),drawn_as:Object.fromEntries(Object.entries(c).map(([k,v])=>[k,+(v/n).toFixed(2)]))};}
  return o;}
// the three products of one case: LIVE = what the public app computes from its 4 deg points, RAW = same engine on 0.5 deg IFS, SYN = RAW after the display filter
function products(P){const a=P.ana,Q={T:100,RH:10,U:100,V:100},q=(m,s)=>m.map(r=>r.map(v=>v==null||!isFinite(v)?null:Math.round(v*s)/s)),I={lat:a.lat,lon:a.lon};for(const k in Q)I[k]=q(a[k],Q[k]);
  const p=OFD.params(0.5,{over:PRM});p.lab=true;const A=OFD.analyse(I,p),S=synFilter(A.fronts,A.A,{OROG:a.OROG,MASK:a.MASK,LAPP:a.LAPP,ZETA:a.ZETA}),lp=OFD.params(4);lp.occl=false;const L=OFD.analyse(P.leg,lp),g=f=>({pts:f.pts.map(x=>x.p),cls:f.cls});
  return{LIVE:L.fronts.map(g),RAW:A.fronts.map(g),SYN:S.records.filter(r=>r.accepted).map(r=>({pts:r.P.map(x=>x.p),cls:r.P.map(x=>x.cls)}))};}
function inside(P,R){const a=P.ana,nC=a.lon.length,B=AREA[R],r=p=>Math.round((p[1]-a.lat[0])/(a.lat[1]-a.lat[0])),c=p=>Math.round((p[0]-a.lon[0])/(a.lon[1]-a.lon[0]));return p=>p[0]>=B[0]&&p[0]<=B[1]&&p[1]>=B[2]&&p[1]<=B[3]&&!a.MASK[r(p)*nC+c(p)];}
/* validation areas used by every stage from stage 6 on. The coded bulletins contain Atlantic fronts only west of a line from 38N 60W to 58N 30W */
const DOMAIN={NAM:p=>p[0]>=-122&&p[0]<=-68&&p[1]>=27&&p[1]<=51,NAT:p=>p[0]>=-60&&p[0]<=-30&&p[1]>=38&&p[1]<=62&&p[0]<=-60+(p[1]-38)*1.5};
module.exports={DOMAIN,samples,score,summary,products,inside,PRM};
if(require.main===module){const av=process.argv.slice(2),opt=k=>{const i=av.indexOf('--'+k);return i<0?null:av[i+1];},lib=av[0],split=opt('split')||'all',cases=JSON.parse(fs.readFileSync(path.join(__dirname,'cases.json'))).cases,res={};const skip=[];
  for(const c of cases){if(split!=='all'&&c.split!==split)continue;for(const R of(opt('region')?[opt('region')]:['NAM','NAT','EU'])){const f=path.join(lib,c.id,R+'.prep.json.gz');if(!fs.existsSync(f)){skip.push(c.id+' '+R+': no fields');continue;}
    const P=JSON.parse(zlib.gunzipSync(fs.readFileSync(f))),cj=path.join(lib,c.id,'chart_'+R+'.json'),wt=path.join(lib,c.id,'wpc.txt');let truth=null;
    if(fs.existsSync(cj)){const j=JSON.parse(fs.readFileSync(cj));if(Date.parse(j.valid)!==Date.parse(P.meta.valid+'Z'))throw new Error(cj+': valid time differs from the fields');truth=j.fronts;}
    else if(R==='NAM'&&fs.existsSync(wt)){const b=WPC.at(fs.readFileSync(wt,'utf8'),P.meta.valid+'Z');truth=b&&b.features;}
    if(!truth){skip.push(c.id+' '+R+': no chart');continue;}
    const pr=products(P),ok=inside(P,R);for(const k in pr)((res[R]=res[R]||{})[k]=res[R][k]||[]).push(score(pr[k],truth,ok));}}
  const out={split,regions:{},skipped:skip};for(const R in res){out.regions[R]={};for(const k in res[R])out.regions[R][k]=summary(res[R][k]);}
  if(opt('json'))fs.writeFileSync(opt('json'),JSON.stringify(out,null,1));console.log(JSON.stringify(out,null,1));}
