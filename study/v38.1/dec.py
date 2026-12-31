from fail import *
for f in('v7nat.jl','nat.jl'):
    O=load(f);r=evalt(O,lambda o,l:l['ty']);s=evalt(O,lambda o,l:sysl(l));show(f+' FUSION',r);show(f+' SYSTEMS label at FUSION pts',s)
    print({k:round(v) for k,v in r['A'].items()})
    rng=np.random.default_rng(1);v=[]
    for _ in range(300):
        j=rng.integers(0,len(O),min(32,len(O)));P=[O[i] for i in j];v.append(evalt(P,lambda o,l:l['ty'])['right'])
    print('  spread of samples of 32 charts',np.percentile(v,[2.5,16,50,84,97.5]).round(2))
