// Adds the type diagnostics (types.js), front tracks and the experimental significance score to the step bundles of one run.
// Runs after all steps are built, because movement and tendency need the neighbouring steps. Reads the detector's own inputs from the bundles.
const fs=require('fs'),path=require('path'),OFD=require('./ofd_v31.js'),T=require('./types.js');
const dec=(D,k)=>{const nR=D.lat.length,nC=D.lon.length,q=Buffer.from(D.vars[k],'base64'),a=new Int16Array(q.buffer.slice(q.byteOffset,q.byteOffset+q.length)),s=D.scale[k];return D.lat.map((_,r)=>Array.from(a.subarray(r*nC,r*nC+nC),v=>v===-32768?null:v/s));};
function frame(b){const D=b.diag,m=b.meta,p=OFD.params(m.engine_params.st,{over:m.engine_params});p.lab=true;const I={lat:D.lat,lon:D.lon,T:dec(D,'T'),RH:dec(D,'RH')},A=OFD.analyse(Object.assign({U:dec(D,'U'),V:dec(D,'V')},I),p),B=OFD.analyse(Object.assign({U:dec(D,'UG'),V:dec(D,'VG')},I),p);
  if(A.fronts.length!==m.counts.finished)throw new Error('typing: detection not reproduced at +'+m.step_h);return{h:m.step_h,A:A.A,Ug:B.A.U,Vg:B.A.V,geoCls:B.fronts.map(f=>f.cls),fronts:A.fronts.map((f,i)=>({id:'f'+i,pts:f.pts,cls:f.cls,len:f.len}))};}
const r1=v=>v===v&&v!=null?Math.round(v*10)/10:null,r2=v=>v===v&&v!=null?Math.round(v*100)/100:null,r4=x=>Math.round(x*1e4)/1e4,L1=c=>c==='uncl'?'u':c[0];
/* persistent front tracks: one to one, largest shared length first; at least 30 % of the smaller front */
function tracks(fr,prev,M,st){const L=prev?T.links(fr.fronts,prev.fronts,M):[],out=fr.fronts.map(()=>({tid:null,age:0,ev:[]}));if(!prev)out.forEach(t=>{t.tid=st.next++;});else{const ua=new Set(),ub=new Set();
    for(const l of L.filter(l=>Math.max(l.fi,l.fj)>=.3).sort((a,b)=>b.n-a.n)){if(ua.has(l.i)||ub.has(l.j))continue;ua.add(l.i);ub.add(l.j);out[l.i].tid=st.last[l.j].tid;out[l.i].age=st.last[l.j].age+1;}
    out.forEach((t,i)=>{const b=L.filter(l=>l.i===i&&l.fi>=.2);if(t.tid==null){t.tid=st.next++;t.ev.push(b.length?'split from T'+st.last[b.sort((x,y)=>y.n-x.n)[0].j].tid:'formed');}const o=b.filter(l=>st.last[l.j].tid!==t.tid);if(o.length&&t.age)t.ev.push('merged with '+o.map(l=>'T'+st.last[l.j].tid).join(', '));});
    st.gone=st.last.filter((t,j)=>!L.some(l=>l.j===j)).map(t=>t.tid);}st.last=out;return{t:out,L};}
/* significance: how much front this is, not how sure the detection is. Mean of 0..1 magnitudes relative to fixed physical scales.
   Length is left out on purpose: short fronts are not less real, and on independent cases length said nothing about what forecasters draw.
   Diagnostic only: it separates drawn from undrawn fronts weakly (AUC about 0.6), so nothing may be hidden with it yet. */
const SIGN={contrast:[2,10],gradient:[.8,2.8],support:[0,1],age:[0,24]};
function significance(z,age){const n=(v,[a,b])=>v==null?null:Math.max(0,Math.min(1,(v-a)/(b-a))),q={contrast:n(z.contrast,SIGN.contrast),gradient:n(z.peakG,SIGN.gradient),support:n(((z.trough||0)+(z.shear||0))/2,SIGN.support),age:n(age,SIGN.age)},v=Object.values(q).filter(x=>x!=null);return{s:r2(v.reduce((a,b)=>a+b,0)/v.length),parts:Object.fromEntries(Object.entries(q).map(([k,x])=>[k,r2(x)]))};}
function typeRun(dir){const R={};for(const f of fs.readdirSync(dir)){const m=/^([A-Z]+)_f(\d{3})\.json$/.exec(f);if(m)(R[m[1]]=R[m[1]]||[]).push([+m[2],path.join(dir,f)]);}
  for(const r in R){const S=R[r].sort((a,b)=>a[0]-b[0]),st={next:1,last:[]},F=[];const get=i=>i<0||i>=S.length?null:F[i]||(F[i]=frame(JSON.parse(fs.readFileSync(S[i][1],'utf8'))));
    for(let i=0;i<S.length;i++){const b=JSON.parse(fs.readFileSync(S[i][1],'utf8')),W=[get(i-1),get(i),get(i+1)];/* only true neighbours: at most 6 h away */if(W[0]&&W[1].h-W[0].h>6)W[0]=null;if(W[2]&&W[2].h-W[1].h>6)W[2]=null;
      const fr=W[1],D=T.diagnose(W,1),tr=tracks(fr,W[0],D.back,st),C=fr.fronts.map((f,k)=>T.classify(D.pts[k],f.len/Math.max(1,f.pts.length-1))),at=new Map();fr.fronts.forEach((f,k)=>f.pts.forEach((q,n)=>at.set(f.id+'|'+r4(q.p[0])+','+r4(q.p[1]),[k,n])));
      const line=l=>{const o={id:l.id,cls:'',old:'',geo:'',wind:[],gw:[],track:[],trend:[],adv:[],dth:[],F:[],bend:[],ag:'',nt:''};for(const q of l.pts){const h=at.get(l.id+'|'+q.p[0]+','+q.p[1]);if(!h)throw new Error('typing: point of '+l.id+' not found');const[k,n]=h,d=D.pts[k][n],c=C[k],w=c.why[n];o.cls+=L1(c.cls[n]);o.old+=L1(fr.fronts[k].cls[n]);o.geo+=L1(fr.geoCls[k][n]);
          o.wind.push(r1(d.wind));o.gw.push(r1(d.geo));o.track.push(r1(d.track));o.trend.push(r1(d.trend));o.adv.push(r1(d.adv));o.dth.push(r1(d.dth));o.F.push(r2(d.F));o.bend.push(Math.round(d.bend)||0);o.ag+=w.conflict?'x':w.of&&w.agree===w.of?'a':'p';o.nt+=d.track===d.track?'.':({"line runs along the gradient":'g',"no counterpart":'n',ambiguous:'a',"not mutual":'m',"isolated match":'i'})[d.why]||'-';}return o;};
      const zf=new Map(b.zones.fronts.map(z=>[z.id,z]));
      b.types={version:'TYPE-0.1',opt:T.CLASS_DEFAULTS,centred:!!(W[0]&&W[2]),lines:b.products.zone.map(line),off:b.products.zoneOff.map(line),tracks:fr.fronts.map((f,k)=>({id:f.id,tid:tr.t[k].tid,h:tr.t[k].age*3,ev:tr.t[k].ev,sig:significance(zf.get(f.id),tr.t[k].age*3)})),ended:st.gone||[]};
      fs.writeFileSync(S[i][1],JSON.stringify(b));F[i-1]=undefined;}}}
module.exports={typeRun,significance,frame,tracks,SIGN};
if(require.main===module)typeRun(process.argv[2]);
