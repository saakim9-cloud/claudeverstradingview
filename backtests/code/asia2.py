import sys; src=open("asia.py").read(); exec(src[:src.index('x=base(("x0"')])
A,B=slice("2009","2017"),slice("2018","2026"); X=base(("x0","x1"),.32); M=lambda x,a=.35,b=.55:(x.rel>=a)&(x.rel<b); T=lambda x:x.s==x.ma20
def full(n,r):
    q=r.cumsum();y=r.groupby(r.index.year).sum(); z=(r<=0).astype(int); print(f"{n:34s} {f(r[A])} | {f(r[B])} | total {r.sum():+.0f}R DD {(q.cummax().clip(lower=0)-q).max():.0f} annees {(y>0).sum()}/{len(y)} pertes suite {z.groupby((z==0).cumsum()).sum().max()}"); return y
print("tranches de taille du range"); 
for a,b in((0,.2),(.2,.25),(.25,.3),(.3,.35),(.35,.4),(.4,.45),(.45,.5),(.5,.55),(.55,.65),(.65,3)): r=X.r[M(X,a,b)]; print(f"  {a}-{b}",f(r[A]),"|",f(r[B]))
print("seuil minimal seul"); [full(f"range >= {a} ATR",X.r[X.rel>=a]) for a in(.3,.35,.4,.45)]
print({int(k):round(v,1) for k,v in full("range moyen",X.r[M(X)]).items()}); print({int(k):round(v,1) for k,v in full("range moyen + tendance 20j",X.r[M(X)&T(X)]).items()}); full("range>=.35 + tendance 20j",X.r[(X.rel>=.35)&T(X)]); full("range moyen CONTRE tendance",X.r[M(X)&~T(X)])
for h in(780,900,1140): z=base(("x0","x1"),.32,h); full(f"sortie {h//60+1}h Paris, moyen",z.r[M(z)]); 
print("frais");
for c in(.5,.8,1.2): z=base(("x0","x1"),c); full(f"{c}$ moyen",z.r[M(z)]); full(f"{c}$ moyen+tendance",z.r[M(z)&T(z)])
print("stop median $ 2026:",round(X.k[M(X)]["2026"].median(),1)," 2015-20:",round(X.k[M(X)]["2015":"2020"].median(),1),"R en frais median",round((.32/X.k[M(X)]).median(),3))
print("autres marches, meme filtre"); 
for n,fs,c in(("EURUSD",("m0","m1"),1e-4),("GBPUSD",("GBPUSD",),1.3e-4),("ARGENT",("XAGUSD",),.02),("NASDAQ",("n0","n1"),1.5)): z=base(fs,c); print(" ",n,"moyen",f(z.r[M(z)]),"| +tendance",f(z.r[M(z)&T(z)]))
# placebo : meilleur filtre sur l'echantillon de choix avec signaux de meme taille tires au hasard -> resultat en verif
rng=np.random.default_rng(0); ra,rb=X.r[A].values,X.r[B].values; p=np.mean([rng.choice(rb,625,False).mean()>=.135 for _ in range(20000)]); print("proba qu'un tirage au hasard de 625 trades fasse aussi bien en verif:",p)
