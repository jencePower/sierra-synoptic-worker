from fu import *;from frag import cont,L_
import sys,collections
def ld(f):
    O=[json.loads(l) for l in open(f)]
    for o in O:
        o['tp']=np.array([t[:2] for t in o['T']],float);o['tw']=np.array([t[2] for t in o['T']],float)
        for k in('raw','L'): o[k]=[dict(p=np.array([q[:2] for q in l],float),ok=np.array([q[2]>0 for q in l]),d=np.array([q[3] for q in l],float),o=[q[6] for q in l],t=[q[4] for q in l],ty=[q[7] for q in l],z=[q[5] for q in l],s=[q[8] for q in l]) for l in o[k]]
    return O
def frag(O,k):
    a=np.array([x for o in O for x in cont(o,o[k])]);n=np.mean([len(o[k]) for o in O]);q=np.mean([sum(L_(l['p']) for l in o[k]) for o in O]);return 'lines %.1f, %d km, mean %d km | longest %.2f pieces/1000 km %.2f'%(n,q,q/n,np.average(a[:,0],weights=a[:,1]),a[:,2].mean())
if __name__=='__main__':
    for f in sys.argv[1:]:
        O=ld(f);print(f,len(O))
        for k in('raw','L'): p,r,c=sc([row(o,o[k]) for o in O]);print('  %-4s P %s R %s CSI %s | %s'%(k,p.round(2),r.round(2),c.round(3),frag(O,k)))
        K=collections.defaultdict(list)
        for o in O:
            for l in o['L']:
                for a,g,d in zip(l['ok'],l['o'],l['d']):
                    if a: K[g].append(d)
        print('  added points by proof: '+' | '.join('%s n=%d within 100/250: %.2f %.2f'%(g,len(v),np.mean(np.array(v)<=100),np.mean(np.array(v)<=250)) for g,v in K.items()),'| joins',collections.Counter(j['kind'] for o in O for j in o['J']),'tested',sum(o['tested'] for o in O))
