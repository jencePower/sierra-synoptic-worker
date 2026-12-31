from rv import *;from fail import prep,cat
O=load('i?.jl')+load('d?.jl');K,BG=prep(O);ix={n:i for i,n in enumerate(K)};q={n:np.percentile(BG[n],80) for n in('zeta925','lapp','conv925','conv10','shift10','zeta10')}
B=[b for o in O for b in o['B'] if b['pr']['CONTINUOUS']>150];n=len(B);print('background points without a line',n)
print('chance: other level within 150',sum(min(b['pr'][z] for z in('925 hPa','x1km','x700'))<=150 for b in B)/n,'2m',sum(b['pr']['x2m']<=150 for b in B)/n,'dyn>=3',sum(sum((b['x'][ix[m]] or 0)>=q[m] for m in q)>=3 for b in B)/n)
F=[(f,o) for o in O for f in o['F'] if f['pr']['CONTINUOUS'][0]>150];W=sum(f['w'] for f,_ in F);s=lambda c:sum(f['w'] for f,_ in F if c(f))/W
print('missed or misplaced points: other level',s(lambda f:min(f['pr'][z][0] for z in('925 hPa','x1km','x700'))<=150),{z:round(s(lambda f:f['pr'][z][0]<=150),3) for z in('925 hPa','x1km','x700','x2m','RAW OFD')},'chance',{z:round(sum(b['pr'][z]<=150 for b in B)/n,3) for z in('925 hPa','x1km','x700','x2m','RAW OFD')})
print('dyn>=3',s(lambda f:sum((f['x'][ix[m]] or 0)>=q[m] for m in q)>=3),'overall truth',sum(f['w'] for o in O for f in o['F'] if sum((f['x'][ix[m]] or 0)>=q[m] for m in q)>=3)/sum(f['w'] for o in O for f in o['F']))
lo=[(f['w'],f['dl'],f['le']) for o in O for f in o['F'] if f['dl']<=600];print('DWD low to IFS low, median km',np.median([x[2] for x in lo if x[2]<900]),'share >300 km',np.mean([x[2]>300 for x in lo]))
