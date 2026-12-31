import evid as E;from evid import *
TR,NA=load('en5?.jl'),load('enam.jl')
for O in(TR,NA):
    for o in O:
        o['tp']=np.array([f['p'] for f in o['F']]).reshape(-1,2);o['tw']=np.array([f['w'] for f in o['F']]);o['L']=[(k,np.array([p[:3] for p in l],float),*ctx(l)) for k in('CONTINUOUS','925 hPa','x700','vort') for l in o['E'][k]]
TR=[o for o in TR if len(o['tp'])];NA=[o for o in NA if len(o['tp'])];ix=SETS['all'];b=res(NA,['CONTINUOUS'],one,[0],.5);print('N America, trained on 65 earlier NOAA dates, tested on 65 others; CONTINUOUS',sc(b)[2].round(3));fold=np.arange(len(TR))%4
for S in(['CONTINUOUS'],['CONTINUOUS','925 hPa'],['vort'],['CONTINUOUS','vort'],['CONTINUOUS','925 hPa','x700','vort']):
    for nm in('thermal','all'):
        ix=SETS[nm];T=(.2,.25,.3,.35,.4);cv=np.zeros((5,len(TR),10))
        for q in range(4):
            f=fit([o for o,k in zip(TR,fold) if k!=q],S,ix,1)
            for a,t in enumerate(T): cv[a][fold==q]=res([o for o,k in zip(TR,fold) if k==q],S,f,ix,t)
        a=int(np.argmax([sc(c)[2][3]+sc(c)[2][1] for c in cv]));r=res(NA,S,fit(TR,S,ix,1),ix,T[a]);p,q,c=sc(r);print('  %-34s %-7s thr %.2f P %s R %s CSI %s d100 %+.3f [%+.3f %+.3f] d250 %+.3f [%+.3f %+.3f]'%('+'.join(S),nm,T[a],p.round(2),q.round(2),c.round(3),c[1]-sc(b)[2][1],*bo(r,b,1),c[3]-sc(b)[2][3],*bo(r,b,3)),flush=True)
