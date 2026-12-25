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
r=an.run(); print("== BASE 9h-13h vente, SL40\n",s(r)); y=r.usd.groupby(r.index.year).sum().round().astype(int); print(y.to_dict(),"annees>0",(y>0).sum(),"/",len(y))
o=r[:"2014"]; print("2003-14 gagnants",round((o.usd>0).mean()*100,1),"DD",round((o.usd.cumsum().cummax()-o.usd.cumsum()).max()),"avec 1.5 pip de spread d'epoque:",round((o.usd-12).sum()))
print("== AUTRES FENETRES (academiques) sans stop, frais 1 pip")
A=(1,2,3,4);W=(0,1,2,3,4)
for n,a,b,sd in(("vente 8h-13h15 avant fix BCE",480,795,-1),("achat apres fix BCE 13h15-14h30",795,870,1),("vente 14h30-16h avant fix Londres",870,960,-1),("achat apres fix Londres 16h-21h",960,1260,1),("achat apres fix 16h-18h",960,1080,1),("achat 13h-21h",780,1260,1),("vente heures Europe 8h-16h",480,960,-1),("achat nuit/Tokyo 21h30.. 0h-1h",0,60,1),("achat 0h-7h",0,420,1),("vente 7h-9h",420,540,-1)):
    print(f"{n:36s}",s(an.run(a,b,None,sd,W)))
print("== FILTRES sur 9h-13h (choix sur 2015-20, verif ailleurs)")
C=G["c"]; last=pd.Series(pd.DataFrame(C).ffill(axis=1).iloc[:,-1].values,index=days); wd=last[days.dayofweek<5]
px9=pd.Series(G["o"][:,540],index=days); hi=pd.Series(np.nanmax(np.where(np.isnan(G["h"]),-9,G["h"]),1),index=days); lo=pd.Series(np.nanmin(np.where(np.isnan(G["l"]),9,G["l"]),1),index=days); rg=(hi-lo)[days.dayofweek<5]
atr=rg.rolling(20).mean().shift(1)*1e4; prev=wd.shift(1); ma=wd.rolling(50).mean().shift(1); nuit=(px9.reindex(wd.index)-prev)*1e4
D=pd.DataFrame(dict(atr=atr,med=atr.rolling(250).median(),tr=prev-ma,nuit=nuit,r1=(prev-prev.shift(1))*1e4)); q=r.join(D)
for n,m in(("volatilite haute",q.atr>q.med),("volatilite basse",q.atr<=q.med),("tendance baissiere MM50",q.tr<0),("tendance haussiere MM50",q.tr>0),("nuit en hausse",q.nuit>0),("nuit en baisse",q.nuit<=0),("veille en hausse",q.r1>0),("veille en baisse",q.r1<=0),("mardi-mercredi",q.index.dayofweek.isin([1,2])),("hors 1er jour du mois..5",q.index.day>5),("5 derniers jours du mois",q.index.day>=25)): print(f"{n:28s}",s(q[m]))
print("== TENDANCE daily (0.7+0.3 pip/changement, 1 lot)")
c=wd.dropna(); d=c.diff()*1e5
for n,k in(("1 mois",21),("3 mois",63),("6 mois",126),("12 mois",252)):
    p=np.sign(c-c.shift(k)).shift(1); u=(p*d-p.diff().abs()*5).dropna().to_frame("usd"); print(f"momentum {n:8s}",s(u))
sp=np.load(f"{S}/SPXUSD.npz"); sd=pd.Series(pd.DataFrame(sp["c"]).ffill(axis=1).iloc[:,-1].values,index=pd.DatetimeIndex(sp["days"])); sd=sd[sd.index.dayofweek<5].dropna()
print("== FIN DE MOIS : sens = S&P du mois (hausse -> achat EURUSD) dernier jour ouvre, 9h-16h")
e=an.run(540,960,None,1,W,comm=0,spr=0); L=e.groupby(e.index.to_period("M")).tail(1); sg=[]
for t in L.index:
    m=sd[(sd.index<t)&(sd.index>=t.replace(day=1)-pd.Timedelta(days=4))]; sg.append(np.sign(m.iloc[-1]/m.iloc[0]-1) if len(m)>10 else np.nan)
L=L.assign(usd=L.usd*np.array(sg)-10).dropna(); L=L[L.usd!=-10]; print("n",len(L),round(L.usd.sum()),"t",round(L.usd.mean()/L.usd.std()*len(L)**.5,2))
