from ft import *;from fail import old,sysl
class M:
    """additive multinomial: bent lines per value; shares of older labels enter linearly"""
    def __init__(s,ix,C=.02,nk=5,cw=None): s.ix=list(ix);s.C=C;s.nk=nk;s.cw=cw
    def B(s,X):
        o=[]
        for i,k in zip(s.ix,s.k):
            v=X[:,i];n=np.isnan(v);v=np.clip(np.where(n,k[len(k)//2],v),k[0],k[-1]);z=np.array([np.interp(v,k,np.eye(len(k))[q]) for q in range(len(k))]).T;z[n]=0;o.append(z)
        return np.hstack(o)
    def fit(s,X,y):
        s.k=[]
        for i in s.ix:
            k=np.unique(np.round(np.nanpercentile(X[:,i],np.linspace(2,98,s.nk)),4));k=k if len(k)>1 else np.array([np.nanmin(X[:,i]),np.nanmax(X[:,i])+1e-6]);s.k.append(k)
        B=s.B(X);m=LR(C=s.C,max_iter=500,class_weight=s.cw).fit(B,y);s.cl=list(m.classes_);s.b=m.intercept_.copy();s.w=[];a=0
        for k in s.k: W=m.coef_[:,a:a+len(k)].copy();mu=(B[:,a:a+len(k)]@W.T).mean(0);W-=mu[:,None];s.b+=mu;s.w.append(W);a+=len(k)
        return s
    def P(s,X):
        r=np.tile(s.b,(len(X),1))
        for i,k,W in zip(s.ix,s.k,s.w):
            n=np.isnan(X[:,i]);v=np.nan_to_num(X[:,i])
            for q in range(len(s.b)): r[:,q]+=np.where(n,0,np.interp(v,k,W[q]))
        e=np.exp(r-r.max(1,keepdims=True));return e/e.sum(1,keepdims=True)
class HGB:
    def __init__(s,ix): s.ix=list(ix)
    def fit(s,X,y):
        from sklearn.ensemble import HistGradientBoostingClassifier as H
        s.m=H(max_depth=4,max_iter=120,learning_rate=.05,min_samples_leaf=100,l2_regularization=5).fit(X[:,s.ix],y);s.cl=list(s.m.classes_);return s
    def P(s,X): return s.m.predict_proba(X[:,s.ix])
def XY(O):
    X=[];Y=[]
    for o,l in pts(O): g=good(l);X.append(l['x'][g]);Y.append(l['t'][g])
    return np.vstack(X),np.concatenate(Y)
G=dict(base=['rel','conT','c925','c850','c700','bend','z'],wind=['un10','un925','un850','un700'],adv=['ad925','ad850','ad700'],trend=['tr925','tr850'],disp=['disp','dispok'],shift=['shT','shN','sh9T'],geo=['geo'],ridge=['rid925','rid850','rid700','st'],occ=['occ','occA','occB','occO'],low=['lowR','lowT','dlow','low_dp'],dyn=['zeta925','zeta700','up700','def925','fg925','con10'],vert=['nlev','n925','n850','n700','vort'],comb=['comb_c','comb_w','comb_s','comb_u'],trk=['trk_c','trk_w','trk_s'],old=['old_c','old_w','old_s','sfc_c','sfc_w','sfc_s'],odia=['otrack','otrend','ogeo','d850','dsfc'])
ALL=[IX[n] for g in G for n in G[g]]
def cv(O,mk):
    """adds l['P'] on the drawn lines, all three steps, months kept apart"""
    f=folds(O);cl=None
    for q in range(5):
        m=mk().fit(*XY([o for o,k in zip(O,f) if k!=q]));cl=m.cl
        for o in [o for o,k in zip(O,f) if k==q]:
            for S in o['S']:
                for l in S: l['P']=m.P(l['x'])
    return cl
def lab(cl,t=.4,mg=0.):
    c=np.array(cl)
    def f(o,l):
        P=np.sort(l['P'],1);y=c[l['P'].argmax(1)].astype('<U5');y[(P[:,-1]<t)|(P[:,-1]-P[:,-2]<mg)]='uncl';return y
    return f
