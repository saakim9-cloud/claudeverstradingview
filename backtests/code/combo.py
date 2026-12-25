import more; from more import *
from synth import rw
# controle : prix aleatoires, sans frais
z=[]
for s in range(10):
    q=[x[:1440*1000].reshape(1000,1440) for x in rw(s+300,1450000)]; z.append(noise(*q,T(9,30),T(16),0.,30,1.)[0])
z=np.concatenate(z);z=z[np.isfinite(z)];print("controle aleatoire Nasdaq momentum: moy",round(z.mean(),3),"pb t",round(z.mean()/z.std()*len(z)**.5,2))
sys.argv[1]=S+"/m1.npz"; import an
Z=[np.load(f"{S}/{x}.npz") for x in("m0","m1")]; an.days=pd.DatetimeIndex(np.r_[Z[0]["days"],Z[1]["days"]]); an.O,an.H,an.Lo,an.C=(np.vstack([a[k] for a in Z]) for k in "ohlc"); an.dw=an.days.dayofweek.values
def eur(x=0.): r=an.run(585,780,40,-1,(0,1,2,3,4),extra=x); return r.usd/(r.e*1e5)*100
un,Gn=get(("n0","n1")); 
def nas(c=1.5): 
    r,nt=noise(*[Gn[k] for k in "ohlc"],T(9,30),T(16),c,30,1.); s=pd.Series(r/100,index=un).dropna(); return s,pd.Series(nt,index=un)[s.index]
def st(n,s):
    q=s.cumsum();y=s.groupby(s.index.year).sum(); m=s.groupby(s.index.to_period("M")).sum(); dd=q.cummax().clip(lower=0)-q
    print(f"{n:22s} {s.mean()*252:+6.2f}%/an vol {s.std()*252**.5:5.2f}% Sharpe {s.mean()/s.std()*252**.5:+.2f} t{s.mean()/s.std()*len(s)**.5:+.1f} pire baisse {dd.max():.1f}% annees>0 {(y>0).sum()}/{len(y)} mois>0 {100*(m>0).mean():.0f}%")
N,nt=nas(); print("trades Nasdaq/jour",round(nt.mean(),2))
def build(E,N):
    ix=E.index.union(N.index); ix=ix[ix>=N.index[0]]; d=pd.DataFrame({"E":E.reindex(ix).fillna(0),"N":N.reindex(ix).fillna(0)}); w=(5/252**.5)/d.rolling(60).std().shift(1); d2=(d*w).dropna(); return d2,w
for lab,x,c in(("frais normaux",0.,1.5),("frais eleves (+0.5 pip, 3 pts)",.5,3.)):
    d,w=build(eur(x),nas(c)[0]); d["C"]=(d.E+d.N)/2; print("=====",lab,"| chaque ligne vise 5% de volatilite")
    for p,a,b in(("tout",'2011','2026'),("2011-14",'2011','2014'),("2015-20",'2015','2020'),("2021-26",'2021','2026')):
        print("--",p,"correlation",round(d.E[a:b].corr(d.N[a:b]),2)); 
        for k,n in(("E","EURUSD seul"),("N","Nasdaq seul"),("C","combinaison")): st(n,d[k][a:b]*(5/(d[k].std()*252**.5)) )
    if x==0:
        print({int(k):tuple(round(v,1) for v in r) for k,r in d[["E","N","C"]].groupby(d.index.year).sum().iterrows()}); f=5/(d.C.std()*252**.5); l=w.loc["2026"].median(); print("levier median 2026 pour 5%: EURUSD x",round(l.E/2*f,2),"Nasdaq x",round(l.N/2*f,2)); m=d[["E","N"]].groupby(d.index.to_period("M")).sum(); print("mois ou EURUSD perd: Nasdaq gagne dans",round(100*(m.N[m.E<0]>0).mean()),"%")
