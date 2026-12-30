// IFS SYNOPTIC / BETA builder: prepared IFS region grids -> one self-describing bundle per region and step.
// usage: node ifs_build.js prep_NAT.json outdir [--frozen]
// The front mathematics is the unchanged, validated engine (ofd_v31.js). Nothing here alters geometry except the
// documented display filter (synfilter.js), which only accepts / rejects / trims hooks and records why.
const OFD=require('./ofd_v31.js'),{synFilter}=require('./synfilter.js'),{zoneAnalyse}=require('./zones.js'),GEO=require('./geometry.js'),fs=require('fs'),path=require('path'),crypto=require('crypto');
const P=JSON.parse(fs.readFileSync(process.argv[2])),OUTDIR=process.argv[3]||'.';
const pi=process.argv.indexOf('--prov'),PROV=pi>0?JSON.parse(fs.readFileSync(process.argv[pi+1])):null;
const D=P.domain,M=P.meta,ana=P.ana;
const PRM={st:0.5,f:1,dA:0.5,sigma:Math.sqrt(1.55*1.55-0.5*0.5/12),K1:-1.5e-11,K2:7.3e-6,minLen:250,joinKm:170,clsThr:1.5,occl:false};
// Detector inputs are quantised once (T,U,V 0.01; RH 0.1) and the analysis runs on exactly these values, so the bundle's
// diag block lets the app rebuild the detector's own arrays bit-for-bit (int16 little-endian, base64, -32768 = missing).
const DQ={T:100,RH:10,U:100,V:100,UG:100,VG:100},dq=(rows,s)=>rows.map(r=>r.map(v=>v==null||!isFinite(v)?null:Math.round(v*s)/s));
for(const k of Object.keys(DQ))ana[k]=dq(ana[k],DQ[k]);
const d16=(rows,s)=>{const nR=rows.length,nC=rows[0].length,a=new Int16Array(nR*nC);for(let r=0;r<nR;r++)for(let c=0;c<nC;c++){const v=rows[r][c];a[r*nC+c]=v==null?-32768:Math.round(v*s);}return Buffer.from(a.buffer).toString('base64');};
const run=(U,V)=>{const p=OFD.params(0.5,{over:PRM});p.lab=true;return OFD.analyse({lat:ana.lat,lon:ana.lon,T:ana.T,RH:ana.RH,U,V},p);};
const t0=Date.now(),RA=run(ana.U,ana.V),RG=run(ana.UG,ana.VG),A=RA.A;
const legP=OFD.params(4);legP.occl=false;const RL=OFD.analyse({lat:P.leg.lat,lon:P.leg.lon,T:P.leg.T,RH:P.leg.RH,U:P.leg.U,V:P.leg.V},legP);
if(RA.fronts.length!==RG.fronts.length||RA.fronts.some((L,i)=>L.pts.length!==RG.fronts[i].pts.length))throw new Error('actual/geostrophic geometry differs - refusing to compare');
// synoptic filter (decisions from the actual-wind run; geometry is identical in the geostrophic run)
const X={OROG:ana.OROG,MASK:ana.MASK,LAPP:ana.LAPP,ZETA:ana.ZETA};
const SF=synFilter(RA.fronts,A,X);
// ---- helpers
const inDom=p=>p[0]>=D.lonMin-0.5&&p[0]<=D.lonMax+0.5&&p[1]>=D.latMin-0.5&&p[1]<=D.latMax+0.5;
const r4=x=>Math.round(x*1e4)/1e4,r3=x=>x==null||x!==x?null:Math.round(x*1e3)/1e3;
function crop(pts,cls,extra){const out=[];let cur=null;pts.forEach((q,i)=>{if(inDom(q.p)){if(!cur){cur={pts:[],cls:[]};out.push(cur);}cur.pts.push(q);cur.cls.push(cls[i]);}else cur=null;});
  return out.filter(o=>o.pts.length>1).map(o=>Object.assign({pts:o.pts.map(q=>({p:[r4(q.p[0]),r4(q.p[1])],nx:r3(q.nx),ny:r3(q.ny),mx:r3(q.mx),my:r3(q.my),fs:r3(q.fs)})),cls:o.cls},extra||{}));}
