// Checks every step file of a run, writes one series file per region (what the website loads first) and, last of all, latest.json.
// usage: node publish.js pubdir RUNID [--frozen] [--stats f.json] [--expect 49] [--regions NAT,EU,NAM]
const fs=require('fs'),path=require('path'),crypto=require('crypto');const av=process.argv.slice(2),[pub,run]=av,frozen=av.includes('--frozen'),opt=k=>{const i=av.indexOf('--'+k);return i<0?null:av[i+1];};
const dir=path.join(pub,run),regions={},ser={};let init=null;const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
// zone IDs that persist through the run: a zone keeps its number while it overlaps its predecessor by 30 % of the smaller one
const {track}=require('./zonetrack.js');track(dir);
require('./typing.js').typeRun(dir);
// multi-level object ids and cyclone ids are experimental: a failure here never blocks the forecast
try{require('./objtrack.js').trackDir(dir);}catch(e){console.log('::warning::multi-level objects: '+String(e&&e.message||e).slice(0,300));}
try{console.log('occlusions 6.1',JSON.stringify(require('./occbuild.js').run(dir)));}catch(e){console.log('::warning::occlusions 6.1: '+String(e&&e.message||e).slice(0,300));}
try{console.log('fusion',require('child_process').execFileSync(process.execPath,[path.join(__dirname,'fusebuild.js'),dir],{encoding:'utf8',maxBuffer:1e7,timeout:1.5e6}));}catch(e){console.log('::warning::fusion: '+String(e&&e.message||e).slice(0,300));}
// (fusion lines carry the V38 types and, since V38.1, the types of FTYPE-0.1 with their own warm side)
// identity of the fronts through the run (V38.4): adds names and history beside the lines; a failure leaves them out and never blocks the forecast
for(const r of new Set(fs.readdirSync(dir).filter(f=>f.endsWith('.vert')).map(f=>f.split('_')[0])))try{console.log('tracks',JSON.stringify(require('./fusetrack.js').run(dir,r)));}catch(e){console.log('::warning::front tracks '+r+': '+String(e&&e.stack||e).slice(0,300));}
for(const f of fs.readdirSync(dir))if(f.endsWith('.ev')||f.endsWith('.fu'))fs.unlinkSync(path.join(dir,f));
for(const f of fs.readdirSync(dir).filter(f=>/^[A-Z]+_f\d{3}\.json$/.test(f)).sort()){const body=fs.readFileSync(path.join(dir,f),'utf8');let b;try{b=JSON.parse(body);}catch(e){throw new Error('corrupt '+f);}
  const m=b.meta;if(b.schema!==1||b.complete!==true||!b.grid||!b.products)throw new Error('incomplete '+f);if(init&&m.init!==init)throw new Error('mixed runs in '+run);init=m.init;
  if(init.replace(/\D/g,'').slice(0,10)!==run)throw new Error(f+' is from run '+init);if(Date.parse(m.valid)!==Date.parse(m.init)+m.step_h*36e5)throw new Error('valid time of '+f);
  const R=m.region,e={step_h:m.step_h,valid:m.valid,file:run+'/'+f,bytes:Buffer.byteLength(body),sha256:sha(body)},lf=f.replace('.json','.lev.gz');
  if(fs.existsSync(path.join(dir,lf))){const l=fs.readFileSync(path.join(dir,lf));e.levels={file:run+'/'+lf,bytes:l.length,sha256:sha(l)};}
  const vf=f.replace('.json','.vert');if(fs.existsSync(path.join(dir,vf))){const l=fs.readFileSync(path.join(dir,vf)),V=JSON.parse(l),bad=V.mlf?require('./multilevel.js').check(V):[];if(bad.length){console.log('::warning::'+vf+' left out: '+bad.slice(0,3).join('; '));fs.unlinkSync(path.join(dir,vf));}else e.vert={file:run+'/'+vf,bytes:l.length,sha256:sha(l)};}
  (regions[R]=regions[R]||{steps:[]}).steps.push(e);
  const S=ser[R]=ser[R]||{schema:1,kind:'sierra-synoptic-ifs-series',complete:true,run:init,region:R,about:'display fields and SYNOPTIC fronts of all steps of one run; everything else is in the step files',lats:b.grid.lats,lons:b.grid.lons,elev:b.grid.elev,steps:[]};
  if(JSON.stringify([S.lats,S.lons])!==JSON.stringify([b.grid.lats,b.grid.lons]))throw new Error('grid changes in '+f);
  const {provenance,engine_params,filter_params,...mm}=m;S.steps.push({meta:mm,time:b.grid.time[0],vars:b.grid.vars,syn:b.products.syn.map(({syn,...l})=>l),zone:b.products.zone,ztype:b.types.lines.map(l=>l.cls),ztl:b.types.lines.map(l=>l.tl),ztid:b.types.lines.map(l=>b.types.tracks.find(t=>t.id===l.id).tid),cont:b.products.cont.map(({k,n,...l})=>Object.assign({},l,{pts:l.pts.map(q=>({p:q.p,nx:q.nx,ny:q.ny})),j:k.map(x=>x<0?1:0).join('')})),ctype:b.types.cont});}
