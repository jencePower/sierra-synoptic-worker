from cl import *;import sys
import c2h
r=sys.argv[1];O=load(r+'.jl')
if r=='eu': O=[o for o in O if o['valid'][5:7]!='09']
for o in O: c2h.match(o)
OLD=('comb','trk','old','odia');V={'all':ALL,'no older classifier':[IX[n] for h in G if h not in OLD for n in G[h]],'nor SYSTEMS occlusions':[IX[n] for h in G if h not in OLD for n in G[h] if n not in('occA','occB','occO')]}
def stab(Y):
    a=b=0
    for o in O:
        for l in o['S'][1]:
            for k,nb in zip((0,2),l['nb']):
                if nb is None: continue
                Z=np.concatenate([Y(o,m) for m in o['S'][k]]);y=Y(o,l);m=nb[1]&l['ok'];a+=m.sum();b+=(m&(y==Z[nb[0]])).sum()
    return b/a
print(r,len(O),'V38 stability',round(stab(lambda o,l:l['ty']),3))
for n,ix in V.items():
    c=np.array(cv(O,lambda:M(ix,.005)));x=evalt(O,lab(c,0));c2h.run(O,.5,2,2)
    y=evalt(O,lambda o,l:c[l['Y']]);show(n+' | point by point',x);show('   + time, line, sequence',y)
    for t in(0,.35,.4,.45):
        def f(o,l,t=t):
            y=c[l['Y']].astype('<U5');p=c2h.soft(l)[np.arange(len(y)),l['Y']];X=l['x'];bad=np.isin(y,['cold','warm'])&((X[:,IX['rel']]<.5)|(X[:,IX['conT']]<1.5));y[bad|(p<t)]='uncl';return y
        show('   orientation rule, open <%.2f'%t,evalt(O,f))
c2h.allsteps(O,.5,2,2);print('stability new (each step from its own neighbours)',round(stab(lambda o,l:c[l['Y3']]),3),flush=True)
