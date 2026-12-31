# V38 final report: python3 fusion_final.py out.jsonl ...   (output of review.js with FUSION=1)
import sys,json;sys.path.insert(0,'/tmp/s0/v8');from rv import *
PN=['RAW OFD','SYN-0.1','ZONE-AWARE','CONTINUOUS','925 hPa','SURFACE v36.4','SYSTEMS v36.6','FUSION','FUSION without consolidation','FUSION thermal','FUSION dynamical','FUSION novort']
def tyrep(O,k):
    T={};n=0;c=0;ok=0
    for o in O:
        for f in o['F']:
            if f['t']=='unknown': continue
            d,ty=f['pr'][k][:2]
            if d>150: continue
            n+=f['w'];t=T.setdefault(f['t'],[0,0]);t[0]+=f['w'];t[1]+=f['w']*(ty==f['t']);c+=f['w']*(ty!='uncl');ok+=f['w']*(ty==f['t'])
    D={}
    for o in O:
        for x in o['P'][k]['D']:
            if x[1]<=150 and x[3] not in(None,'unknown'): q=D.setdefault(x[2],[0,0]);q[0]+=x[0];q[1]+=x[0]*(x[2]==x[3])
    return 'right %.2f of located | typed %.2f, right among typed %.2f | recall %s | precision %s'%(ok/n,c/n,ok/max(1,c),' '.join('%s %.2f'%(t,v[1]/v[0]) for t,v in sorted(T.items())),' '.join('%s %.2f'%(t,v[1]/v[0]) for t,v in sorted(D.items()) if t in('cold','warm','occl','stat')))
def ci(A,i,j,n=1000):
    v=[sc(A[rng.integers(0,len(A),len(A))])[i][j] for _ in range(n)];return np.percentile(v,[2.5,97.5])
for fn in sys.argv[1:]:
    O=load(fn);print('\n=====',fn,len(O),'charts, analysed km per chart',round(sum(f['w'] for o in O for f in o['F'])/len(O)));F=arr(O,'FUSION')
    for k in PN:
        A=arr(O,k);p,r,c=sc(A);off=[f['pr'][k][0] for o in O for f in o['F'] if f['pr'][k][0]<=250];q=cont(O,k);print('%-29s P %s | R %s | CSI %s | offs %d | lines %.1f km %d mean %d iso %.1f dup %.1f | longest %.2f pieces %.2f'%(k,p.round(2),r.round(2),c.round(3),np.median(off),*[np.mean([o['P'][k][z] for o in O]) for z in('n','km')],sum(o['P'][k]['km'] for o in O)/sum(o['P'][k]['n'] for o in O),*[np.mean([o['P'][k][z] for o in O]) for z in('iso','par')],*q))
    print('FUSION CSI ranges',[(t,ci(F,2,i).round(3).tolist()) for i,t in enumerate(TH)])
    for k in PN:
        if k=='FUSION': continue
        A=arr(O,k);d=[sc(F)[2][i]-sc(A)[2][i] for i in range(4)];w=np.mean([sc(F[j:j+1])[2][3]>sc(A[j:j+1])[2][3] for j in range(len(O))]);print('  FUSION minus %-29s'%k,' '.join('%d: %+.3f [%+.3f %+.3f]'%(TH[i],d[i],*boot(F,A,i)) for i in range(4)),'| better on %.0f %% of charts'%(100*w))
    for k in('ZONE-AWARE','SURFACE v36.4','SYSTEMS v36.6','FUSION'): print('  type %-15s'%k,tyrep(O,k))
    for st in('deepening','steady','filling','no low within 1000 km'):
        X=[(f['w'],f) for o in O for f in o['F'] if f['st']==st];W=sum(w for w,_ in X)
        if W: print('  %-22s %6d km recall 100/250:'%(st,W),' '.join('%s %.2f/%.2f'%(k,sum(w for w,f in X if f['pr'][k][0]<=100)/W,sum(w for w,f in X if f['pr'][k][0]<=250)/W) for k in('CONTINUOUS','SYSTEMS v36.6','FUSION')),'| occl %.2f/%.2f'%tuple((lambda Y:(sum(w for w,f in Y if f['pr']['FUSION'][0]<=150 and f['pr']['FUSION'][1]=='occl')/max(1,sum(w for w,_ in Y)),sum(w for w,_ in Y)/W))([x for x in X if x[1]['t']=='occl'])))
