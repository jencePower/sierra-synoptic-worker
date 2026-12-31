from cl import *;import c2h
J=json.load(open('/home/claude/sierra-synoptic-worker/ftype_model.json'))['regions']['nat'];m=M([IX[k] for k in J['f']]);m.k=[np.array(v['k']) for v in J['f'].values()];m.w=[np.array(v['w']) for v in J['f'].values()];m.b=np.array(J['b']);m.cl=J['cl'];O=load('nat.jl')[:60];R=json.load(open('par.json'));a=b=0;c=np.array(m.cl)
for o,r in zip(O,R):
    c2h.match(o)
    for S in o['S']:
        for l in S: p=m.P(l['x'])*np.array(J['prior']);l['P']=p/p.sum(1,keepdims=True)
    c2h.run([o],.5,2,2)
    for l,q in zip(o['S'][1],r):
        y=c[l['Y']].astype('<U5');p=c2h.soft(l)[np.arange(len(y)),l['Y']];X=l['x'];bad=np.isin(y,['cold','warm'])&((X[:,IX['rel']]<.5)|(X[:,IX['conT']]<1.5));y[bad|(p<.35)]='uncl';a+=len(y);b+=(y==np.array(q)).sum()
print('same type live / study',b/a,a)
