from rv import *
B=lambda x,y:-49<=x<=-31 and 39<=y<=61 and x<=-60+1.5*(y-38)
for p,ks in((('d?.jl','i?.jl'),('CONTINUOUS','SURFACE v36.4','SYSTEMS v36.6')),(('nat.jl',),('CONTINUOUS','SURFACE v36.4','SYSTEMS v36.6'))):
    O=[o for q in p for o in load(q)]
    for k in ks:
        F=[(f['w'],f['pr'][k][0]) for o in O for f in o['F'] if B(*f['p'])];D=[(x[0],x[1]) for o in O for x in o['P'][k]['D'] if B(x[5],x[6])];W=sum(w for w,_ in F);V=sum(w for w,_ in D)
        r=[sum(w for w,d in F if d<=t)/W for t in TH];q=[sum(w for w,d in D if d<=t)/V for t in TH];print(p[0],k,'n',len(O),'p',np.round(q,3),'r',np.round(r,3),'CSI',np.round([csi(a,b) for a,b in zip(q,r)],3))
