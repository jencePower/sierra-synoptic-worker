from cl import *
def lg(l): return np.log(np.clip(l['P'],1e-4,1))
def match(o):
    """same boundary 3 h before and after"""
    for l in o['S'][1]:
        l['nb']=[]
        for k in(0,2):
            L=o['S'][k]
            if not L: l['nb'].append(None);continue
            P=np.vstack([m['p'] for m in L]);W=np.vstack([m['w'] for m in L]);D=kmm(l['p'],P);D[(l['w']@W.T)<.5]=999;l['nb'].append((D.argmin(1),D.min(1)<=200))
def smooth(A,n):
    if n==0: return A
    i=np.arange(len(A));cs=np.vstack([np.zeros(A.shape[1]),np.cumsum(A,0)]);a=np.maximum(0,i-n);e=np.minimum(len(A),i+n+1);return (cs[e]-cs[a])/(e-a)[:,None]
def soft(l): e=np.exp(l['Q']-l['Q'].max(1,keepdims=True));return e/e.sum(1,keepdims=True)

def seq(Q,cost):
    n,k=Q.shape;V=Q[0].copy();B=np.zeros((n,k),int)
    for i in range(1,n): j=V.argmax();s=V[j]-cost;B[i]=np.where(V>=s,np.arange(k),j);V=np.maximum(V,s)+Q[i]
    y=np.zeros(n,int);y[-1]=V.argmax()
    for i in range(n-1,0,-1): y[i-1]=B[i][y[i]]
    return y
def run(O,tw,n,cost):
    for o in O:
        Z=[np.vstack([smooth(lg(m),n) for m in o['S'][k]]) if o['S'][k] else None for k in(0,2)]
        for l in o['S'][1]:
            a=smooth(lg(l),n);w=np.ones(len(a))
            for z,nb in zip(Z,l['nb']):
                if z is None or nb is None: continue
                a=a+tw*np.where(nb[1][:,None],z[nb[0]],0);w=w+tw*nb[1]
            l['Q']=a/w[:,None];l['Y']=seq(l['Q'],cost)
def allsteps(O,tw,n,cost):
    for o in O:
        for k in(0,1,2):
            for l in o['S'][k]:
                a=smooth(lg(l),n);w=np.ones(len(a))
                for j in(k-1,k+1):
                    if j<0 or j>2 or not o['S'][j]: continue
                    P=np.vstack([m['p'] for m in o['S'][j]]);W=np.vstack([m['w'] for m in o['S'][j]]);D=kmm(l['p'],P);D[(l['w']@W.T)<.5]=999;i=D.argmin(1);u=D.min(1)<=200;z=np.vstack([smooth(lg(m),n) for m in o['S'][j]]);a=a+tw*np.where(u[:,None],z[i],0);w=w+tw*u
                l['Y3']=seq(a/w[:,None],cost)
