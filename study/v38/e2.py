import e1;from fu import *;from e1 import best,ALL;import sys
def cv(O,S,ix,extra=[],C=.02):
    f=folds(O)
    for q in range(5):
        tr=[o for o,k in zip(O,f) if k!=q];mo={o['valid'][:7] for o,k in zip(O,f) if k==q};g=train(tr+[o for o in extra if o['valid'][:7] not in mo],S,ix,C).z
        for o in [o for o,k in zip(O,f) if k==q]: o['z']=[g(l['m']) if l['s'] in S else None for l in o['L']]
S5=['850','925','700','agl','vort'];w=sys.argv[1]
if w=='eu':
    O=e1.O;cv(O,S5,ALL)
    for b in({'vort':.5},{'vort':1},{'vort':3},{'850':1}): best(S5,hs=(-.6,-.3),show='bonus %s'%b,bonus=b)
    cv(O,['850','vort'],ALL)
    for b in({'vort':.5},{'vort':3}): best(['850','vort'],hs=(-.6,-.3),show='850+vort bonus %s'%b,bonus=b)
elif w=='nam':
    O=load('nam.jl');e1.O=O;print(len(O));print('850',sc([row(o,[l for l in o['L'] if l['s']=='850']) for o in O])[2].round(3));print('s2',sc([row(o,[l for l in o['L'] if l['s']=='s2']) for o in O])[2].round(3))
    for n,S in(('850+vort',['850','vort']),('5 sources',S5),('6 sources',SRC),('s2+vort',['s2','vort'])): cv(O,S,ALL);best(S,hs=(-1.2,-.9,-.6),show=n)
    best(['s2','vort'],hs=(-.9,-.6),bonus={'vort':1},show='s2+vort bonus')
else:
    O=load('nat.jl');E=load('eu.jl',lambda o:o['valid'][5:7]=='09');e1.O=O;print(len(O));print('850',sc([row(o,[l for l in o['L'] if l['s']=='850']) for o in O])[2].round(3))
    for n,S in(('own 850+vort',['850','vort']),('own 5',S5)): cv(O,S,ALL);best(S,hs=(-.9,-.6,-.3,0),show=n)
    cv(O,S5,ALL,extra=E);best(S5,hs=(-.9,-.6,-.3,0),show='joint with Europe')
    g=train(E,S5,ALL).z
    for o in O: o['z']=[g(l['m']) if l['s'] in S5 else None for l in o['L']]
    best(S5,hs=(-.9,-.6,-.3,0),show='Europe model')
    e1.O=E;cv(E,S5,ALL,extra=O);best(S5,hs=(-.6,-.3,0),show='EUROPE scored, joint model')
