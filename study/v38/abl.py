import e1;from fu import *;from e1 import ALL;from e2h import cv;import sys
from sklearn.metrics import roc_auc_score as AU
CFG=dict(eu=('eu.jl',['850','vort'],-.4,-.7),nat=('nat.jl',['850','vort'],-.5,-.5),nam=('nam.jl',['s2','vort'],-.6,-.6))
fn,S,h,lo=CFG[sys.argv[1]];O=load(fn,(lambda o:o['valid'][5:7]=='09') if sys.argv[1]=='eu' else (lambda o:False));BN={'vort':3};e1.O=O
def run(ix):
    cv(O,S,ix);A=[row(o,select(o,S,o['z'],h,lo,BN)) for o in O];z=np.concatenate([o['z'][i][l['ok']] for o in O for i,l in enumerate(o['L']) if l['s'] in S]);y=np.concatenate([l['d'][l['ok']]<=150 for o in O for l in o['L'] if l['s'] in S]);return A,AU(y,z)
full,a0=run(ALL);c0=sc(full)[2];print(sys.argv[1],'full CSI',c0.round(3),'AUC %.3f'%a0,flush=True)
G=['thermal','vertical','vorticity','deformation','convergence','time','cyclone','thermal x vorticity','ground']
for g in G:
    ix=[i for i in ALL if GR[i]!=g];A,a=run(ix);c=sc(A)[2];print('without %-20s dCSI100 %+.3f [%+.3f %+.3f] dCSI250 %+.3f [%+.3f %+.3f] dAUC %+.3f'%(g,c[1]-c0[1],*bo(A,full,1,400),c[3]-c0[3],*bo(A,full,3,400),a-a0),flush=True)
for g in G[:7]:
    A,a=run([i for i in ALL if GR[i]==g]);c=sc(A)[2];print('only    %-20s CSI %s AUC %.3f'%(g,c.round(3),a),flush=True)
for n,gs in(('thermal+vertical',('thermal','vertical')),('dynamical (vort,def,conv)',('vorticity','deformation','convergence')),('thermal+vorticity',('thermal','vorticity'))):
    A,a=run([i for i in ALL if GR[i] in gs]);c=sc(A)[2];print('only    %-26s CSI %s AUC %.3f'%(n,c.round(3),a),flush=True)
X=np.vstack([l['m'][l['ok']] for o in O for l in o['L'] if l['s'] in S]);X=np.nan_to_num((X-np.nanmean(X,0))/np.nanstd(X,0));R=np.corrcoef(X.T);print('correlated above .7:',[(FN[i],FN[j],round(R[i,j],2)) for i in ALL for j in ALL if i<j and abs(R[i,j])>.7])
