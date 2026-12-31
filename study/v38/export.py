# fits the final regional models on all development dates and writes fusion_model.json
from fu import *;import ty
import sys;V=sys.argv[1];ALL=range(len(FN));C=dict(eu=('eu.jl',['850','vort'],-.4,-.9),nat=('nat.jl',['850','vort'],-.5,-.9),nam=('nam.jl',['s2','vort'],-.6,-.7));J=dict(version='FUSION-0.1',note='additive logistic models, weights in points (log odds); fitted on development dates only: Europe DWD March to August 2026 (72 charts), W Atlantic and N America NOAA WPC (229 and 240 charts)',regions={})
r=lambda a,n=4:[round(float(x),n) for x in a]
for k,(fn,S,h,l) in C.items():
    IX=[i for i in ALL if (GR[i]!='ground' or k=='nam') and (V!='thermal' or GR[i] in('thermal','vertical')) and (V!='dynamical' or GR[i] in('vorticity','deformation','convergence'))];S=[x for x in S if x!='vort'] if V=='novort' else S;O=load(fn,(lambda o:o['valid'][5:7]=='09') if k=='eu' else (lambda o:False));g=train(O,S,IX);T=ty.MGAM(list(range(len(ty.YN)))).fit(*ty.tdata(O,S));J['regions'][k]=dict(src=S,b=round(g.b,4),f={FN[i]:dict(k=r(a),w=r(w)) for i,a,w in zip(g.ix,g.k,g.w)},hi=h,lo=l,first='vort',types=dict(cl=T.cl,b=r(T.b),f={ty.YN[i]:dict(k=r(a),w=[r(q) for q in W]) for i,a,W in zip(T.ix,T.k,T.w)}),n=len(O));print(k,len(O),T.cl)
json.dump(J,open('/home/claude/sierra-synoptic-worker/'+('fusion_model.json' if V=='full' else 'study/fusion_model_%s.json'%V),'w'),separators=(',',':'))
