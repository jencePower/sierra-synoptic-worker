// Object ids (MLF-0.1) that persist through one run. Reads and rewrites the .vert files before they are hashed and published.
// An object = the same boundary at 925, 850 and 700 hPa; links remember the previous step. usage: node objtrack.js DIR
const fs=require('fs'),path=require('path'),ML=require('./multilevel.js'),T=require('./types.js'),SY=require('./systems.js');
function trackDir(dir){const R={};for(const f of fs.readdirSync(dir)){const m=/^([A-Z]+)_f(\d{3})\.vert$/.exec(f);if(m)(R[m[1]]=R[m[1]]||[]).push([+m[2],path.join(dir,f)]);}
  for(const r in R){let prev=null;const st={next:1,last:new Map()};for(const[h,f]of R[r].sort((a,b)=>a[0]-b[0])){const v=JSON.parse(fs.readFileSync(f,'utf8'));if(!v.mlf)continue;const fr={},ix={};for(const k of ML.LV3){ix[k]=new Map();fr[k]=v.lev[k].map((l,i)=>{if(!ix[k].has(l.id))ix[k].set(l.id,i);return{pts:l.pts.map(q=>({p:[q[0],q[1]],nx:q[2],ny:q[3]})),st:l.st};});}
      const links=v.links.map(l=>Object.assign({},l,{i:ix[l.lo].get(l.i),j:ix[l.up].get(l.j)})).filter(l=>l.i!=null&&l.j!=null);if(prev&&h-prev.h>6)prev=null;
      const cur={h,fr};cur.obj=ML.objects(fr,links,null,ML.memory(prev,cur,T));const id=ML.trackObjects(prev,cur,T,st);v.objects=cur.obj.list.map(x=>{const t=id.get(x.id);return{oid:t.oid,since:t.h0,kind:ML.structure(x.m,fr),lev:ML.LV3.filter(k=>x.m.some(q=>q[0]===k)),km:Math.max(...x.m.map(([k,i])=>v.lev[k][i].len))};}).sort((a,b)=>a.oid-b.oid);
      for(const k of ML.LV3)v.lev[k].forEach((l,i)=>{l.oid=id.get(cur.obj.of(k,i)).oid;});
      const by={};for(const k of ML.LV3)by[k]=new Map(v.lev[k].map(l=>[l.id,l.oid]));
      /* surface and elevated lines carry the id of the object they belong to: that of the 925 hPa front, else of the 850 hPa front above */
      const mode=a=>{const m=new Map();for(const x of a)if(x!=null)m.set(x,(m.get(x)||0)+1);const e=[...m].sort((p,q)=>q[1]-p[1])[0];return e?e[0]:null;};
      for(const l of v.mlf.lines)l.oid=mode(l.f.map(x=>by['925'].get(x)))??mode(l.up.map(x=>by['850'].get(x)));for(const l of v.mlf.elevated)l.oid=by['850'].get(l.f)??null;
      v.object_version='MLF-0.1';v.object_opt={share:.5,shareKept:.1,side:.3,sideKm:500};fs.writeFileSync(f,JSON.stringify(v));prev=cur;}
    /* cyclones: ids, tendency, support in time and history need the whole run */
    try{const A=R[r].map(([h,f])=>({h,f,v:JSON.parse(fs.readFileSync(f,'utf8'))})).filter(x=>x.v.sys),W=A.map(x=>({h:x.h,sys:x.v.sys}));if(W.length){SY.trackRun(W);for(const x of A)fs.writeFileSync(x.f,JSON.stringify(x.v));}}
    catch(e){console.log('::warning::cyclone tracking '+r+': '+String(e&&e.message||e).slice(0,200));for(const[,f]of R[r]){const v=JSON.parse(fs.readFileSync(f,'utf8'));if(v.sys){delete v.sys;fs.writeFileSync(f,JSON.stringify(v));}}}}}
module.exports={trackDir};if(require.main===module)trackDir(process.argv[2]);
