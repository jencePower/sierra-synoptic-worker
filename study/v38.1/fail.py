from ft import *;import sys
from collections import Counter,defaultdict
MP={'c':'cold','w':'warm','s':'stat','u':'uncl'}
def old(l,k):
    X=l['x'];c={'comb':'cwsu','trk':'cws','old':'cws','sfc':'cws'}[k];Z=np.stack([X[:,IX[k+'_'+a]] for a in c],1);y=np.array([MP[c[i]] for i in Z.argmax(1)]);y[Z.max(1)<.3]='none';return y
def sysl(l): y=old(l,'sfc');y[l['x'][:,IX['occA']]<=100]='occl';return y
if __name__=='__main__':
    for f in sys.argv[1:]:
        O=load(f);print('\n==',f,len(O));G=[(l,g) for o,l in pts(O) for g in[good(l)]];C=lambda fn:np.concatenate([fn(l)[g] for l,g in G]);t=C(lambda l:l['t']);y=C(lambda l:l['ty']);x=C(lambda l:l['x']);src=C(lambda l:l['s']);st=C(lambda l:l['st']);sy=C(sysl)
        ln=np.concatenate([np.full(g.sum(),('vorticity only' if set(l['s'])<={'vort','path'} else 'thermal only' if 'vort' not in l['s'] else 'mixed')) for l,g in G])
        def grp(n,m):
            if m.sum()<40: return
            h=m&(sy!='none');print('  %-34s n %5d (%2d%%) FUSION right %.2f open %.2f wrong %.2f | where SYSTEMS has a line (%2d%%): FUSION %.2f SYSTEMS %.2f'%(n,m.sum(),100*m.mean(),(y==t)[m].mean(),(y=='uncl')[m].mean(),((y!=t)&(y!='uncl'))[m].mean(),100*h.sum()/m.sum(),(y==t)[h].mean() if h.any() else 0,(sy==t)[h].mean() if h.any() else 0))
        grp('all',np.ones(len(t),bool));grp('new (no older line within 150 km)',(sy=='none')&(x[:,IX['d850']]>150));grp('850 line only',(sy=='none')&(x[:,IX['d850']]<=150));grp('also in SYSTEMS',sy!='none')
        for k in('thermal only','mixed','vorticity only'): grp('line origin '+k,ln==k)
        for a,b in(('point from vorticity',src=='vort'),('point from thermal',(src!='vort')&(src!='path'))): grp(a,b)
        n9,n8,n7=[x[:,IX[k]]>=.5 for k in('n925','n850','n700')];grp('deep (925+850+700)',n9&n8&n7);grp('low (925+850)',n9&n8&~n7);grp('shallow (925 only)',n9&~n8);grp('elevated (850/700 only)',~n9&(n8|n7));grp('no thermal level',~n9&~n8&~n7)
        c=x[:,IX['conT']]
        for a,b in((0,2),(2,5),(5,10),(10,99)): grp('contrast sum %d-%d K'%(a,b),(c>=a)&(c<b))
        for s in('deepening','steady','filling','none'): grp('low '+s,st==s)
        for k in T4: grp('truth '+k,t==k)
