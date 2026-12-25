import sys; S=sys.argv[1]
import numpy as np,pandas as pd,importlib.util
sys.argv[1]=S+"/m1.npz"; import an
Z0,Z1=[np.load(f"{S}/{x}.npz") for x in("m0","m1")]
G={k:np.vstack([Z0[k],Z1[k]]) for k in "ohlc"}; days=pd.DatetimeIndex(np.r_[Z0["days"],Z1["days"]])
an.O,an.H,an.Lo,an.C=(G[k] for k in "ohlc"); an.days=days; an.dw=days.dayofweek.values; an.yr=days.year.values
P=(("2003-14","2003","2014"),("2015-20","2015","2020"),("2021-26","2021","2026"))
def s(r,c="usd"):
    out=[]
    for n,a,b in P: u=r[c][a:b]; out.append(f"{n} n={len(u)} {u.sum():+7.0f}$ moy{u.mean():+5.1f} t{u.mean()/u.std()*len(u)**.5:+.1f}")
    return " | ".join(out)
W=(0,1,2,3,4)
for n,r in(("9h-13h mar-ven",an.run()),("9h45-13h lun-ven",an.run(585,780,40,-1,W))):
    for a,b in(("2003","2026"),("2003","2014"),("2015","2026")):
        u=r.usd[a:b];q=u.cumsum();y=u.groupby(u.index.year).sum(); print(f"{n} {a}-{b} n={len(u)} net {u.sum():.0f} moy {u.mean():.1f} t{u.mean()/u.std()*len(u)**.5:.1f} gagn {100*(u>0).mean():.1f}% PF {u[u>0].sum()/-u[u<0].sum():.2f} DD {(q.cummax().clip(lower=0)-q).max():.0f} annees {(y>0).sum()}/{len(y)} | +0.5pip {(u-5).sum():.0f} | +1pip {(u-10).sum():.0f}")
    print({int(k):int(v) for k,v in r.usd.groupby(r.index.year).sum().items()})
for a in(575,580,590,595): print(a,round(an.run(a,780,40,-1,W).usd.mean(),1),end=" ; ")
