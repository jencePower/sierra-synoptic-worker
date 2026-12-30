// forecaster systems: lows with the fronts attached to them (directly or through a chain of touching ends), triple points
const T=require('../types.js'),km=(a,b)=>{const v=T.km(a,b);return Math.hypot(v[0],v[1]);};
function systems(b,o){o=Object.assign({low:200,join:120},o||{});const F=b.features.filter(f=>f.type!=='trof'),L=b.centres.filter(c=>c.type==='L');const pd=(p,f)=>{let d=1e9;for(let i=0;i<f.pts.length;i++){d=Math.min(d,km(p,f.pts[i]));if(i){const a=f.pts[i-1],c=f.pts[i];for(const t of[.25,.5,.75])d=Math.min(d,km(p,[a[0]+(c[0]-a[0])*t,a[1]+(c[1]-a[1])*t]));}}return d;},ends=f=>[f.pts[0],f.pts[f.pts.length-1]];
 const touch=F.map((f,i)=>F.map((g,j)=>i!==j&&(ends(f).some(p=>pd(p,g)<=o.join)||ends(g).some(p=>pd(p,f)<=o.join))));
 const tp=[];F.forEach((f,i)=>{if(f.type!=='occl')return;for(const e of ends(f)){const n=F.filter((g,j)=>j!==i&&ends(g).some(p=>km(p,e)<=o.join)).map(g=>g.type),any=F.filter((g,j)=>j!==i&&pd(e,g)<=o.join).map(g=>g.type);const h=x=>any.includes(x);if(h('cold')&&(h('warm')||h('stat'))||h('warm')&&h('stat'))tp.push({p:e,classical:h('cold')&&h('warm'),f:i});}});
 const lows=L.map(l=>{const dir=F.map((f,i)=>pd(l.at,f)<=o.low?i:-1).filter(i=>i>=0),occ=dir.filter(i=>F[i].type==='occl'),sys=new Set(dir);/* one step along occluded fronts only: the triple point side */for(const i of occ)F.forEach((g,j)=>{if(touch[i][j])sys.add(j);});return{at:l.at,p:l.p,direct:dir,sys:[...sys],occ};});
 return{F,lows,tp,pd};}
module.exports={systems,km};
