from rv import *;import warnings;warnings.filterwarnings('ignore')
from sklearn.linear_model import LogisticRegression as LR;from sklearn.ensemble import HistGradientBoostingClassifier as HG;from sklearn.metrics import roc_auc_score as AU
De,In=load('ed?.jl'),load('ei?.jl');K=De[0]['K']
def kmm(a,b):
    la=(a[:,None,1]+b[None,:,1])/2;return np.hypot((a[:,None,0]-b[None,:,0])*111.2*np.cos(np.radians(la)),(a[:,None,1]-b[None,:,1])*111.2)
SETS={'thermal':[i for i,n in enumerate(K) if n[0]=='G'],'dynamical':[i for i,n in enumerate(K) if n[0]!='G'],'all':list(range(len(K)))}
def ctx(P):  # value and mean over +-150 km along the line
    X=np.array([[np.nan if v is None else v for v in p[3:]] for p in P],float);n=len(X);Y=np.nan_to_num(X);c=np.vstack([np.zeros(Y.shape[1]),np.cumsum(Y,0)]);i=np.arange(n);a=np.maximum(0,i-3);e=np.minimum(n,i+4);return X,(c[e]-c[a])/(e-a)[:,None]
for O in(De,In):
    for o in O:
        o['tp']=np.array([f['p'] for f in o['F']]);o['tw']=np.array([f['w'] for f in o['F']]);o['L']=[(k,np.array([p[:3] for p in l],float),*ctx(l)) for k in('CONTINUOUS','RAW OFD','925 hPa','x700','vort') for l in o['E'][k]]
def feat(l,ix,src): return np.hstack([l[2][:,ix],l[3][:,ix]]+([np.full((len(l[1]),1),src)] if src is not None else []))
def fit(O,S,ix,tree): 
    X=np.vstack([feat(l,ix,None) for o in O for l in o['L'] if l[0] in S]);y=np.concatenate([l[1][:,2]<=150 for o in O for l in o['L'] if l[0] in S]);mu,sd=np.nanmean(X,0),np.nanstd(X,0)+1e-9
    if tree: m=HG(max_depth=4,max_iter=150,learning_rate=.05,min_samples_leaf=150,l2_regularization=5).fit(X,y);return lambda Z:m.predict_proba(Z)[:,1]
    z=lambda Z:np.clip(np.nan_to_num((Z-mu)/sd),-4,4);m=LR(C=.05,max_iter=400).fit(z(X),y);return lambda Z:m.predict_proba(z(Z))[:,1]
def draw(o,S,f,ix,t):
    C=[]
    for l in o['L']:
        if l[0] not in S: continue
        p=f(feat(l,ix,None));n=len(p);c=np.r_[0,np.cumsum(p)];i=np.arange(n);a=np.maximum(0,i-2);e=np.minimum(n,i+3);p=(c[e]-c[a])/(e-a);i=0
        while i<n:
            if p[i]<t: i+=1;continue
            j=i
            while j<n-1 and p[j+1]>=t: j+=1
            if j-i>=5: C.append((p[i:j+1].mean()+(.05 if l[0]==S[0] else 0),l[1][i:j+1]))
            i=j+1
    C.sort(key=lambda x:-x[0]);out=[];A=np.zeros((0,2))
    for q,P in C:
        if len(A):
            k=kmm(P[:,:2],A).min(1)>200;P=P[k]
            if len(P)<5: continue
        out.append(P);A=np.vstack([A,P[:,:2]])
    return out
def res(O,S,f,ix,t):
    r=np.zeros((len(O),10))
    for n,o in enumerate(O):
        L=draw(o,S,f,ix,t);w=o['tw'];r[n,0]=w.sum()
        if L: P=np.vstack(L);d=kmm(o['tp'],P[:,:2]).min(1);r[n,1]=50*len(P);r[n,2:6]=[w[d<=v].sum() for v in TH];r[n,6:]=[50*(P[:,2]<=v).sum() for v in TH]
    return r
def bo(A,B,i): 
    v=[]
    for _ in range(800): j=rng.integers(0,len(A),len(A));v.append(sc(A[j])[2][i]-sc(B[j])[2][i])
    return np.percentile(v,[2.5,97.5])
one=lambda Z:np.ones(len(Z))
if __name__=='__main__':
    base=res(In,['CONTINUOUS'],one,[0],.5);print('CONTINUOUS as it is',[x.round(3) for x in sc(base)])
    fold=np.arange(len(De))%4
    for S in(['CONTINUOUS'],['RAW OFD'],['CONTINUOUS','925 hPa'],['CONTINUOUS','925 hPa','x700','vort']):
        for nm,ix in SETS.items():
            for tree in(0,1):
                T=np.arange(.2,.75,.05);cv=np.zeros((len(T),len(De),10))
                for q in range(4):
                    f=fit([o for o,k in zip(De,fold) if k!=q],S,ix,tree)
                    for a,t in enumerate(T): cv[a][fold==q]=res([o for o,k in zip(De,fold) if k==q],S,f,ix,t)
                a=int(np.argmax([sc(c)[2][3]+sc(c)[2][1] for c in cv]));f=fit(De,S,ix,tree);r=res(In,S,f,ix,T[a]);p,q,c=sc(r);yy=np.concatenate([l[1][:,2]<=150 for o in In for l in o['L'] if l[0] in S]);pp=np.concatenate([f(feat(l,ix,None)) for o in In for l in o['L'] if l[0] in S])
                print('%-40s %-9s %s thr %.2f AUC %.3f | ind P %s R %s CSI %s | dCSI100 %+.3f [%+.3f %+.3f] dCSI250 %+.3f [%+.3f %+.3f]'%('+'.join(S),nm,'trees ' if tree else 'logist',T[a],AU(yy,pp),p.round(2),q.round(2),c.round(3),c[1]-sc(base)[2][1],*bo(r,base,1),c[3]-sc(base)[2][3],*bo(r,base,3)),flush=True)
