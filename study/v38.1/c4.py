from cl import *;import sys,c2h
r=sys.argv[1];O=load(r+'.jl');[c2h.match(o) for o in O];OLD=('comb','trk','old','odia');ix=ALL if r=='nat' else [IX[n] for h in G if h not in OLD for n in G[h]]
y0=XY(O)[1];n={t:(y0==t).sum() for t in set(y0)};print(r,n);c=np.array(cv(O,lambda:M(ix,.005)));P0=[[ [l['P'] for l in S] for S in o['S']] for o in O]
for a in(0,.25,.5,.75):
    b=np.array([(np.mean(list(n.values()))/n[t])**a for t in c])
    for o,p in zip(O,P0):
        for S,q in zip(o['S'],p):
            for l,z in zip(S,q): z=z*b;l['P']=z/z.sum(1,keepdims=True)
    c2h.run(O,.5,2,2)
    def f(o,l,t=.35):
        y=c[l['Y']].astype('<U5');p=c2h.soft(l)[np.arange(len(y)),l['Y']];X=l['x'];bad=np.isin(y,['cold','warm'])&((X[:,IX['rel']]<.5)|(X[:,IX['conT']]<1.5));y[bad|(p<t)]='uncl';return y
    x=evalt(O,f);show(' rare types weighted ^%.2f'%a,x);R=list(x['rec'].values());print('    mean recall %.3f, mean F %.3f'%(np.mean(R),np.mean([2*p*q/max(p+q,1e-9) for p,q in zip(x['rec'].values(),x['pr'].values())])))
