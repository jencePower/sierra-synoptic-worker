import json,glob,numpy as np
TH=(50,100,150,250);TY=('cold','warm','occl')
def load(pat): return [json.loads(l) for f in sorted(glob.glob(pat)) for l in open(f)]
PN=['RAW OFD','SYN-0.1','ZONE-AWARE','CONTINUOUS','925 hPa','SURFACE v36.3','SURFACE v36.4','SYSTEMS v36.5','SYSTEMS v36.6']
def csi(p,r): return 0 if min(p,r)<=0 else 1/(1/p+1/r-1)
def arr(O,k):
    """per case: truth hits, det hits"""
    R=[]
    for o in O:
        F=[(f['w'],f['pr'][k][0],f['t'],f['pr'][k][1]) for f in o['F']];D=o['P'][k]['D']
        w=np.array([x[0] for x in F]);d=np.array([x[1] for x in F]);W=np.array([x[0] for x in D]);E=np.array([x[1] for x in D])
        R.append([w.sum(),W.sum()]+[w[d<=t].sum() for t in TH]+[W[E<=t].sum() for t in TH])
    return np.array(R)
def sc(A):
    s=A.sum(0);r=s[2:6]/s[0];p=s[6:10]/s[1];return p,r,np.array([csi(a,b) for a,b in zip(p,r)])
def cont(O,k):
    """share of each analysed front covered by its longest single line; lines per front; whole / broken"""
    a=[];n=[]
    for o in O:
        G={}
        for f in o['F']: G.setdefault(f['i'],[]).append((f['w'],f['pr'][k][0],f['pr'][k][2]))
        for i,v in G.items():
            t=sum(x[0] for x in v)
            if t<500: continue
            c={}
            for w,d,l in v:
                if d<=250: c[l]=c.get(l,0)+w
            q=sum(c.values())
            if q<.5*t: continue
            a.append((max(c.values())/q,t));n.append(sum(1 for z in c.values() if z>=100)/t*1000)
    a=np.array(a);return np.average(a[:,0],weights=a[:,1]),np.mean(n)
def types(O,k):
    M={}
    for o in O:
        for f in o['F']:
            if f['t']=='unknown': continue
            d,ty=f['pr'][k][:2]
            if d<=150: M[f['t'],ty]=M.get((f['t'],ty),0)+f['w']
    return M
rng=np.random.default_rng(3)
def boot(A,B,i=3,n=1000):
    v=[]
    for _ in range(n):
        j=rng.integers(0,len(A),len(A));v.append(sc(A[j])[2][i]-sc(B[j])[2][i])
    return np.percentile(v,[2.5,97.5])
def table(O,ks=PN,ref='SURFACE v36.4'):
    Rf=arr(O,ref);print('charts',len(O),'analysed km per chart',round(Rf[:,0].mean()))
    print('%-16s %-24s %-24s %-24s offs iso  km  n  | longest  pieces/1000km | type ok (cold warm occl) of 3 / incl. none'%('','precision 50/100/150/250','recall','CSI'))
    for k in ks:
        A=arr(O,k);p,r,c=sc(A);cd=[f['pr'][k][0] for o in O for f in o['F'] if f['pr'][k][0]<=250];q=cont(O,k);M=types(O,k);a=sum(M.values());ok=sum(v for (t,d),v in M.items() if t==d);typed=sum(v for (t,d),v in M.items() if d in('cold','warm','occl'))
        ci=boot(A,Rf) if k!=ref else (0,0)
        f=lambda v:' '.join('%.3f'%x for x in v);per=lambda t:sum(v for (x,d),v in M.items() if x==t and d==t)/max(1,sum(v for (x,d),v in M.items() if x==t))
        print('%-16s %s | %s | %s | %3d %.1f %5d %4.1f | %.2f %.2f | %.2f %.2f | %s | dCSI250 %+.3f [%+.3f %+.3f]'%(k,f(p),f(r),f(c),np.median(cd),np.mean([o['P'][k]['iso'] for o in O]),np.mean([o['P'][k]['km'] for o in O]),np.mean([o['P'][k]['n'] for o in O]),*q,ok/typed,ok/a,' '.join('%.2f'%per(t) for t in TY),c[3]-sc(Rf)[2][3],*ci))
if __name__=='__main__':
    import sys
    O=load(sys.argv[1]);table(O);table(O,['x700','x1km','x2m','xZONE track-led','xZONE existing'])
