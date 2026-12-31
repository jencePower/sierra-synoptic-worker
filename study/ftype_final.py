# V38.1 final report: python3 ftype_final.py data.jsonl types.json ...
import sys;sys.path.insert(0,'/tmp/s0/v10')
from cl import *;import c2h
from fu import row,sc
rng=np.random.default_rng(11)
def run(f,g):
    O=load(f);T=json.load(open(g));assert len(O)==len(T)
    for o,t in zip(O,T):
        for S,u in zip(o['S'],t):
            for l,y in zip(S,u): assert len(y)==len(l['p']);l['n']=np.array(y)
        c2h.match(o)
    print('\n=====',f,len(O),'charts');A=[row(o,o['S'][1]) for o in O];p,r,c=sc(A);print('position (frozen V38 geometry): P %s R %s CSI %s'%(p.round(3),r.round(3),c.round(3)))
    V={'V38 types':lambda o,l:l['ty'],'V38.1 types':lambda o,l:l['n'],'SYSTEMS labels':lambda o,l:sysl(l),'COMBINED labels':lambda o,l:np.where(old(l,'comb')=='none','uncl',old(l,'comb'))}
    for k,v in V.items(): show(k,evalt(O,v))
    def d(B,key='right'): return evalt(B,V['V38.1 types'])[key]-evalt(B,V['V38 types'])[key]
    for key in('right','cover','typed','cw','share'):
        z=[]
        for _ in range(300): z.append(d([O[i] for i in rng.integers(0,len(O),len(O))],key))
        print('  V38.1 minus V38 %-6s %+.3f [%+.3f %+.3f]'%(key,d(O,key),*np.percentile(z,[2.5,97.5])))
    a=evalt(O,V['V38.1 types'])['A'];print('  confusion km (analysed: drawn)',{t:{b:round(v) for (x,b),v in sorted(a.items()) if x==t} for t in T4 if any(x==t for x,_ in a)})
    def stab(y):
        n=s=0
        for o in O:
            for l in o['S'][1]:
                for k,nb in zip((0,2),l['nb']):
                    if nb is None: continue
                    Z=np.concatenate([y(o,m) for m in o['S'][k]]);m=nb[1]&l['ok'];n+=m.sum();s+=(m&(y(o,l)==Z[nb[0]])).sum()
        return s/n
    print('  same type 3 h earlier/later: V38 %.2f V38.1 %.2f'%(stab(V['V38 types']),stab(V['V38.1 types'])))
    G=[(l,good(l),o) for o,l in pts(O)];C=lambda fn:np.concatenate([fn(l)[g] for l,g,o in G]);t=C(lambda l:l['t']);y0=C(lambda l:l['ty']);y1=C(lambda l:l['n']);s=C(sysl);x=C(lambda l:l['x']);st=C(lambda l:l['st']);src=C(lambda l:l['s']);ln=np.concatenate([np.full(g.sum(),'vorticity' if set(l['s'])<={'vort','path'} else 'thermal' if 'vort' not in l['s'] else 'mixed') for l,g,_ in G])
    n9,n8,n7=[x[:,IX[k]]>=.5 for k in('n925','n850','n700')]
    for n,m in(('new fronts',(s=='none')&(x[:,IX['d850']]>150)),('also in SYSTEMS',s!='none'),('line: vorticity',ln=='vorticity'),('line: mixed',ln=='mixed'),('line: thermal',ln=='thermal'),('deep',n9&n8&n7),('low 925+850',n9&n8&~n7),('shallow 925',n9&~n8),('elevated',~n9&(n8|n7)),('no thermal level',~n9&~n8&~n7),('weak contrast <3 K',x[:,IX['conT']]<3),('contrast 3-10 K',(x[:,IX['conT']]>=3)&(x[:,IX['conT']]<10)),('strong >10 K',x[:,IX['conT']]>=10),('deepening low',st=='deepening'),('steady low',st=='steady'),('filling low',st=='filling'),('no low near',st=='none')):
        if m.sum()>=20: print('    %-20s %4.0f %% of points: right V38 %.2f -> V38.1 %.2f, open %.2f -> %.2f'%(n,100*m.mean(),(y0==t)[m].mean(),(y1==t)[m].mean(),(y0=='uncl')[m].mean(),(y1=='uncl')[m].mean()))
A=sys.argv[1:]
for i in range(0,len(A),2): run(A[i],A[i+1])
