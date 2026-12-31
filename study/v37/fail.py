from rv import *;import sys
def prep(O):
    K=O[0]['K'];BG={k:np.array([b['x'][i] for o in O for b in o['B'] if b['x'][i] is not None],float) for i,k in enumerate(K)};return K,BG
def cat(O,K,BG,k='CONTINUOUS'):
    ix={n:i for i,n in enumerate(K)};hit=[f for o in O for f in o['F'] if f['pr'][k][0]<=150];G=lambda f:max(f['x'][ix['Gthw850']] or 0,f['x'][ix['Gthw925']] or 0)
    gb=np.array([max(b['x'][ix['Gthw850']] or 0,b['x'][ix['Gthw925']] or 0) for o in O for b in o['B']]);b50,b75=np.percentile(gb,[50,75]);h25=np.percentile([G(f) for f in hit],25);q={n:np.percentile(BG[n],80) for n in('zeta925','lapp','conv925','conv10','shift10','zeta10')}
    out=[]
    for o in O:
        for f in o['F']:
            d,ty=f['pr'][k][:2];t=f['t'];x=f['x'];dyn=sum((x[ix[n]] or 0)>=q[n] for n in q)
            if d<=150:
                if t=='unknown' or ty==t: c='correct' if t!='unknown' else 'located, type not given on the chart'
                elif t=='occl':
                    if f['o2'][0][0]<=150: c='located, occlusion confirmed only in SYSTEMS'
                    elif f['o2'][1][0]<=150: c='occlusion: '+('cyclone association' if 'closed low' in f['o2'][1][1] and 'line' not in f['o2'][1][1] else 'candidate left open')
                    else: c='occlusion: no candidate with enough evidence'
                else: c='type undecided (stationary/unclassified)' if ty in('stat','uncl') else 'type wrong (cold/warm swapped)'
            else:
                g=G(f);m='misplaced' if d<=300 else 'missed'
                if f['pr']['RAW OFD'][0]<=150: c='rejected by the zone filter'
                elif min(f['pr'][z][0] for z in('925 hPa','x1km','x700'))<=150: c='only at another level'
                elif min(f['pr'][z][0] for z in('x2m',))<=150: c='only in the 2 m field'
                elif g>=h25: c='thermal boundary present, line elsewhere or cut'
                elif g>=b75: c='weak thermal boundary, below the thresholds'
                elif dyn>=3: c='no thermal boundary, dynamical signal'
                else: c='no signal in the fields'
                c=m+': '+c
            out.append((f['w'],c,t,f['z'],o['c'],f['p'],dyn,G(f)))
    return out,(b50,b75,h25)
if __name__=='__main__':
    R={}
    for n,p in(('dev',['d?.jl']),('ind',['i?.jl'])):
        O=[o for q in p for o in load(q)];K,BG=prep(O);C,th=cat(O,K,BG);W=sum(c[0] for c in C);print(n,'km',round(W),'G thresholds K/100km: background median, p75, lower quartile of hits',np.round(th,2));R[n]={}
        for c in C: R[n].setdefault(c[1],{}).setdefault(c[2],0);R[n][c[1]][c[2]]+=c[0]
        R[n]={k:(sum(v.values())/W,{t:v.get(t,0)/sum(c[0] for c in C if c[2]==t) for t in('cold','warm','occl')}) for k,v in R[n].items()}
    for k in sorted(set(R['dev'])|set(R['ind']),key=lambda k:(k.split(':')[0]!='correct',k.split(':')[0],-R['ind'].get(k,(0,))[0])):
        a,b=R['dev'].get(k,(0,{})),R['ind'].get(k,(0,{}));print('%-62s dev %5.1f%%  ind %5.1f%%   ind by type: %s'%(k,100*a[0],100*b[0],' '.join('%s %.0f%%'%(t,100*b[1].get(t,0)) for t in('cold','warm','occl'))))
