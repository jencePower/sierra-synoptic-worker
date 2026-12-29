// Atomic publication: verify every step file of a run, then (and only then) replace latest.json.
// usage: node publish.js pubdir RUNID [--frozen]
const fs=require('fs'),path=require('path'),crypto=require('crypto');const [pub,run]=process.argv.slice(2),frozen=process.argv.includes('--frozen');
const dir=path.join(pub,run),regions={};let init=null;
for(const f of fs.readdirSync(dir).filter(f=>/^[A-Z]+_f\d{3}\.json$/.test(f)).sort()){const body=fs.readFileSync(path.join(dir,f),'utf8');let b;try{b=JSON.parse(body);}catch(e){throw new Error('corrupt '+f);}
  if(b.schema!==1||b.complete!==true||!b.grid||!b.products)throw new Error('incomplete '+f);if(init&&b.meta.init!==init)throw new Error('mixed runs in '+run);init=b.meta.init;
  const R=b.meta.region;(regions[R]=regions[R]||{steps:[]}).steps.push({step_h:b.meta.step_h,valid:b.meta.valid,file:run+'/'+f,bytes:Buffer.byteLength(body),sha256:crypto.createHash('sha256').update(body).digest('hex')});}
if(!Object.keys(regions).length)throw new Error('no step files');
const man={schema:1,kind:'sierra-synoptic-ifs-manifest',model:'ECMWF IFS HRES (open data, CC-BY-4.0)',run:init,complete:true,frozen,published:new Date().toISOString(),regions};
const tmp=path.join(pub,'.latest.json.tmp');fs.writeFileSync(tmp,JSON.stringify(man,null,1));fs.renameSync(tmp,path.join(pub,'latest.json'));
console.log(JSON.stringify(man,null,1));
