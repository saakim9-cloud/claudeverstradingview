import sys; from fvg import *
import numpy as np
def rw(seed,nmin=1_500_000,sub=30,vol=1.2e-4,tick=1e-5):
    g=np.random.default_rng(seed); O=np.empty(nmin);H=O.copy();L=O.copy();C=O.copy(); p=1.15; st=50000
    for a in range(0,nmin,st):
        x=np.cumsum(g.normal(0,vol/sub**.5,(st,sub)).ravel())+p; p=x[-1]; x=np.round(x/tick)*tick; x=x.reshape(st,sub); prev=np.r_[x[0,0],x[:-1,-1]]
        O[a:a+st]=x[:,0];C[a:a+st]=x[:,-1];H[a:a+st]=x.max(1);L[a:a+st]=x.min(1)
    return O,H,L,C
if __name__=="__main__":
    acc={}
    for sd in range(6):
        d=rw(sd)
        for tf in(5,15,60):
            b=bars(*d,tf)
            for m in range(5):
                r,_,_=run(*d,*b,tf,m,0,2.,0.,0.,0); acc.setdefault((tf,m),[]).append(r)
    print("MARCHE ALEATOIRE, sans frais : esperance par trade (doit etre ~0)")
    for (tf,m),v in acc.items(): r=np.concatenate(v); print(f"{tf:3d}m {MN[m]:16s} n={len(r):6d} gagn={100*(r>0).mean():.1f}% moy={r.mean():+.3f} t={r.mean()/r.std()*len(r)**.5:+.1f}")
    