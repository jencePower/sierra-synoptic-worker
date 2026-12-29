import json,sys,math,numpy as np,matplotlib;matplotlib.use('Agg');import matplotlib.pyplot as plt
B=json.load(open(sys.argv[1]));g=B['grid'];la=np.array(g['lats']);lo=np.array(g['lons']);sh=(len(la),len(lo))
T=np.array([np.nan if v is None else v for v in g['vars']['temperature_850hPa']]).reshape(sh);P=np.array([np.nan if v is None else v for v in g['vars']['pressure_msl']]).reshape(sh)
C={'warm':'#e0392f','cold':'#2b6fe0','stat':'#a24de0','uncl':'#888','occl':'#a24de0'}
prods=[('raw','RAW OFD'),('syn','SYNOPTIC (actual wind)'),('synGeo','SYNOPTIC (geostrophic)'),('legacy','LEGACY v31 on IFS 4° points')]
fig,axs=plt.subplots(2,2,figsize=(18,12))
for ax,(k,t) in zip(axs.flat,prods):
    ax.pcolormesh(lo,la,T,cmap='RdYlBu_r',vmin=-15,vmax=15,shading='nearest');cs=ax.contour(lo,la,P,levels=np.arange(940,1060,4),colors='k',linewidths=.5);ax.clabel(cs,fontsize=7,fmt='%d')
    for F in B['products'][k]:
        p=F['pts']
        for i in range(len(p)-1):ax.plot([p[i]['p'][0],p[i+1]['p'][0]],[p[i]['p'][1],p[i+1]['p'][1]],color=C[F['cls'][i]],lw=2.6)
    if k=='syn':
        for F in B['products']['rej']:
            xs=[q['p'][0] for q in F['pts']];ys=[q['p'][1] for q in F['pts']];ax.plot(xs,ys,'--',color='#b06cff',lw=1.6)
            ax.text(xs[len(xs)//2],ys[len(ys)//2],F['syn']['reasons'][0].split('(')[0].strip(),fontsize=7,color='k',bbox=dict(fc='w',alpha=.7,lw=0))
    d=B['meta']['domain'];ax.set_xlim(d['lonMin'],d['lonMax']);ax.set_ylim(d['latMin'],d['latMax']);ax.set_aspect(1/math.cos(math.radians((d['latMin']+d['latMax'])/2)));ax.set_title(f"{t} — {len(B['products'][k])} lines",fontsize=13)
m=B['meta'];fig.suptitle(f"{m['model']} · run {m['init']} · valid {m['valid']} (+{m['step_h']:.0f} h) · {m['region']} · 850 hPa θw fronts on 0.5° · shading T850 1° display grid",fontsize=12)
fig.tight_layout();fig.savefig(sys.argv[2],dpi=65)
