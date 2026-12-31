from rv import *;import sys
A={'Atlantic W of 30W':lambda p:p[0]<-30,'Atlantic 30-10W':lambda p:-30<=p[0]<-10,'NW Europe+N Sea':lambda p:p[0]>=-10 and p[1]>=50 and p[0]<15,'Central/E Europe':lambda p:p[0]>=15 and p[1]>=45,'Mediterranean':lambda p:p[0]>=-10 and p[1]<45}
def sub(O,f):
    """recall by area only (truth points carry positions)"""
    return [(x['w'],x) for o in O for x in o['F'] if f(x['p'])]
def reg(O):
    for a,f in A.items():
        X=sub(O,f);W=sum(w for w,_ in X);print('%-18s %6d km '%(a,W),' '.join('%s %.2f/%.2f'%(k[-8:],sum(w for w,x in X if x['pr'][k][0]<=100)/W,sum(w for w,x in X if x['pr'][k][0]<=250)/W) for k in('RAW OFD','CONTINUOUS','925 hPa','SURFACE v36.4','SYSTEMS v36.6')))
    for lo,hi,n in((0,300,'low ground/sea'),(300,9000,'above 300 m')):
        X=[(x['w'],x) for o in O for x in o['F'] if lo<=x['z']<hi];W=sum(w for w,_ in X);print('%-18s %6d km '%(n,W),' '.join('%s %.2f/%.2f'%(k[-8:],sum(w for w,x in X if x['pr'][k][0]<=100)/W,sum(w for w,x in X if x['pr'][k][0]<=250)/W) for k in('RAW OFD','CONTINUOUS','925 hPa','SURFACE v36.4','SYSTEMS v36.6')))
    for t in('cold','warm','occl','unknown'):
        X=[(x['w'],x) for o in O for x in o['F'] if x['t']==t];W=sum(w for w,_ in X);print('%-18s %6d km '%(t,W),' '.join('%s %.2f/%.2f'%(k[-8:],sum(w for w,x in X if x['pr'][k][0]<=100)/W,sum(w for w,x in X if x['pr'][k][0]<=250)/W) for k in('RAW OFD','CONTINUOUS','925 hPa','SURFACE v36.4','SYSTEMS v36.6')))
    print('type confusion, CONTINUOUS, km within 150 km');M=types(O,'CONTINUOUS');M2=types(O,'SYSTEMS v36.6')
    for t in('cold','warm','occl'): print('  ',t,{d:round(v) for (x,d),v in M.items() if x==t},'| v36.6',{d:round(v) for (x,d),v in M2.items() if x==t})
    s=[f['pr']['CONTINUOUS'][3] for o in O for f in o['F'] if f['pr']['CONTINUOUS'][3] is not None];s9=[f['pr']['SURFACE v36.4'][3] for o in O for f in o['F'] if f['pr']['SURFACE v36.4'][3] is not None]
    print('signed offset toward cold side: CONTINUOUS median',np.median(s),'quartiles',np.percentile(s,[25,75]),'surface',np.median(s9),np.percentile(s9,[25,75]))
    for t in('cold','warm','occl'):
        z=[f['pr']['CONTINUOUS'][3] for o in O for f in o['F'] if f['t']==t and f['pr']['CONTINUOUS'][3] is not None];z9=[f['pr']['SURFACE v36.4'][3] for o in O for f in o['F'] if f['t']==t and f['pr']['SURFACE v36.4'][3] is not None];print('   ',t,'850:',np.median(z),'surface:',np.median(z9))
if __name__=='__main__': reg(load(sys.argv[1]))
