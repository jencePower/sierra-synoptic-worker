import evid as E;from evid import *
NA,NT=load('enam.jl'),load('enat.jl')
for O in(NA,NT):
    for o in O:
        o['tp']=np.array([f['p'] for f in o['F']]).reshape(-1,2);o['tw']=np.array([f['w'] for f in o['F']]);o['L']=[(k,np.array([p[:3] for p in l],float),*ctx(l)) for k in('CONTINUOUS','RAW OFD','925 hPa','x700','vort') for l in o['E'][k]]
NA=[o for o in NA if len(o['tp'])];NT=[o for o in NT if len(o['tp'])];ix=SETS['all'];S4=['CONTINUOUS','925 hPa','x700','vort']
print('sources, Europe independent, all evidence, trees thr .30');b=res(In,['CONTINUOUS'],one,[0],.5)
for S in(['CONTINUOUS','vort'],['CONTINUOUS','x700'],['CONTINUOUS','925 hPa','vort'],['CONTINUOUS','x700','vort'],['vort'],S4):
    r=res(In,S,fit(De,S,ix,1),ix,.3);p,q,c=sc(r);print('  %-36s P %s R %s CSI %s d100 %+.3f d250 %+.3f'%('+'.join(S),p.round(2),q.round(2),c.round(3),c[1]-sc(b)[2][1],c[3]-sc(b)[2][3]),flush=True)
for nm,O in(('N America, NOAA',NA),('W Atlantic, NOAA',NT)):
    b1=res(O,['CONTINUOUS'],one,[0],.5);b2=res(O,['925 hPa'],one,[0],.5);print(nm,'CONTINUOUS',sc(b1)[2].round(3),'925',sc(b2)[2].round(3))
    for tree,t in((1,.3),(0,.35)):
        for nmx in('thermal','all'):
            x=SETS[nmx];r=res(O,S4,fit(De+In,S4,x,tree),x,t);p,q,c=sc(r);print('  trained on DWD Europe only, %-7s %s P %s R %s CSI %s | vs CONTINUOUS d100 %+.3f [%+.3f %+.3f] d250 %+.3f [%+.3f %+.3f]'%(nmx,'trees' if tree else 'logistic',p.round(2),q.round(2),c.round(3),c[1]-sc(b1)[2][1],*bo(r,b1,1),c[3]-sc(b1)[2][3],*bo(r,b1,3)),flush=True)
# pieces and mean length, as fragmentation
f=fit(De,S4,ix,1);L=[draw(o,S4,f,ix,.3) for o in In];print('Europe: lines per chart %.1f mean length %d km; CONTINUOUS %.1f, %d km'%(np.mean([len(l) for l in L]),50*np.mean([len(p) for l in L for p in l]),np.mean([sum(l[0]=='CONTINUOUS' for l in o['L']) for o in In]),50*np.mean([len(l[1]) for o in In for l in o['L'] if l[0]=='CONTINUOUS'])))
