import evid as E;from evid import *
NA,NT=load('enam.jl'),load('enat.jl')
for O in(NA,NT):
    for o in O:
        o['tp']=np.array([f['p'] for f in o['F']]).reshape(-1,2);o['tw']=np.array([f['w'] for f in o['F']]);o['L']=[(k,np.array([p[:3] for p in l],float),*ctx(l)) for k in('CONTINUOUS','925 hPa','x700','vort') for l in o['E'][k]]
NA=[o for o in NA if len(o['tp'])];NT=[o for o in NT if len(o['tp'])];ix=SETS['all'];fold=np.arange(len(De))%4
print('development dates, cross-validated, trees thr .30')
b=res(De,['CONTINUOUS'],one,[0],.5);print('  CONTINUOUS as is',sc(b)[2].round(3))
for S in(['vort'],['CONTINUOUS','vort'],['CONTINUOUS','925 hPa','x700','vort']):
    r=np.zeros((len(De),10))
    for q in range(4): r[fold==q]=res([o for o,k in zip(De,fold) if k==q],S,fit([o for o,k in zip(De,fold) if k!=q],S,ix,1),ix,.3)
    print('  ','+'.join(S),sc(r)[2].round(3),flush=True)
iz,ig8,ig9=K.index('zeta925'),K.index('Gthw850'),K.index('Gthw925');GT=[ig8,ig9]
def rule(a,g):
    def f(Z):
        n=Z.shape[1]//2;return ((Z[:,n+iz]>=a)&(np.fmax(np.nan_to_num(Z[:,n+ig8]),np.nan_to_num(Z[:,n+ig9]))>=g)).astype(float)
    return f
best=max(((sc(res(De,['vort'],rule(a,g),ix,.5))[2][[1,3]].sum(),a,g) for a in(2.5,3.5,4.5,5.5) for g in(0,1.2,1.6,2.0,2.4)));print('simple rule chosen on development dates: 300 km mean vorticity >= %.1f e-5/s, theta_w gradient >= %.1f K/100 km'%best[1:])
for nm,O in(('Europe independent',In),('N America NOAA',NA),('W Atlantic NOAA',NT)):
    b=res(O,['CONTINUOUS'],one,[0],.5);b9=res(O,['925 hPa'],one,[0],.5);print(nm,'CONTINUOUS',sc(b)[2].round(3),'925',sc(b9)[2].round(3))
    tr=De if nm.startswith('Eu') else De+In
    for n,r in(('vorticity lines + simple rule',res(O,['vort'],rule(*best[1:]),ix,.5)),('vorticity lines, vorticity only',res(O,['vort'],rule(best[1],0),ix,.5)),('vorticity lines + all evidence',res(O,['vort'],fit(tr,['vort'],ix,1),ix,.3))):
        p,q,c=sc(r);print('  %-34s P %s R %s CSI %s d100 %+.3f [%+.3f %+.3f] d250 %+.3f [%+.3f %+.3f]'%(n,p.round(2),q.round(2),c.round(3),c[1]-sc(b)[2][1],*bo(r,b,1),c[3]-sc(b)[2][3],*bo(r,b,3)),flush=True)
# where do vorticity lines find what thermal lines miss
t=[];f=fit(De,['vort'],ix,1)
for o in In:
    L=draw(o,['vort'],f,ix,.3);P=np.vstack(L) if L else np.zeros((1,3));d=kmm(o['tp'],P[:,:2]).min(1)
    for x,e in zip(o['F'],d): t.append((x['w'],x['t'],x['pr']['CONTINUOUS'][0],e))
for ty in TY+('unknown',):
    z=[x for x in t if x[1]==ty];W=sum(x[0] for x in z);print(ty,'within 100/250 km: thermal %.2f/%.2f vorticity %.2f/%.2f'%tuple(sum(x[0] for x in z if x[j]<=k)/W for j in(2,3) for k in(100,250)),'| both miss (250) %.2f'%(sum(x[0] for x in z if min(x[2:])>250)/W))
W=sum(x[0] for x in t);print('missed by thermal %.3f, of that found by vorticity %.2f'%(sum(x[0] for x in t if x[2]>250)/W,sum(x[0] for x in t if x[2]>250 and x[3]<=250)/sum(x[0] for x in t if x[2]>250)))
L=[draw(o,['vort'],f,ix,.3) for o in In];print('vorticity lines per chart %.1f mean %d km'%(np.mean([len(l) for l in L]),50*np.mean([len(p) for l in L for p in l])))
