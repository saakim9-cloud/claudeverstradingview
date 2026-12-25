# Rejoue la logique exacte du script Pine sur bougies 15 min (HistData BID) : ordre a la cloture 9h00/13h00, execution a l'ouverture suivante, 1 tick de slippage
import sys,numpy as np,pandas as pd
Z=np.load(sys.argv[1]); D=pd.DatetimeIndex(Z["days"]); T=1e-5
def bars(k,f): 
    a=Z[k].reshape(len(D),96,15); import warnings; warnings.simplefilter("ignore")
    return f(a)
first=lambda a: np.take_along_axis(a,np.isfinite(a).argmax(2)[...,None],2)[...,0]
o,h=bars("o",first),bars("h",lambda a:np.nanmax(a,2)); out=[]; refus=0
for i,d in enumerate(D):
    if d.dayofweek not in(1,2,3,4) or not np.isfinite(o[i,35]) or not np.isfinite(o[i,36]): continue
    e=o[i,36]-T; refus+=(e*1e5>1e5); stop=e+400*T; x=None
    for b in range(36,96):
        if b>=52 and np.isfinite(o[i,b]): x=o[i,b]+T; break
        if np.isfinite(h[i,b]) and h[i,b]>=stop-1e-9: x=max(stop,o[i,b])+T; break
    if x is not None: out.append((d,(e-x)*1e5-7))
r=pd.Series(dict(out)); q=r.cumsum(); w=r[r>0].sum(); l=-r[r<0].sum()
print(f"trades {len(r)} net {r.sum():.0f} gagnants {100*(r>0).mean():.1f}% PF {w/l:.3f} DD {(q.cummax().clip(lower=0)-q).max():.0f} moy {r.mean():.1f}")
print("trades dont le notionnel depasse 100 000 $ :",refus,"sur",len(r)); print({int(y):round(v) for y,v in r.groupby(r.index.year).sum().items()})
print("depuis 2025-12-24 :",len(r['2025-12-24':]),"trades, net",round(r['2025-12-24':].sum()))
