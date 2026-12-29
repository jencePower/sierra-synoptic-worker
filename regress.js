// Reproduction check: engine + filter on the fixed library must give exactly the recorded result.
// usage: node regress.js LIBDIR           compare with baseline.json     node regress.js LIBDIR --record    write it (only for an intended change)
const fs=require('fs'),path=require('path'),zlib=require('zlib'),crypto=require('crypto'),S=require('./score.js');const lib=process.argv[2],rec=process.argv.includes('--record'),bf=path.join(__dirname,'baseline.json');
const B=fs.existsSync(bf)?JSON.parse(fs.readFileSync(bf)):{},N={};let bad=0,n=0;
for(const c of fs.readdirSync(lib).sort()){const d=path.join(lib,c);if(!fs.statSync(d).isDirectory())continue;for(const f of fs.readdirSync(d).filter(f=>f.endsWith('.prep.json.gz')).sort()){const P=S.products(JSON.parse(zlib.gunzipSync(fs.readFileSync(path.join(d,f)))));
  for(const k in P){const id=c+'/'+f.split('.')[0]+'/'+k,h=P[k].length+':'+crypto.createHash('sha256').update(JSON.stringify(P[k])).digest('hex').slice(0,16);N[id]=h;n++;if(!rec&&B[id]!==h){bad++;console.log('DIFFERS',id,'recorded',B[id]||'-','now',h);}}}}
if(rec){fs.writeFileSync(bf,JSON.stringify(N,null,1));console.log('recorded',n);}else{console.log(bad?bad+' of '+n+' differ':'all '+n+' reproduce exactly');process.exit(bad?1:0);}