const bil=(F,lon,lat)=>{const nR=A.nR,nC=A.nC,r=(lat-A.la(0))/(A.la(1)-A.la(0)),c=(lon-A.lo(0))/(A.lo(1)-A.lo(0));if(!(r>=0&&c>=0&&r<=nR-1&&c<=nC-1))return NaN;const r0=Math.min(nR-2,Math.floor(r)),c0=Math.min(nC-2,Math.floor(c)),ty=r-r0,tx=c-c0;
  return(F[r0*nC+c0]*(1-tx)+F[r0*nC+c0+1]*tx)*(1-ty)+(F[(r0+1)*nC+c0]*(1-tx)+F[(r0+1)*nC+c0+1]*tx)*ty;};
const cl=s=>s==null||s!==s?'uncl':s>1.5?'warm':s<-1.5?'cold':'stat';
// RAW OFD: the extracted candidates exactly as detected (no geometry processing), per-vertex type from the front speed
function rawProduct(R){const out=[];R.raw.forEach((F,i)=>{const pts=F.pts.map(q=>{const x=bil(A.tx,q.lon,q.lat),y=bil(A.ty,q.lon,q.lat),m=Math.hypot(x,y)||1;return{p:[q.lon,q.lat],nx:x/m,ny:y/m,mx:-x/m*Math.sign(q.fs||1),my:-y/m*Math.sign(q.fs||1),fs:q.fs};});
  out.push(...crop(pts,pts.map(q=>cl(q.fs)),{id:'r'+i,len:Math.round(F.len)}));});return out;}
const syn=[],synGeo=[],rej=[];
SF.records.forEach(rec=>{const L=RA.fronts[rec.idx],G=RG.fronts[rec.idx];const meta={id:'f'+rec.idx,len:rec.m.len_after_km,conf:L.conf,syn:{accepted:rec.accepted,reasons:rec.reasons,m:rec.m}};
  // trimmed hooks: keep the same sub-range for both wind products
  const first=L.pts.findIndex(q=>q.p===rec.P[0].p),last=first+rec.P.length;const sl=a=>a.slice(first,last);
  if(rec.accepted){syn.push(...crop(sl(L.pts),sl(L.cls),meta));synGeo.push(...crop(sl(G.pts),sl(G.cls),meta));}
  else rej.push(...crop(L.pts,L.cls,meta));});
