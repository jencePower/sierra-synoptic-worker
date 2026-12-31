from rv import *
De,In=load('d?.jl'),load('i?.jl')
def kmm(a,b):
    if not len(b): return np.full(len(a),999.)
    la=(a[:,None,1]+b[None,:,1])/2;return np.hypot((a[:,None,0]-b[None,:,0])*111.2*np.cos(np.radians(la)),(a[:,None,1]-b[None,:,1])*111.2).min(1)
BASE='CONTINUOUS'
for O in(De,In):
    for o in O:
        o['tp']=np.array([f['p'] for f in o['F']]);o['tw']=np.array([f['w'] for f in o['F']]);o['td']=np.array([f['pr'][BASE][0] for f in o['F']],float);D=o['P'][BASE]['D'];o['dp']=np.array([[x[5],x[6]] for x in D]);o['dw']=np.array([x[0] for x in D]);o['dd']=np.array([x[1] for x in D],float);o['q']={}
        for k,L in o['R'].items():
            z=[]
            for s,P in L:
                P=np.array(P);a=kmm(P,o['dp']);keep=a>200;
                # only the parts away from the existing lines, at least 200 km long
                i=0
                while i<len(P):
                    if not keep[i]: i+=1;continue
                    e=i
                    while e<len(P)-1 and keep[e+1]: e+=1
                    if e-i>=4: Q=P[i:e+1];z.append((s,Q,kmm(Q,o['tp']),kmm(o['tp'],Q)))
                    i=e+1
            o['q'][k]=z
def union(O,k,t):
    r=np.zeros((len(O),10));ad=np.zeros(5)
    for n,o in enumerate(O):
        S=[x for x in o['q'][k] if x[0]>=t] if k else [];td=o['td'].copy();dd=[o['dd']];dw=[o['dw']]
        for s,Q,a,b in S: td=np.minimum(td,b);dd.append(a);dw.append(np.full(len(a),50.));ad+=np.r_[50*len(a),[50*(a<=v).sum() for v in TH]]
        dd=np.concatenate(dd);dw=np.concatenate(dw);r[n]=[o['tw'].sum(),dw.sum()]+[o['tw'][td<=v].sum() for v in TH]+[dw[dd<=v].sum() for v in TH]
    return r,ad
def bo(A,B,i): 
    v=[]
    for _ in range(800): j=rng.integers(0,len(A),len(A));v.append(sc(A[j])[2][i]-sc(B[j])[2][i])
    return np.percentile(v,[2.5,97.5])
b0,_=union(De,None,0);bi,_=union(In,None,0);print('base dev',sc(b0)[2].round(3),'ind',sc(bi)[2].round(3))
# chance: precision of a random line = share of the map within d of an analysed front
g=np.array([[lo,la] for la in range(36,68,2) for lo in range(-49,30,3)],float);w=np.cos(np.radians(g[:,1]));print('chance precision ind 50/100/150/250',[round(float(np.mean([(w*((kmm(g,o['tp'])<=t)&(kmm(g,o['dp'])>200))).sum()/(w*(kmm(g,o['dp'])>200)).sum() for o in In])),3) for t in TH])
for k in De[0]['R']:
    al=np.array([x[0] for o in De for x in o['q'][k]]);best=None
    for q in(50,60,70,80,85,90,93,96,98):
        t=np.percentile(al,q);A,ad=union(De,k,t);c=sc(A)[2][3]
        if best is None or c>best[0]: best=(c,t,q)
    A,ad=union(De,k,best[1]);I,ai=union(In,k,best[1]);print('%-9s thr %.3g (top %d%%) dev dCSI250 %+.3f | ind dCSI250 %+.3f [%+.3f %+.3f] dCSI100 %+.3f | added km/chart %d precision %s'%(k,best[1],100-best[2],best[0]-sc(b0)[2][3],sc(I)[2][3]-sc(bi)[2][3],*bo(I,bi,3),sc(I)[2][1]-sc(bi)[2][1],ai[0]/len(In),' '.join('%.2f'%v for v in ai[1:]/ai[0])))
