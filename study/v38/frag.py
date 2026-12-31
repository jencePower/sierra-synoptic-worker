import e1;from fu import *;from e1 import ALL;from e2h import cv;import sys,pickle
def L_(p): return float(np.hypot(*(np.diff(p,axis=0)*[1,1]).T).sum()) if len(p)<2 else float(np.sum(np.hypot(np.diff(p[:,0])*111.2*np.cos(np.radians((p[1:,1]+p[:-1,1])/2)),np.diff(p[:,1])*111.2)))
def cont(o,L):
    """share of each analysed front (>=500 km, half found) covered by its longest line, pieces per 1000 km"""
    a=[];P=[l['p'] for l in L];T=np.array([t[4] for t in o['T']])
    if not P: return a
    D=np.array([kmm(o['tp'],p).min(1) for p in P])
    for i in set(T):
        k=T==i;w=o['tw'][k];t=w.sum()
        if t<500: continue
        d=D[:,k];b=d.argmin(0);h=d.min(0)<=250
        if w[h].sum()<.5*t: continue
        c=np.array([w[h&(b==q)].sum() for q in range(len(P))]);a.append((c.max()/c.sum(),t,(c>=100).sum()/t*1000))
    return a
def frag(O,LL):
    a=np.array([x for o,L in zip(O,LL) for x in cont(o,L)]);n=np.mean([len(L) for L in LL]);k=np.mean([sum(L_(l['p']) for l in L) for L in LL]);return 'lines %.1f km %d mean %d | longest %.2f pieces/1000 %.2f'%(n,k,k/n,np.average(a[:,0],weights=a[:,1]),a[:,2].mean())
if __name__=='__main__':
    O=e1.O
    print('850 raw',frag(O,[[l for l in o['L'] if l['s']=='850'] for o in O]))
    for S,b in((['850','vort'],{'vort':3}),(['850','vort'],{}),(['850','vort'],{'850':1}),(['850','925','700','agl','vort'],{'vort':3,'850':1.5})):
        cv(O,S,ALL)
        for h,l in((-.4,-.4),(-.4,-.9),(-.2,-1.2)):
            LL=[select(o,S,o['z'],h,l,b) for o in O];print(S,b,h,l,sc([row(o,L) for o,L in zip(O,LL)])[2].round(3),frag(O,LL),flush=True)
