// VERTICAL (experimental): node vertbuild.js prep.json REGION_fNNN.lev.gz out.json   One step, one region; read by Front Lab / VERTICAL only.
// Fronts at 925, 850 and 700 hPa and 1 km above ground, their association, surface estimate, and the fields for cross-sections.
const fs=require('fs'),V=require('./vertical.js'),RL=require('./levels.js'),S=require('./score.js'),ML=require('./multilevel.js');
const[pf,lf,of]=process.argv.slice(2),P=JSON.parse(fs.readFileSync(pf)),L=RL(fs.readFileSync(lf)),a=P.ana,D=P.domain,H=L.header,iso=s=>Date.parse(s.replace(/Z?$/,'Z'));
if(iso(H.run)!==iso(P.meta.init)||H.step_h!==P.meta.step_h||H.region!==P.region)throw new Error('level file and 850 hPa fields are from different runs or times');
const M=V.analyse(a,L,S.PRM),SF=V.surface(M,a,S.PRM),r3=x=>x===x&&x!=null?Math.round(x*1e3)/1e3:null,r2=x=>x===x&&x!=null?+x.toFixed(2):null,inD=p=>p[0]>=D.lonMin-.5&&p[0]<=D.lonMax+.5&&p[1]>=D.latMin-.5&&p[1]<=D.latMax+.5;
const C={deep:'D',low:'L',elevated:'E',single:'S',terrain:'T',amb:'A','amb-up':'B',shallow:'s'};
const crop=(id,pts,cls,ex)=>{const o=[];let c=null;pts.forEach((q,i)=>{if(!inD(q.p)){c=null;return;}if(!c){c={id,pts:[],cls:''};for(const k in ex)c[k]=typeof ex[k]==='string'?'':[];o.push(c);}c.pts.push([r3(q.p[0]),r3(q.p[1]),r3(q.nx),r3(q.ny)]);c.cls+=cls[i][0];for(const k in ex)typeof ex[k]==='string'?c[k]+=ex[k][i]:c[k].push(ex[k][i]);});return o.filter(l=>l.pts.length>1);};
const lev={};for(const k of['925','850','700','agl','s2'])lev[k]=M.D[k].fronts.flatMap((f,i)=>crop(i,f.pts,f.cls,k==='850'?{st:M.cls850[i].map(c=>C[c]).join('')}:k==='925'?{st:M.cls925[i].map(c=>c==='shallow'?'s':C[c]).join('')}:{}).map(l=>k==='agl'||k==='s2'?l:Object.assign(l,{sid:M.sid(k,i),len:Math.round(f.len)})));
/* structures seen inside the map, numbered from west to east */
const ids=new Map();for(const k of['925','850','700'])for(const l of lev[k]){const x=l.pts[l.pts.length>>1][0];if(!ids.has(l.sid)||ids.get(l.sid)>x)ids.set(l.sid,x);}const num=new Map([...ids].sort((x,y)=>x[1]-y[1]).map((e,i)=>[e[0],i+1]));for(const k of['925','850','700'])for(const l of lev[k])l.sid=num.get(l.sid);
const shown={};for(const k of['925','850','700'])shown[k]=new Set(lev[k].map(l=>l.id));
const links=M.links.filter(l=>shown[l.lo].has(l.i)&&shown[l.up].has(l.j)).map(l=>({lo:l.lo,up:l.up,i:l.i,j:l.j,s:l.s,spread:l.spread,dz:l.dz,slope:l.slope,share:l.share,coh:l.coh,ev:l.ev,
  c:[M.D[l.lo].fronts[l.i].pts[(l.from[0]+l.from[1])>>1].p,(()=>{const m=(l.lo==='925'?M.low:M.high).pts[l.i],n=(l.from[0]+l.from[1])>>1,q=m[n].j===l.j?m[n]:m[l.from[0]];return M.D[l.up].fronts[l.j].pts[q.k].p;})()].map(p=>p.map(r3))}));
