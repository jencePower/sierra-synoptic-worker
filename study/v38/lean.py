import e1;from fu import *;from e1 import ALL;from e2h import cv;import sys
from abl_c import CFG
fn,S,h,lo=CFG[sys.argv[1]];O=load(fn,(lambda o:o['valid'][5:7]=='09') if sys.argv[1]=='eu' else (lambda o:False));BN={'vort':3}
def run(ix,C=.02): cv(O,S,ix,C=C);return [row(o,select(o,S,o['z'],h,lo,BN)) for o in O]
F0=[i for i in ALL if GR[i]!='ground'];A0=run(F0);c0=sc(A0)[2];print(sys.argv[1],'all 31',c0.round(3))
for n,L in (('lean 17','Gthw850 con850 con925 nlev n700 zeta925 zeta700 def925 fgthw925 conv10 up700 shift10 dthw persmin F925 dlow circ'),('lean 12','Gthw850 con850 nlev zeta925 zeta700 fgthw925 conv10 up700 shift10 dthw persmin F925'),('lean 8','Gthw850 con850 nlev zeta925 fgthw925 up700 dthw persmin')):
    A=run([FN.index(x) for x in L.split()]);c=sc(A)[2];print(n,c.round(3),'d100 %+.3f [%+.3f %+.3f] d250 %+.3f [%+.3f %+.3f]'%(c[1]-c0[1],*bo(A,A0,1,400),c[3]-c0[3],*bo(A,A0,3,400)),flush=True)
