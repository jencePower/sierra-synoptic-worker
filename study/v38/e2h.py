from fu import *
def cv(O,S,ix,extra=[],C=.02):
    f=folds(O)
    for q in range(5):
        tr=[o for o,k in zip(O,f) if k!=q];mo={o['valid'][:7] for o,k in zip(O,f) if k==q};g=train(tr+[o for o in extra if o['valid'][:7] not in mo],S,ix,C).z
        for o in [o for o,k in zip(O,f) if k==q]: o['z']=[g(l['m']) if l['s'] in S else None for l in o['L']]
