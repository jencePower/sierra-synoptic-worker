from cl import *
OLD=('comb','trk','old','odia');J=dict(version='FTYPE-0.1',note='additive multinomial models for the type of FUSION lines, development dates only; types without enough evidence stay open',tw=.5,win=2,cost=2,open=.35,rel=.5,con=1.5,groups={n:g for g in G for n in G[g]},regions={})
for k,f in(('eu','eu.jl'),('nat','nat.jl'),('nam','nam.jl')):
    O=load(f);ix=ALL if k=='nat' else [IX[n] for h in G if h not in OLD for n in G[h]];X,Y=XY(O);m=M(ix,.005).fit(X,Y);n={t:(Y==t).sum() for t in set(Y)};pr=[float((np.mean(list(n.values()))/n[t])**.5) for t in m.cl]
    J['regions'][k]=dict(cl=[str(c) for c in m.cl],b=[round(float(x),4) for x in m.b],prior=[round(x,3) for x in pr],f={FT[i]:dict(k=[round(float(v),4) for v in a],w=[[round(float(v),4) for v in q] for q in W]) for i,a,W in zip(m.ix,m.k,m.w)});print(k,len(O),m.cl,pr)
json.dump(J,open('/home/claude/sierra-synoptic-worker/ftype_model.json','w'),separators=(',',':'))