// ZONE-AWARE (experimental): zones, relations and roles of all finished fronts. Geometry and types are the detector's.
const ZN=zoneAnalyse(RA.fronts,A,X,{K1:PRM.K1,K2:PRM.K2}),zone=[],zoneOff=[];
RA.fronts.forEach((L,i)=>{const z=ZN.fronts[i];(ZN.suppressed.includes(z.id)?zoneOff:zone).push(...crop(L.pts,L.cls,{id:'f'+i,len:Math.round(L.len),conf:L.conf,z:{zone:z.zone,role:z.role,of:z.of}}));});
// CONTINUOUS (experimental): zone-aware fronts joined along the detector's own line where the evidence allows it, smoothed for drawing (<= 25 km).
// k,n = front number and vertex each point comes from (-1 = joined piece), so that types can be mapped back. fs is given only for detected points.
const GC=GEO.build(RA,ZN,X,{K1:PRM.K1,K2:PRM.K2}),cont=[];GC.lines.forEach(l=>{const c=GEO.fill(l.V.map(v=>v.k<0?null:RA.fronts[v.k].cls[v.n]));let cur=null;l.V.forEach((v,i)=>{if(!inDom(v.s)){cur=null;return;}if(!cur){cur={id:l.id,parts:l.parts,len:l.len,shift:l.shift,joins:l.joins,pts:[],cls:[],k:[],n:[]};cont.push(cur);}
  cur.pts.push({p:[r4(v.s[0]),r4(v.s[1])],nx:r3(v.q.nx),ny:r3(v.q.ny),mx:r3(v.q.mx),my:r3(v.q.my),fs:r3(v.q.fs)});cur.cls.push(c[i]);cur.k.push(v.k);cur.n.push(v.n);});});
{const rl=[];let v=ZN.label[0],n=0;for(const x of ZN.label){if(x===v)n++;else{rl.push(v,n);v=x;n=1;}}rl.push(v,n);ZN.label=rl;}
const legacy=[];RL.fronts.forEach((L,i)=>legacy.push(...crop(L.pts,L.cls,{id:'l'+i,len:Math.round(L.len)})));
// class agreement actual vs geostrophic on the accepted geometry
let n=0,agree=0,swap=0;syn.forEach((L,i)=>{const G=synGeo[i];L.cls.forEach((c,k)=>{n++;if(c===G.cls[k])agree++;if((c==='warm'&&G.cls[k]==='cold')||(c==='cold'&&G.cls[k]==='warm'))swap++;});});
const bundle={schema:1,complete:true,kind:'sierra-synoptic-ifs',
  meta:{model:'ECMWF IFS HRES (open data, CC-BY-4.0)',centre:'ECMWF',init:M.init+'Z',valid:M.valid+'Z',step_h:M.step_h,region:P.region,domain:D,
    native_res_deg:M.native_dlat,analysis_res_deg:0.5,analysis_method:'block mean 2x2 of native 0.25 deg',display_res_deg:1.0,
    level:'850 hPa objective thermal fronts (theta_w) - not surface fronts',engine:'OFD v31 (Sansom & Catto method, validated, unchanged)',engine_params:PRM,
    filter:'SYN-0.1 experimental',filter_params:SF.opt,occlusions:'not diagnosed (no vertical data in this bundle)',humidity:M.humidity,
    frozen:process.argv.includes('--frozen'),generated:new Date().toISOString(),build_ms:Date.now()-t0,
    counts:{raw:RA.raw.length,finished:RA.fronts.length,accepted:SF.records.filter(r=>r.accepted).length,zone:RA.fronts.length-ZN.suppressed.length,rejected:SF.records.filter(r=>!r.accepted).length,legacy:RL.fronts.length},
    wind_agreement:{vertices:n,same_type:n?+(agree/n).toFixed(3):null,warm_cold_swapped:n?+(swap/n).toFixed(3):null}},
  grid:{time:[M.valid.slice(0,16)],lats:P.disp.lats,lons:P.disp.lons,elev:P.disp.elev,vars:P.disp.vars},
  products:{raw:rawProduct(RA),syn,synGeo,rej,legacy,zone,zoneOff,cont:cont.filter(l=>l.pts.length>1&&l.k.some(k=>k>=0))}/* a joined piece alone inside the map says nothing */,zones:ZN,geom:{version:'GEOM-0.1',opt:GC.opt,gaps_tested:GC.tested,joined:GC.lines.reduce((s,l)=>s+l.joins.length,0)},
  diag:{about:'exact OFD inputs of this bundle (analysis grid): decode int16 / scale; run OFD.analyse with meta.engine_params',lat:ana.lat,lon:ana.lon,scale:DQ,enc:'int16le-base64',missing:-32768,
    vars:Object.fromEntries(Object.keys(DQ).map(k=>[k,d16(ana[k],DQ[k])]))}};
if(PROV){if(PROV.run!==bundle.meta.init||PROV.valid!==bundle.meta.valid||PROV.step_h!==bundle.meta.step_h)throw new Error('fields and provenance disagree: '+JSON.stringify([PROV.run,PROV.valid,bundle.meta.init,bundle.meta.valid]));bundle.meta.provenance=PROV;}
const run_id=M.init.replace(/[-:T]/g,'').slice(0,10),fname=`${P.region}_f${String(M.step_h).padStart(3,'0')}.json`,dir=path.join(OUTDIR,run_id);fs.mkdirSync(dir,{recursive:true});
const body=JSON.stringify(bundle);fs.writeFileSync(path.join(dir,fname),body);
console.log(JSON.stringify({file:path.join(run_id,fname),bytes:body.length,sha256:crypto.createHash('sha256').update(body).digest('hex'),valid:bundle.meta.valid,step_h:M.step_h,counts:bundle.meta.counts,wind:bundle.meta.wind_agreement}));
for(const r of SF.records)console.error(`${r.accepted?'ACCEPT':'reject'} f${r.idx} ${r.m.len_km}km  ${r.reasons.join(' | ')}`);
