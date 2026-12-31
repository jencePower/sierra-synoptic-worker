from cl import *;import sys,pickle
r=sys.argv[1];O=load(r+'.jl');cl=cv(O,lambda:M(ALL,.005));c=np.array(cl);show(r+' base',evalt(O,lab(cl,0)))
def lg(l): return np.log(np.clip(l['P'],1e-4,1))
def match(o):
    """same boundary 3 h before and after"""
    for l in o['S'][1]:
        l['nb']=[]
        for k in(0,2):
            L=o['S'][k]
            if not L: l['nb'].append(None);continue
            P=np.vstack([m['p'] for m in L]);W=np.vstack([m['w'] for m in L]);D=kmm(l['p'],P);D[(l['w']@W.T)<.5]=999;l['nb'].append((D.argmin(1),D.min(1)<=200))
for o in O: match(o)
def smooth(A,n):
    if n==0: return A
    i=np.arange(len(A));cs=np.vstack([np.zeros(A.shape[1]),np.cumsum(A,0)]);a=np.maximum(0,i-n);e=np.minimum(len(A),i+n+1);return (cs[e]-cs[a])/(e-a)[:,None]
def ctx(tw,n):
    for o in O:
        Z=[np.vstack([smooth(lg(m),n) for m in o['S'][k]]) if o['S'][k] else None for k in(0,2)]
        for l in o['S'][1]:
            a=smooth(lg(l),n);w=np.ones(len(a))
            for z,nb in zip(Z,l['nb']):
                if z is None or nb is None: continue
                a=a+tw*np.where(nb[1][:,None],z[nb[0]],0);w=w+tw*nb[1]
            l['Q']=a/w[:,None]
def vit(cost):
    for o in O:
        for l in o['S'][1]:
            Q=l['Q'];n,k=Q.shape;V=Q[0].copy();B=np.zeros((n,k),int)
            for i in range(1,n):
                j=V.argmax();s=V[j]-cost;B[i]=np.where(V>=s,np.arange(k),j);V=np.maximum(V,s)+Q[i]
            y=np.zeros(n,int);y[-1]=V.argmax()
            for i in range(n-1,0,-1): y[i-1]=B[i][y[i]]
            l['Y']=y
def soft(l): e=np.exp(l['Q']-l['Q'].max(1,keepdims=True));return e/e.sum(1,keepdims=True)
for n in(0,2,4,8):
    for tw in(0,.5,1):
        ctx(tw,n)
        for o in O:
            for l in o['S'][1]: l['Y']=l['Q'].argmax(1)
        x=evalt(O,lambda o,l:c[l['Y']]);print('  window +-%d, time %.1f: right %.3f'%(n*50,tw,x['right']),{k:round(v,2) for k,v in x['rec'].items()},flush=True)
ctx(1,2)
for cost in(1,2,4,8): vit(cost);x=evalt(O,lambda o,l:c[l['Y']]);print('  sequence, change costs %d: right %.3f'%(cost,x['right']),{k:round(v,2) for k,v in x['rec'].items()},flush=True)
# where the thermal orientation is unreliable
z=[(l['x'][g],c[l['Y'][g]],l['t'][g]) for o,l in pts(O) for g in[good(l)]];X=np.vstack([a for a,_,_ in z]);Y=np.concatenate([a for _,a,_ in z]);T=np.concatenate([a for _,_,a in z]);cw=np.isin(Y,['cold','warm'])
for n,m in(('rel<.5',X[:,IX['rel']]<.5),('contrast<1.5',X[:,IX['conT']]<1.5),('contrast 1.5-3',(X[:,IX['conT']]>=1.5)&(X[:,IX['conT']]<3)),('reliable',(X[:,IX['rel']]>=.5)&(X[:,IX['conT']]>=3))): print('  %-16s share %.2f, called cold/warm %d, right %.2f'%(n,m.mean(),(m&cw).sum(),(Y==T)[m&cw].mean()))
