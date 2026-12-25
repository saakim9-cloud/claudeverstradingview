import sys; from fvg import grid,bars,njit
import numpy as np,pandas as pd
from synth import rw
S=sys.argv[1]
@njit(cache=True)
def run(O,H,L,C,o,h,l,c,t,tf,mode,tpm,spr,comm):
    """mode 0 CRT : bougie 2 prend un extreme de la bougie 1 et cloture dedans -> cible autre extreme (tpm 0), milieu (tpm -1) ou RR
       mode 1 MSNR : 1er retour sur un niveau frais (cloture d'un sommet A / creux V), rejet par la meche -> RR
       mode 2 MSNR avec tendance (moyenne 50)"""
    n=len(c);R=[];T=[];free=0;lv=np.zeros(4000);sd=np.zeros(4000,np.int64);bo=np.zeros(4000,np.int64);m=0;ma=c[0]
    for i in range(3,n):
        ma+=(c[i]-ma)*2/51;s=0;SL=0.;tp=np.nan
        if mode==0:
            a=h[i-1];b=l[i-1];u=h[i]>a;d=l[i]<b;ins=c[i]<a and c[i]>b
            if ins and u and not d: s=-1;SL=h[i];tp=b if tpm==0 else (a+b)/2
            if ins and d and not u: s=1;SL=l[i];tp=a if tpm==0 else (a+b)/2
        else:
            k=0
            for z in range(m):
                hit=(h[i]>=lv[z]) if sd[z]<0 else (l[i]<=lv[z])
                if hit and i-bo[z]>=3:
                    if sd[z]<0 and c[i]<lv[z] and o[i]<lv[z]: s=-1;SL=h[i]
                    if sd[z]>0 and c[i]>lv[z] and o[i]>lv[z]: s=1;SL=l[i]
                if not hit and i-bo[z]<500: lv[k]=lv[z];sd[k]=sd[z];bo[k]=bo[z];k+=1
            m=k
            if m<3990:
                if c[i-1]>o[i-1] and c[i]<o[i]: lv[m]=c[i-1];sd[m]=-1;bo[m]=i;m+=1
                if c[i-1]<o[i-1] and c[i]>o[i]: lv[m]=c[i-1];sd[m]=1;bo[m]=i;m+=1
            if mode==2 and s!=0 and (c[i]-ma)*s<0: s=0
        if s==0 or i<60 or t[i]<free: continue
        j=t[i]
        while j<len(C) and C[j]!=C[j]: j+=1
        if j>=len(C): break
        E=O[j]+(spr if s==1 else 0);k=(E-SL)*s
        if k<=3*max(spr+comm,.3e-4): continue
        if tpm>0: tp=E+s*tpm*k
        if (tp-E)*s<=0: continue
        q=np.nan;px=E;lim=min(len(C),j+50*tf)
        while j<lim:
            if C[j]==C[j]:
                if s==1:
                    px=C[j]
                    if L[j]<=SL:q=min(SL,O[j])-E;break
                    if H[j]>=tp:q=tp-E;break
                else:
                    px=C[j]+spr
                    if H[j]+spr>=SL:q=E-max(SL,O[j]+spr);break
                    if L[j]+spr<=tp:q=E-tp;break
            j+=1
        if q!=q:q=(px-E)*s
        R.append((q-comm)/k);T.append(t[i]);free=j
    return np.array(R),np.array(T)
f=lambda r:f"{100*(r>0).mean():5.1f}% {r.mean():+.3f} (t{r.mean()/r.std()*len(r)**.5:+.1f})"
CF=((0,0,"CRT cible opposee"),(0,-1,"CRT cible 50%"),(0,2,"CRT RR2"),(1,2,"MSNR rejet RR2"),(1,3,"MSNR rejet RR3"),(2,2,"MSNR+tendance RR2"))
P=[rw(s+90,1200000) for s in range(6)]
for md,tp,n in CF: r=np.concatenate([run(*p,*bars(*p,60),60,md,tp,0.,0.)[0] for p in P]); print("ALEATOIRE 1h",n,len(r),f(r))
for nm,p,sp,cm in(("EURUSD","m1",.3e-4,.7e-4),("OR","x1",.25,.07)):
    g=grid(f"{S}/{p}.npz"); cal,d=g[0],g[1:]; print("==",nm,"| sans frais | frais | 15-20/21-26 | annees>0")
    for tf in(15,60,240,1440):
        b=bars(*d,tf)
        for md,tp,n in CF:
            a,_=run(*d,*b,tf,md,tp,0.,0.);r,t=run(*d,*b,tf,md,tp,sp,cm); y=(cal[0]+pd.to_timedelta(t,unit="m")).year; print(f"{tf:4d}m {n:18s} n={len(r):5d} {f(a)} | {f(r)} | {r[y<=2020].mean():+.3f}/{r[y>2020].mean():+.3f} | {(pd.Series(r).groupby(y).sum()>0).sum()}")
