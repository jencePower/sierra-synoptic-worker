from cl import *;import sys
f=sys.argv[1];O=load(f);print(f,len(O));show('V38 types (in sample)',evalt(O,lambda o,l:l['ty']));show('SYSTEMS labels',evalt(O,lambda o,l:sysl(l)))
for k in('comb','trk','old','sfc'):
    def g(o,l,k=k): y=old(l,k).astype('<U5');y[y=='none']='uncl';return y
    show('only '+k,evalt(O,g))
c=cv(O,lambda:HGB(ALL));show('trees, all',evalt(O,lab(c,0)))
for C in(.003,.02): c=cv(O,lambda:M(ALL,C));show('additive, all, C %s'%C,evalt(O,lab(c,0)))
for t in(.4,.45,.5): show('  open below %.2f'%t,evalt(O,lab(c,t)))
b=evalt(O,lab(c,0))['right']
for g in G:
    if g=='base': continue
    c=cv(O,lambda:M([IX[n] for h in G if h!=g for n in G[h]],.02));r=evalt(O,lab(c,0));print('  without %-6s %+.3f'%(g,r['right']-b),{k:round(v,2) for k,v in r['rec'].items()},flush=True)
c=cv(O,lambda:M([IX[n] for h in G if h not in('comb','trk','old','odia') for n in G[h]],.02));show('no older classifiers at all',evalt(O,lab(c,0)))
