// reads a *.lev.gz file (see ifs_levels.py) -> {header, fields:{name:Float32Array(nLat*nLon), row 0 = north}}
const zlib=require('zlib');module.exports=buf=>{const b=zlib.gunzipSync(buf),n=b.readUInt32LE(0),h=JSON.parse(b.slice(4,4+n)),N=h.nLat*h.nLon,out={};let o=4+n;
  for(const f of h.fields){const a=new Float32Array(N);for(let r=0;r<h.nLat;r++){let v=0;for(let c=0;c<h.nLon;c++){const i=r*h.nLon+c;v=(v+((b[o+i]<<8)|b[o+N+i]))<<16>>16;a[i]=v/f.scale;}}out[f.name]=a;o+=2*N;}return{header:h,fields:out};};
