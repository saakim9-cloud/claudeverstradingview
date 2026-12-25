import sys; src=open("or6h.py").read(); a=src.index("@njit"); b=src.index("rg=pd.Series"); exec("import sys,numpy as np,pandas as pd,warnings\nwarnings.simplefilter('ignore')\nfrom numba import njit\n"+src[a:b]); S=sys.argv[1]
def base(fs,cost,fin=1020):
    Z=[np.load(f"{S}/{x}.npz") for x in fs]; u=pd.DatetimeIndex(np.concatenate([z["days"] for z in Z])); O,H,L,C=(np.vstack([z[k] for z in Z]) for k in "ohlc")
    w=(u.dayofweek<5)&(np.isfinite(C[:,240:1200]).mean(1)>.8); u=u[w];O,H,L,C=(x[w] for x in(O,H,L,C)); n=len(u); cl=pd.DataFrame(C).ffill(axis=1).values[:,-1]
    hi=np.nanmax(H[:,0:300],1);lo=np.nanmin(L[:,0:300],1);rg=hi-lo; D=pd.Series(np.nanmax(H,1)-np.nanmin(L,1)); atr=D.rolling(14).mean().shift(1).values; r=np.full(n,np.nan);s=np.zeros(n);j=np.zeros(n,int)
    for d in range(n):
        up=H[d,300:fin]>hi[d];dn=L[d,300:fin]<lo[d]; iu=up.argmax() if up.any() else 9999;id=dn.argmax() if dn.any() else 9999
        if iu==id: continue
        s[d]=1 if iu<id else -1;j[d]=301+min(iu,id)
        if np.isfinite(rg[d]) and j[d]<fin: r[d]=tr(O,H,L,C,int(j[d]),int(s[d]),rg[d],0,fin,cost,d)
    pc=pd.Series(cl).shift(1); op=np.where(np.isfinite(O[:,0]),O[:,0],pc)
    x=pd.DataFrame(dict(r=r,s=s,j=j,rel=rg/atr,dow=u.dayofweek,ma20=np.sign(pc-pd.Series(cl).rolling(20).mean().shift(1)).values,ma100=np.sign(pc-pd.Series(cl).rolling(100).mean().shift(1)).values,vei=np.sign(pc-pc.shift(1)).values,pm=(op-pc).values,vol=(D.rolling(14).mean()/D.rolling(100).mean()).shift(1).values,k=rg),index=u); return x.dropna(subset=["r"])
f=lambda v:f"n={len(v):4d} {100*(v>0).mean():4.1f}% {v.mean():+.3f}R t{v.mean()/v.std()*len(v)**.5:+.1f}"
x=base(("x0","x1"),.32); A,B=slice("2009","2017"),slice("2018","2026"); print("BASE choix",f(x.r[A]),"| verif",f(x.r[B])); q=x.r.cumsum(); print("tout",f(x.r),"DD",round((q.cummax()-q).max()),"annees",{int(k):round(v) for k,v in x.r.groupby(x.index.year).sum().items()})
F={"range petit (<0.35 ATR)":x.rel<.35,"range moyen":(x.rel>=.35)&(x.rel<.55),"range grand (>=0.55)":x.rel>=.55,"avec tendance 20j":x.s==x.ma20,"contre tendance 20j":x.s==-x.ma20,"avec tendance 100j":x.s==x.ma100,"contre tendance 100j":x.s==-x.ma100,"sens de la veille":x.s==x.vei,"inverse de la veille":x.s==-x.vei,"achats":x.s>0,"ventes":x.s<0,"cassure 6h-9h":x.j<480,"cassure 9h-14h":(x.j>=480)&(x.j<780),"cassure 14h-18h":x.j>=780,"volatilite en hausse":x.vol>1,"volatilite en baisse":x.vol<=1,**{n:x.dow==i for i,n in enumerate(("lundi","mardi","mercredi","jeudi","vendredi"))}}
R=[(n,x.r[m]) for n,m in F.items()]; t=lambda v:v.mean()/v.std()*len(v)**.5; R.sort(key=lambda z:-t(z[1][A]))
for n,v in R: print(f"{n:26s} choix {f(v[A])} | verif {f(v[B])}")
t1=[t(v[A]) for _,v in R];t2=[t(v[B]) for _,v in R]; print("correlation choix/verif des filtres:",round(np.corrcoef(t1,t2)[0,1],2))
top=[n for n,_ in R[:3]]; print("combinaison des 2 premiers",R[0][0],"+",R[1][0]); m=F[top[0]]&F[top[1]]; print(f(x.r[m][A]),"|",f(x.r[m][B]))
print("== frais plus eleves"); [print(c,"$",f(base(("x0","x1"),c).r)) for c in(.5,.8)]
print("== autres marches"); [print(n,f(base(fs,c).r[A]),"|",f(base(fs,c).r[B])) for n,fs,c in(("EURUSD",("m0","m1"),1e-4),("GBPUSD",("GBPUSD",),1.3e-4),("ARGENT",("XAGUSD",),.02),("NASDAQ",("n0","n1"),1.5))]