const want=opt('regions')?opt('regions').split(','):Object.keys(regions),n=+opt('expect')||0;if(!want.length)throw new Error('no step files');
for(const R of want)if(!regions[R]||(n&&regions[R].steps.length!==n))throw new Error('region '+R+' has '+(regions[R]?regions[R].steps.length:0)+' of '+n+' steps');
for(const R in ser){const b=JSON.stringify(ser[R]),f=R+'_series.json';fs.writeFileSync(path.join(dir,f),b);regions[R].series={file:run+'/'+f,bytes:Buffer.byteLength(b),sha256:sha(b)};
  // slim start file (V38.4): the map fields only. Older front products are half of the series file and are fetched with a step when somebody asks for them
  const c=JSON.stringify(Object.assign({},ser[R],{kind:'sierra-synoptic-ifs-base',steps:ser[R].steps.map(({meta,time,vars})=>({meta,time,vars}))})),g=R+'_base.json';fs.writeFileSync(path.join(dir,g),c);regions[R].base={file:run+'/'+g,bytes:Buffer.byteLength(c),sha256:sha(c)};}
// what the charts load: the fronts of all steps in one small file
for(const R in regions)try{const o=require('./frontfile.js').build(dir,R);if(o){for(const s of regions[R].steps)if(!s.vert)o.steps.push({h:s.step_h,valid:s.valid,missing:true});o.steps.sort((a,b)=>a.h-b.h);const b=JSON.stringify(o),f=R+'_fronts.json';fs.writeFileSync(path.join(dir,f),b);regions[R].fronts={file:run+'/'+f,bytes:Buffer.byteLength(b),sha256:sha(b)};console.log('fronts',R,o.steps.length,'steps',(b.length/1e6).toFixed(2)+' MB');}}catch(e){console.log('::warning::fronts file '+R+': '+String(e&&e.stack||e).slice(0,300));}
const man={schema:1,kind:'sierra-synoptic-ifs-manifest',model:'ECMWF IFS HRES (open data, CC-BY-4.0)',run:init,complete:true,frozen,published:new Date().toISOString(),stats:opt('stats')?JSON.parse(fs.readFileSync(opt('stats'))):undefined,regions};
const tmp=path.join(pub,'.latest.json.tmp');fs.writeFileSync(tmp,JSON.stringify(man,null,1));fs.renameSync(tmp,path.join(pub,'latest.json'));
console.log('manifest',init,Object.entries(regions).map(([k,v])=>k+' '+v.steps.length+' steps, series '+(v.series.bytes/1e6).toFixed(1)+' MB').join(' | '));
