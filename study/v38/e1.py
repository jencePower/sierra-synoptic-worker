from fu import *;import sys,time
O=load('eu.jl',lambda o:o['valid'][5:7]=='09');f=folds(O);print(len(O),'charts')
ALL=list(range(len(FN)))
def cvz(S,ix,C=.02,nk=5,tree=False):
    for q in range(5):
        te=[o for o,k in zip(O,f) if k==q];tr=[o for o,k in zip(O,f) if k!=q]
        if tree:
            from sklearn.ensemble import HistGradientBoostingClassifier as HG
            X=np.vstack([l['m'][l['ok']] for o in tr for l in o['L'] if l['s'] in S]);y=np.concatenate([l['d'][l['ok']]<=150 for o in tr for l in o['L'] if l['s'] in S]);m=HG(max_depth=4,max_iter=150,learning_rate=.05,min_samples_leaf=150,l2_regularization=5).fit(X,y);g=lambda X:np.log(1e-6+m.predict_proba(X)[:,1])-np.log(1e-6+1-m.predict_proba(X)[:,1])
        else: g=train(tr,S,ix,C,nk).z
        for o in te: o['z']=[g(l['m']) if l['s'] in S else None for l in o['L']]
def base(s,O=O): return [row(o,[l for l in o['L'] if l['s']==s]) for o in O]
B=base('850');print('RAW 850 as is',sc(B)[2].round(3))
def best(S,hs=(-1.2,-.9,-.6,-.3),ls=(0,.5),bonus={},show='',plain=False):
    b=None
    for h in hs:
        for l in ls:
            A=[row(o,select(o,S,o['z'],h,h-l,bonus,plain=plain)) for o in O];c=sc(A)[2];v=c[1]+c[3]
            if b is None or v>b[0]: b=(v,h,l,A)
    p,r,c=sc(b[3]);print('%-46s hi %.1f lo -%.1f P %s R %s CSI %s'%(show,b[1],b[2],p.round(2),r.round(2),c.round(3)),flush=True);return b
if __name__=='__main__':
    t=time.time()
    for n,S in(('850+925+700+vort',['850','925','700','vort']),('+agl',['850','925','700','agl','vort']),('+agl+s2',SRC),('850+vort',['850','vort']),('vort',['vort']),('no vort',['850','925','700','agl'])):
        cvz(S,ALL);best(S,show='additive '+n)
    S=['850','925','700','agl','vort'];cvz(S,ALL,tree=True);best(S,show='trees +agl');
    cvz(S,ALL);best(S,show='plain duplicates +agl',plain=True)
    for C in(.002,.2): cvz(S,ALL,C);best(S,show='C %s'%C)
    cvz(S,ALL,.02,8);best(S,show='8 knots');print(round(time.time()-t))
