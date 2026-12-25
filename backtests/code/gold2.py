import sys; import fvg; from fvg import *
import re; src=open("crt.py").read(); src=src[:src.index("f=lambda")]; exec(src.replace("cache=True",""))
crt=run; f=lambda r:f"n={len(r):4d} gagn {100*(r>0).mean():4.1f}% moy {r.mean():+.3f}R t{r.mean()/r.std()*len(r)**.5:+.1f} total {r.sum():+.0f}R" if len(r)>5 else f"n={len(r)}"
S=sys.argv[1]
for lab,p in(("2009-2014 JAMAIS VU","x0"),("2015-2026 (deja vu)","x1")):
    g=grid(f"{S}/{p}.npz"); b=bars(*g[1:],240); print("==",lab)
    for n,a in(("prise liquidite + FVG 4h, RR5",(2,1,5.)),("les trois + FVG 4h, RR5",(3,1,5.)),("prise liquidite + FVG 4h, RR3",(2,1,3.)),("prise liquidite + FVG 4h, RR2",(2,1,2.))):
        r,t,k=fvg.run(*g[1:],*b,240,*a,.25,.07,0); y=(g[0][0]+pd.to_timedelta(t,unit="m")).year; q=np.cumsum(r); print(f"{n:32s}",f(r),"DD",round((np.maximum.accumulate(q)-q).max()),pd.Series(r).groupby(y).sum().round(0).astype(int).to_dict())
    for rr in(2.,3.,4.):
        r,t=crt(*g[1:],*b,240,1,rr,.25,.07); y=(g[0][0]+pd.to_timedelta(t,unit="m")).year; q=np.cumsum(r); print(f"MSNR 4h RR{rr:.0f}".ljust(32),f(r),"DD",round((np.maximum.accumulate(q)-q).max()),pd.Series(r).groupby(y).sum().round(0).astype(int).to_dict())
