from fu import *;import sys
YN=['wn925','wn850','trend925','trend850','disp','con850','con925','rid925','rid850','rid700','occ','tilt','zeta925','lowE','lowN','dlow','up700','def925']
class MGAM(GAM):
    def fit(s,X,y,w=None):
        s.k=[np.unique(np.round(np.nanpercentile(X[:,i],np.linspace(2,98,s.nk)),4)) for i in s.ix];B=s.basis(X);m=LR(C=s.C,max_iter=600,class_weight=None).fit(B,y,w);s.cl=list(m.classes_);C=m.coef_;s.b=m.intercept_.astype(float).copy();s.w=[];a=0
        for k in s.k:
            W=C[:,a:a+len(k)].copy();mu=(B[:,a:a+len(k)]@W.T).mean(0);W-=mu[:,None];s.b+=mu;s.w.append(W);a+=len(k)
        return s
    def z(s,X):
        r=np.tile(s.b,(len(X),1))
        for i,k,W in zip(s.ix,s.k,s.w):
            n=np.isnan(X[:,i]);v=np.nan_to_num(X[:,i])
            for q in range(len(s.b)): r[:,q]+=np.where(n,0,np.interp(v,k,W[q]))
        return r
def tdata(O,S,D=150):
    X=[];Y=[]
    for o in O:
        for l in o['L']:
            if l['s'] not in S: continue
            for j in range(0,len(l['d'])):
                if l['ok'][j] and l['d'][j]<=D and l['t'][j] not in(None,'unknown'): X.append(l['y'][j]);Y.append(l['t'][j])
    return np.array(X,float),np.array(Y)
def soft(z): e=np.exp(z-z.max(1,keepdims=True));return e/e.sum(1,keepdims=True)
def cvt(O,S,ix,C=.02):
    f=folds(O);P=[];Y=[];cl=None
    for q in range(5):
        m=MGAM(ix,C).fit(*tdata([o for o,k in zip(O,f) if k!=q],S));X,y=tdata([o for o,k in zip(O,f) if k==q],S);P.append(soft(m.z(X)));Y.append(y);cl=m.cl
    return np.vstack(P),np.concatenate(Y),cl
def rep(n,P,Y,cl):
    a=np.array(cl)[P.argmax(1)];c=P.max(1);s='%-28s right %.3f'%(n,(a==Y).mean())+' | recall '+' '.join('%s %.2f'%(t,(a[Y==t]==t).mean()) for t in cl)+' | precision '+' '.join('%.2f'%((Y[a==t]==t).mean() if (a==t).any() else 0) for t in cl)
    print(s+' | sure>=.5: %.2f of points, right %.2f; >=.6: %.2f, %.2f'%((c>=.5).mean(),(a==Y)[c>=.5].mean(),(c>=.6).mean(),(a==Y)[c>=.6].mean()),flush=True)
if __name__=='__main__':
    R={'eu':('eu.jl',['850','vort']),'nat':('nat.jl',['850','vort']),'nam':('nam.jl',['s2','vort'])};A=list(range(len(YN)));G={'wind':[0,1],'trend':[2,3],'displacement':[4],'contrast':[5,6],'warm ridge':[7,8,9],'occlusion score':[10],'tilt':[11],'vorticity, ascent, deformation':[12,16,17],'position to low':[13,14,15]}
    for r,(fn,S) in R.items():
        O=load(fn,(lambda o:o['valid'][5:7]=='09') if r=='eu' else (lambda o:False));print(r);rep('all',*cvt(O,S,A));rep('without position to low',*cvt(O,S,[i for i in A if i not in G['position to low']]))
        for g in G:
            if g!='position to low': rep('without '+g,*cvt(O,S,[i for i in A if i not in G[g]]))
        rep('wind only',*cvt(O,S,[0,1]))
