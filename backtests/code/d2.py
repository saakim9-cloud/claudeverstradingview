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
R=[]
for a in range(420,735,15):
    for b in range(750,826,15):
        for ds,dn in(((0,1,2,3,4),"lun-ven"),((1,2,3,4),"mar-ven")):
            u=an.run(a,b,40.,-1,ds).usd; v=[u[x:y] for _,x,y in P]; t=[z.mean()/z.std()*len(z)**.5 for z in v]; w=u["2015":]; R.append((f"{a//60}h{a%60:02d}",f"{b//60}h{b%60:02d}",dn,*[round(z.mean(),1) for z in v],*[round(z,1) for z in t],round(w.mean()/w.std()*len(w)**.5,1),round(w.sum())))
R=pd.DataFrame(R,columns="deb fin jours m03 m15 m21 t03 t15 t21 t15_26 net15_26".split())
print("CHOISI SUR 2003-14\n",R.sort_values("t03",ascending=False).head(8).to_string(index=False)); print("rang de 9h-13h mar-ven sur 2003-14:",(R.t03>R[(R.deb=="9h00")&(R.fin=="13h00")&(R.jours=="mar-ven")].t03.iloc[0]).sum()+1,"/",len(R))
R["min"]=R[["t03","t15","t21"]].min(axis=1); print("PLUS STABLE (pire periode la meilleure)\n",R.sort_values("min",ascending=False).head(6).to_string(index=False))
print("sortie, depart 9h, lun-ven\n",R[(R.deb=="9h00")&(R.jours=="lun-ven")].to_string(index=False))
def line(n,r):
    u=r.usd;q=u.cumsum();y=u.groupby(u.index.year).sum(); print(f"{n:26s} n={len(u)} net {u.sum():.0f} moy {u.mean():.1f} t{u.mean()/u.std()*len(u)**.5:.1f} gagn {100*(u>0).mean():.1f}% DD {(q.cummax()-q).max():.0f} annees>0 {(y>0).sum()}/{len(y)}")
print("2003-2026 complet"); W=(0,1,2,3,4)
line("9h-13h mar-ven",an.run()); line("8h-13h lun-ven",an.run(480,780,40,-1,W)); line("8h-13h mar-ven",an.run(480,780)); line("moitie 8h + moitie 9h",None or pd.concat([an.run(480,780).assign(usd=lambda d:d.usd/2),an.run().assign(usd=lambda d:d.usd/2)]).groupby(level=0).usd.sum().to_frame())
x=an.run(); print("0.5 pip de cout en plus, 2015-26:",round((x["2015":].usd-5).sum()))
