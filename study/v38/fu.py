import json,glob,numpy as np,hashlib,warnings;warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression as LR
TH=(50,100,150,250);F=[]
import re
js=open('/home/claude/sierra-synoptic-worker/fusion.js').read();FEAT=re.findall(r"\['(\w+)','([\w ]+)'\]",js);FN=[a for a,_ in FEAT];GR=[b for _,b in FEAT];TYF=re.findall(r"'(\w+)'",js[js.index('TYF=['):js.index('];',js.index('TYF=['))])
SRC=['850','925','700','agl','s2','vort']
def kmm(a,b):
    la=(a[:,None,1]+b[None,:,1])/2;return np.hypot((a[:,None,0]-b[None,:,0])*111.2*np.cos(np.radians(la)),(a[:,None,1]-b[None,:,1])*111.2)
def load(f,drop=lambda o:False):
    O=[]
    for l in open(f):
        o=json.loads(l)
        if drop(o) or not o['T']: continue
        o['tp']=np.array([t[:2] for t in o['T']],float);o['tw']=np.array([t[2] for t in o['T']],float);o['L']=[]
        for s,P in o['C']:
            m=np.array([[np.nan if v is None else v for v in p[7]] for p in P],float);y=np.array([[np.nan if v is None else v for v in p[8]] for p in P],float)
            o['L'].append(dict(s=s,p=np.array([p[:2] for p in P],float),n=np.array([p[2:4] for p in P],float),ok=np.array([p[4]!=0 for p in P]),sn=np.array([p[4] for p in P],float),d=np.array([p[5] for p in P],float),t=[p[6] for p in P],m=m,y=y))
        del o['C'];O.append(o)
    return O
def folds(O,k=5): 
    """whole calendar months stay together"""
    mo=sorted({o['valid'][:7] for o in O});return np.array([mo.index(o['valid'][:7])%k for o in O])
class GAM:
    """additive: every value becomes points by a bent line (5 knots); joint logistic fit"""
    def __init__(s,ix,C=.02,nk=5): s.ix=ix;s.C=C;s.nk=nk
    def basis(s,X):
        B=[]
        for j,i in enumerate(s.ix):
            v=X[:,i];n=np.isnan(v);v=np.where(n,s.k[j][len(s.k[j])//2],np.clip(v,s.k[j][0],s.k[j][-1]));z=[np.interp(v,s.k[j],np.eye(len(s.k[j]))[q]) for q in range(len(s.k[j]))];z=np.array(z).T;z[n]=s.mean[j] if hasattr(s,'mean') else z[n];B.append(z)
        return np.hstack(B)
    def fit(s,X,y,w=None):
        s.k=[np.unique(np.round(np.nanpercentile(X[:,i],np.linspace(2,98,s.nk)),4)) for i in s.ix];s.k=[k if len(k)>1 else np.array([k[0],k[0]+1]) for k in s.k];B=s.basis(X);m=LR(C=s.C,max_iter=400).fit(B,y,w);s.b=float(m.intercept_[0]);c=m.coef_[0];s.w=[];a=0
        for k in s.k: s.w.append(c[a:a+len(k)].copy());a+=len(k)
        # centre: a value that is typical gives 0 points
        a=0
        for j,k in enumerate(s.k): mu=float((B[:,a:a+len(k)]@s.w[j]).mean());s.w[j]-=mu;s.b+=mu;a+=len(k)
        return s
    def parts(s,X): return np.array([np.where(np.isnan(X[:,i]),0,np.interp(np.nan_to_num(X[:,i]),k,w)) for i,k,w in zip(s.ix,s.k,s.w)]).T
    def z(s,X): return s.b+s.parts(X).sum(1)
def train(O,S,ix,C=.02,nk=5):
    X=np.vstack([l['m'][l['ok']] for o in O for l in o['L'] if l['s'] in S]);y=np.concatenate([l['d'][l['ok']]<=150 for o in O for l in o['L'] if l['s'] in S]);return GAM(ix,C,nk).fit(X,y)
def dup(p,n,sn,con,A,R=200):
    """same boundary: nearer than R, similar direction, warm air on the same side (or hardly any contrast)"""
    if not A: return np.zeros(len(p),bool)
    r=np.zeros(len(p),bool)
    for a in A:
        D=kmm(p,a['p']);c=np.einsum('ik,jk->ij',n*sn[:,None],a['n']*a['sn'][:,None]);w=np.minimum(con[:,None],a['con'][None]);r|=((D<R)&((c>.5)|(D<60)|((w<1.5)&(np.abs(c)>.5)))).any(1)
    return r
CI=FN.index('con850')
def select(o,S,zf,hi,lo,bonus={},minr=3,R=200,plain=False):
    C=[]
    for q,l in enumerate(o['L']):
        if l['s'] not in S: continue
        z=zf(l) if callable(zf) else zf[q];i=0;n=len(z)
        while i<n:
            if z[i]<lo: i+=1;continue
            j=i
            while j<n-1 and z[j+1]>=lo: j+=1
            h=z[i:j+1]>=hi;run=0;b=0
            for v in h: run=run+1 if v else 0;b=max(b,run)
            if b>=minr:
                k=slice(i,j+1);C.append(dict(s=l['s'],p=l['p'][k],n=l['n'][k],sn=np.where(l['sn'][k]==0,1,l['sn'][k]),con=np.nan_to_num(l['m'][k,CI]),z=z[k],d=l['d'][k],ok=l['ok'][k],q=q,i=i,y=l['y'][k],m=l['m'][k],t=l['t'][i:j+1]))
            i=j+1
    C.sort(key=lambda c:-(np.sort(c['z'])[len(c['z'])//2]+bonus.get(c['s'],0)));out=[]
    for c in C:
        du=(kmm(c['p'],np.vstack([a['p'] for a in out])).min(1)<R) if plain and out else dup(c['p'],c['n'],c['sn'],c['con'],out,R);i=0;n=len(du)
        while i<n:
            if du[i]: i+=1;continue
            j=i
            while j<n-1 and not du[j+1]: j+=1
            if j-i+1>=minr+1: out.append({k:(v[i:j+1] if k in('p','n','sn','con','z','d','ok','y','m','t') else v+i if k=='i' else v) for k,v in c.items()}|{'cut':(i>0,j<n-1)})
            i=j+1
    return out
def row(o,L):
    r=np.zeros(10);w=o['tw'];r[0]=w.sum();P=[l for l in L if l['ok'].any()]
    if P:
        p=np.vstack([l['p'] for l in P]);d=kmm(o['tp'],p).min(1);dd=np.concatenate([l['d'][l['ok']] for l in P]);r[1]=50*len(dd);r[2:6]=[w[d<=v].sum() for v in TH];r[6:]=[50*(dd<=v).sum() for v in TH]
    return r
def sc(A):
    s=np.asarray(A).sum(0);r=s[2:6]/s[0];p=s[6:10]/max(s[1],1);return p,r,np.array([0 if min(a,b)<=0 else 1/(1/a+1/b-1) for a,b in zip(p,r)])
rng=np.random.default_rng(5)
def bo(A,B,i,n=800):
    A,B=np.asarray(A),np.asarray(B);v=[]
    for _ in range(n): j=rng.integers(0,len(A),len(A));v.append(sc(A[j])[2][i]-sc(B[j])[2][i])
    return np.percentile(v,[2.5,97.5])
