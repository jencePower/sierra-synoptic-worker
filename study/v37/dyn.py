from rv import *;from fail import prep;import warnings;warnings.filterwarnings('ignore')
from sklearn.metrics import roc_auc_score as AU,average_precision_score as AP;from sklearn.linear_model import LogisticRegression as LR;from sklearn.ensemble import HistGradientBoostingClassifier as HG
De,In=load('d?.jl'),load('i?.jl');K=De[0]['K'];k='CONTINUOUS'
def XY(O):
    H=[];M=[];B=[]
    for o in O:
        for j,f in enumerate(o['F']):
            if j%2: continue
            (H if f['pr'][k][0]<=150 else M if f['pr'][k][0]>250 else []).append((f['x'],f['t'],o['c'],f['p']))
        B+=[(b['x'],'bg',o['c'],b['p']) for b in o['B'] if b['pr'][k]>250]
    A=lambda S:np.array([[np.nan if v is None else v for v in x[0]] for x in S],float);return A(H),A(M),A(B),H,M,B
print('dev+ind; AUC against background without a front; found points | missed points (cold warm occl)')
H,M,B,h,m,b=XY(De+In);print('found',len(H),'missed',len(M),'background',len(B))
def auc(P,N): P=P[~np.isnan(P)];N=N[~np.isnan(N)];return AU(np.r_[np.ones(len(P)),np.zeros(len(N))],np.r_[P,N])
T=np.array([x[1] for x in m]);r=[]
for i,n in enumerate(K): r.append((auc(M[:,i],B[:,i]),n,auc(H[:,i],B[:,i]),[auc(M[T==t,i],B[:,i]) for t in TY],np.nanmedian(H[:,i]),np.nanmedian(M[:,i]),np.nanmedian(B[:,i])))
for a,n,c,t,x,y,z in sorted(r,reverse=True): print('%-9s found %.2f  missed %.2f (%s)  medians found %.2f missed %.2f background %.2f'%(n,c,a,' '.join('%.2f'%v for v in t),x,y,z))
# independent information: fit on dev, test on ind, missed points against background without a line
th=[i for i,n in enumerate(K) if n.startswith('G')];G=dict(thermal=th,vort=[K.index(n) for n in('zeta925','zeta850','zeta700','zeta10','lapp')],defo=[K.index(n) for n in('def925','def850','def10')],fgen=[K.index(n) for n in('fgth925','fgth850','fgthw925','fgthw850','fg2')],conv=[K.index(n) for n in('conv925','conv850','conv10')],ascent=[K.index(n) for n in('up850','up700')],pv=[K.index('pv')],F=[K.index('F925'),K.index('F850')],shift=[K.index(n) for n in('shift10','veer10','dthw')])
def data(O):
    H,M,B,_,m,b=XY(O);return np.vstack([M,B]),np.r_[np.ones(len(M)),np.zeros(len(B))]
Xd,yd=data(De);Xi,yi=data(In);mu,sd=np.nanmean(Xd,0),np.nanstd(Xd,0);z=lambda X:np.clip(np.nan_to_num((X-mu)/sd),-4,4)
print('\nmissed fronts against background: trained on development, tested on independent dates; AUC logistic / boosted trees')
for n,ix in[('thermal only',G['thermal'])]+[('thermal + '+g,G['thermal']+G[g]) for g in G if g!='thermal']+[(g+' only',G[g]) for g in G if g!='thermal']+[('all',list(range(len(K))))]:
    a=LR(C=.3,max_iter=500,class_weight='balanced').fit(z(Xd)[:,ix],yd).predict_proba(z(Xi)[:,ix])[:,1];c=HG(max_depth=4,max_iter=120,learning_rate=.05,min_samples_leaf=100).fit(Xd[:,ix],yd).predict_proba(Xi[:,ix])[:,1];print('  %-20s %.3f / %.3f'%(n,AU(yi,a),AU(yi,c)))
