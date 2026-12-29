// NOAA WPC high-resolution coded surface bulletin -> fronts. Points are 7 digits: latitude (3, tenths N) + longitude (4, tenths W).
// Lines wrap without repeating the keyword. The older low-resolution version (no 7-digit points) is ignored.
const KEY={COLD:'cold',WARM:'warm',STNRY:'stat',OCFNT:'occl',TROF:'trof'},OTHER=['HIGHS','LOWS','HIGH','LOW'];
function parse(text){const out=[];let cur=null,feat=null;
  const done=()=>{if(feat&&feat.pts&&feat.pts.length>1)cur.features.push({type:feat.type,pts:feat.pts});feat=null;};
  for(const line of String(text).split(/\r?\n/)){const w=line.trim().split(/\s+/).filter(Boolean);if(!w.length)continue;
    if(w[0]==='VALID'&&/^\d{6}Z?$/.test(w[1]||'')){if(cur)done();cur={valid:w[1].slice(0,6),features:[]};out.push(cur);continue;}
    if(!cur)continue;
    if(/^(\$\$|NNNN)/.test(w[0])||/^[A-Z]{4}\d{2}$/.test(w[0])){done();cur=null;continue;}
    let k=0;if(KEY[w[0]]){done();feat={type:KEY[w[0]],pts:[]};k=1;}else if(OTHER.includes(w[0])){done();feat={other:true};k=1;}
    if(feat&&feat.pts)for(;k<w.length;k++)if(/^\d{7}$/.test(w[k])){const la=+w[k].slice(0,3)/10,lo=-(+w[k].slice(3)/10);feat.pts.push([lo<-180?lo+360:lo,la]);}}
  if(cur)done();return out.filter(b=>b.features.length);}
// the bulletin valid at an ISO time; the first one wins: the archive lists the newest issue first, so that is the corrected version
function at(text,iso){const d=new Date(iso),v=[d.getUTCMonth()+1,d.getUTCDate(),d.getUTCHours()].map(x=>String(x).padStart(2,'0')).join('');return parse(text).find(b=>b.valid===v)||null;}
module.exports={parse,at};
