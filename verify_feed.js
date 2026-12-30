// Independent check of a feed, local folder or URL: node verify_feed.js DIR|URL [--expect-run YYYYMMDDHH] [--sample N]
// For every step: checksum; one run; valid = run + step; the source messages (T, q, u, v, gh 850 + MSLP) all say so; fronts found
// again from the bundle's own T, humidity and wind are the published ones; the drawn T and wind match the detector's at this
// time and not at the neighbouring time; series file = step files; level files carry the same run and time.
const fs=require('fs'),path=require('path'),crypto=require('crypto'),OFD=require('./ofd_v31.js'),readLev=require('./levels.js');
const av=process.argv.slice(2),base=av[0],opt=k=>{const i=av.indexOf('--'+k);return i<0?null:av[i+1];},web=/^https?:/.test(base);let err=0,bytes=0;const bad=m=>{err++;console.log('ERROR',m);};
const get=async f=>{if(!web)return fs.readFileSync(path.join(base,f));for(let a=0;;a++)try{const r=await fetch(base.replace(/\/?$/,'/')+f);if(!r.ok)throw new Error('HTTP '+r.status+' '+f);return Buffer.from(await r.arrayBuffer());}catch(e){if(a>3)throw e;await new Promise(z=>setTimeout(z,2000*(a+1)));}};
const sha=b=>crypto.createHash('sha256').update(b).digest('hex'),file=async e=>{const b=await get(e.file);bytes+=b.length;if(b.length!==e.bytes||sha(b)!==e.sha256)bad('checksum '+e.file);return b;};
const NEED=['t850','q850','u850','v850','gh850','msl','sp'];
(async()=>{const man=JSON.parse(await get('latest.json')),rid=man.run.replace(/\D/g,'').slice(0,10);if(!man.complete)bad('manifest not complete');if(opt('expect-run')&&opt('expect-run')!==rid)bad('run '+rid);
 const N=+opt('sample')||0,sum=[];
 for(const R in man.regions){const G=man.regions[R],ser=G.series?JSON.parse(await file(G.series)):null;let prev=null,st={steps:0,fronts:0,dT:0,dTprev:0,dV:0,np:0,prov:0};
  if(ser&&(ser.run!==man.run||ser.steps.length!==G.steps.length))bad(R+' series does not match the manifest');
  for(let i=0;i<G.steps.length;i++){const e=G.steps[i];if(N&&i%Math.ceil(G.steps.length/N)){prev=null;continue;}
   const b=JSON.parse(await file(e)),m=b.meta,id=R+' f'+e.step_h;st.steps++;
   if(m.init!==man.run||m.valid!==e.valid||m.region!==R||Date.parse(m.valid)!==Date.parse(m.init)+e.step_h*36e5||b.grid.time[0]!==m.valid.slice(0,16))bad(id+' run or valid time');if(m.native_res_deg!==.25||m.analysis_res_deg!==.5)bad(id+' resolution');
   const p=m.provenance;if(p){const f=p.messages.map(x=>x.field);if(p.run!==m.init||p.valid!==m.valid||p.step_h!==e.step_h||NEED.some(k=>!f.includes(k)))bad(id+' provenance');else st.prov++;}else if(!man.frozen)bad(id+' has no provenance');
   if(ser){const s=ser.steps[i];if(s.meta.valid!==m.valid||s.meta.init!==m.init||JSON.stringify(s.vars)!==JSON.stringify(b.grid.vars)||JSON.stringify(s.syn)!==JSON.stringify(b.products.syn.map(({syn,...l})=>l)))bad(id+' series differs from step file');}
   // fronts again from the published detector inputs
   const D=b.diag,nR=D.lat.length,nC=D.lon.length,V={};for(const k of['T','RH','U','V']){const q=Buffer.from(D.vars[k],'base64'),a=new Int16Array(q.buffer.slice(q.byteOffset,q.byteOffset+q.length));V[k]=D.lat.map((_,r)=>Array.from(a.slice(r*nC,r*nC+nC),v=>v===-32768?null:v/D.scale[k]));}
   const P=OFD.params(m.engine_params.st,{over:m.engine_params});P.lab=true;const A=OFD.analyse({lat:D.lat,lon:D.lon,T:V.T,RH:V.RH,U:V.U,V:V.V},P);
   if(A.raw.length!==m.counts.raw||A.fronts.length!==m.counts.finished)bad(id+' detection not reproduced');const r4=x=>Math.round(x*1e4)/1e4,S=new Set(A.fronts.flatMap(f=>f.pts.map((q,k)=>r4(q.p[0])+','+r4(q.p[1])+','+f.cls[k])));
   for(const L of b.products.syn)L.pts.forEach((q,k)=>{if(!S.has(q.p[0]+','+q.p[1]+','+L.cls[k]))bad(id+' published front point not in the detection');});st.fronts+=b.products.syn.length;
   if(b.products.zone){for(const L of b.products.zone)L.pts.forEach((q,k)=>{if(!S.has(q.p[0]+','+q.p[1]+','+L.cls[k]))bad(id+' zone-aware front point not in the detection');});const n=new Set([...b.products.zone,...b.products.zoneOff].map(l=>l.id)),off=new Set(b.zones.suppressed);if([...n].some(i=>!b.zones.fronts.some(f=>f.id===i))||b.products.zone.some(l=>off.has(l.id)))bad(id+' zone product inconsistent');if(b.zones.zones.some(z=>!z.tid))bad(id+' zones not tracked');if(b.types){const t=b.types;if(t.lines.length!==b.products.zone.length||t.lines.some((l,k)=>l.id!==b.products.zone[k].id||l.cls.length!==b.products.zone[k].pts.length||/[^cwsu]/.test(l.cls)||l.old!==b.products.zone[k].cls.map(c=>c==='uncl'?'u':c[0]).join(''))||t.off.length!==b.products.zoneOff.length)bad(id+' types do not fit the fronts');if(ser&&JSON.stringify(ser.steps[i].ztype)!==JSON.stringify(t.lines.map(l=>l.cls)))bad(id+' type series differs');}
    if(ser&&JSON.stringify(ser.steps[i].zone)!==JSON.stringify(b.products.zone))bad(id+' zone series differs');}
   // drawn fields against detector fields
   const g=b.grid,cmp=(X,v,f)=>{let n=0,s=0;g.lats.forEach((la,r)=>g.lons.forEach((lo,c)=>{const a=Math.round((la-D.lat[0])/(D.lat[1]-D.lat[0])),o=Math.round((lo-D.lon[0])/(D.lon[1]-D.lon[0])),x=X[a]&&X[a][o],y=f(r*g.lons.length+c);if(x!=null&&y!=null){n++;s+=Math.abs(x-y);}}));return s/n;};
   const tv=k=>g.vars.temperature_850hPa[k],uv=k=>{const s=g.vars.wind_speed_850hPa[k],d=g.vars.wind_direction_850hPa[k];return s==null||d==null?null:-s*.514444*Math.sin(d*Math.PI/180);},a=cmp(V.T,0,tv),w=cmp(V.U,0,uv);
   st.dT+=a;st.dV+=w;if(a>1||w>1.5)bad(id+' drawn T or wind does not match the detector input: '+a.toFixed(2)+' K, '+w.toFixed(2)+' m/s');if(prev){const q=cmp(prev,0,tv);st.dTprev+=q;st.np++;if(q<=a)bad(id+' drawn T fits the previous time better');}prev=V.T;
   if(e.levels){const l=readLev(await file(e.levels)),h=l.header;if(h.run!==man.run||h.valid!==e.valid||h.fields.length!==17+2)bad(id+' level file: '+h.run+' '+h.valid+' '+h.fields.length+' fields');
    let n=0,s=0;const pm=g.vars.pressure_msl;g.lats.forEach((la,r)=>g.lons.forEach((lo,c)=>{const a=Math.round((h.lat0-la)/h.d),o=Math.round((lo-h.lon0)/h.d);n++;s+=Math.abs(l.fields.msl[a*h.nLon+o]/100-pm[r*g.lons.length+c]);}));if(s/n>.5)bad(id+' drawn MSLP differs from the source: '+(s/n).toFixed(2)+' hPa');st.dP=(st.dP||0)+s/n;}
   else if(!man.frozen)bad(id+' has no level file');}
  sum.push(`${R}: ${st.steps} steps, ${st.fronts} fronts reproduced, provenance ${st.prov}/${st.steps}, drawn vs detector T ${(st.dT/st.steps).toFixed(2)} K (previous step ${st.np?(st.dTprev/st.np).toFixed(2):'-'} K), wind u ${(st.dV/st.steps).toFixed(2)} m/s, MSLP ${st.dP==null?'-':(st.dP/st.steps).toFixed(2)} hPa`);}
 console.log('feed run',man.run,man.frozen?'FROZEN':'live',(bytes/1e6).toFixed(1)+' MB read');sum.forEach(s=>console.log(' ',s));console.log(err?err+' ERRORS':'VERIFIED');process.exit(err?1:0);})().catch(e=>{console.log('ERROR',e.message);process.exit(1);});