/* fields: domain + 6 deg, 0.5 deg theta_w (0.01 K), 1 deg heights */
const{lat,lon,nC}=M.LV,rr=lat.map((v,i)=>i).filter(i=>lat[i]<=D.latMax+6&&lat[i]>=D.latMin-6),cc=lon.map((v,i)=>i).filter(i=>lon[i]>=D.lonMin-6&&lon[i]<=D.lonMax+6),enc=(F,s,off,st)=>{const a=[];for(let r=0;r<rr.length;r+=st)for(let c=0;c<cc.length;c+=st){const v=F[rr[r]*nC+cc[c]];a.push(v===v&&v!=null?Math.round((v-off)*s):-32768);}return Buffer.from(Int16Array.from(a).buffer).toString('base64');};
const o={schema:1,complete:true,kind:'sierra-synoptic-vertical',version:M.version,surface_version:SF.version,run:P.meta.init+'Z',valid:P.meta.valid+'Z',step_h:P.meta.step_h,region:P.region,thresholds:V.LEVEL_K,def:V.VDEF,lev,links,
  sfc:SF.lines.flatMap(l=>crop(l.id,l.pts,l.cls,{ev:l.ev.join('')}).map(x=>Object.assign(x,{src:l.src}))),
  grid:{lat0:lat[rr[0]],lon0:lon[cc[0]],d:.5,nR:rr.length,nC:cc.length,hs:2,enc:'int16le-base64',off:280,scale:100,missing:-32768,tw:Object.fromEntries(['s2','925','850','700'].map(k=>[k,enc(M.LV.W[k],100,280,1)])),z:{925:enc(L.fields.gh925,2,0,2),850:enc(M.z[850],2,0,2),700:enc(L.fields.gh700,2,0,2),gnd:enc(Float32Array.from(a.OROG,v=>v==null?0:v),2,0,2)}}};
/* multi-level product (MLF-0.1): surface estimate with marked weak sections, and the elevated fronts. o per point: d detected, j joins, e extends, w weak alone, s same front followed over low ground */
const Q=ML.consolidate(M,a,S.PRM),above=q=>{if(q.src!=='925'||q.f<0)return-1;const m=M.low.pts[q.f][q.n];return m.j!=null?m.j:-1;};
o.mlf={version:Q.version,opt:Q.opt,lines:Q.lines.flatMap(l=>crop(l.id,l.pts,l.pts.map(q=>q.c||'u'),{o:l.pts.map(q=>q.o).join(''),src:l.pts.map(q=>q.src==='agl'?'h':'9').join(''),f:l.pts.map(q=>q.src==='925'?q.f:-1),up:l.pts.map(above)})),
  elevated:Q.elevated.flatMap(l=>crop(l.id,l.pts,l.cls,{}).map(x=>Object.assign(x,{f:l.f,from:l.from,up:l.up})))};
/* cyclones and occlusions (SYS-0.1): a failure leaves only this part out */
try{const SY=require('./systems.js'),LS={deep:'D',low:'L',elevated:'E',single:'S',terrain:'T',amb:'A','amb-up':'B'},fr=Object.fromEntries(ML.LV3.map(k=>[k,M.D[k].fronts.map((f,i)=>({pts:f.pts,st:k==='850'?M.cls850[i].map(c=>LS[c]).join(''):''}))])),OB=ML.objects(fr,M.links),deep=OB.list.filter(x=>ML.structure(x.m,fr)==='deep').flatMap(x=>x.m.filter(m=>m[0]!=='700').flatMap(([k,i])=>fr[k][i].pts.map(q=>q.p)));
  o.sys=SY.pack(SY.diagnose(M,L.fields.msl,deep),M,Q.lines,inD);}catch(e){console.error('systems: '+(e&&e.message||e));}
/* fields for the occlusions of the whole run (occbuild.js), removed before publication */
try{require('./occbuild.js').save(of.replace(/\.vert$/,'')+'.ev',M,L.fields.msl,{run:o.run,step_h:o.step_h,domain:D});}catch(e){console.error('occlusion fields: '+(e&&e.message||e));}
/* fields for the combined evidence engine (fusebuild.js), removed before publication */
try{const FU=require('./fusion.js');fs.writeFileSync(of.replace(/\.vert$/,'')+'.fu',FU.pack(FU.step(M,L,a,{run:o.run,step_h:o.step_h,domain:D})));}catch(e){console.error('fusion fields: '+(e&&e.message||e));}
const body=JSON.stringify(o);fs.writeFileSync(of,body);console.log(JSON.stringify({bytes:body.length,fronts:Object.fromEntries(Object.entries(lev).map(([k,v])=>[k,v.length])),links:links.length,sfc:o.sfc.length}));
