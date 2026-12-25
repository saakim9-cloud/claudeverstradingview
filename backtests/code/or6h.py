import sys,numpy as np,pandas as pd,warnings; warnings.simplefilter("ignore")
from numba import njit
S=sys.argv[1]; Z=[np.load(f"{S}/{x}.npz") for x in("x0","x1")]; u=pd.DatetimeIndex(np.r_[Z[0]["days"],Z[1]["days"]]); O,H,L,C=(np.vstack([a[k] for a in Z]) for k in "ohlc")
wd=(u.dayofweek<5)&(np.isfinite(C[:,240:1200]).mean(1)>.8); u=u[wd];O,H,L,C=(a[wd] for a in(O,H,L,C)); y=u.year.values; cf=pd.DataFrame(C).ffill(axis=1).values
PD=(("2009-14",2009,2014),("2015-20",2015,2020),("2021-26",2021,2026)); print(len(u),"jours")
print("== 6h est-elle speciale ? depart a chaque heure de Paris, 6 h ensuite\nheure | 'un seul sens' = |cloture-depart|/amplitude | % jours sans AUCUN retour au prix de depart apres 30 min | apres 60 min | % retour dans les 6h (max contre-mouvement >30% de l'amplitude)")
for hp in range(2,18):
    a=(hp-1)*60;b=a+360; p=np.where(np.isfinite(O[:,a]),O[:,a],cf[:,a-1]); hi=np.nanmax(H[:,a:b],1);lo=np.nanmin(L[:,a:b],1); e=abs(cf[:,b-1]-p)/(hi-lo); o=[]
    for d in(30,60): h2=np.nanmax(H[:,a+d:b],1);l2=np.nanmin(L[:,a+d:b],1); o.append(100*((l2>p)|(h2<p)).mean())
    m=np.minimum(hi-p,p-lo)/(hi-lo); print(f"{hp:02d}h  {np.nanmean(e):.3f} | {o[0]:.1f}% | {o[1]:.1f}% | {100*np.nanmean(m>.3):.0f}%")
@njit
def tr(O,H,L,C,j0,s,stop,rr,fin,cost,d):
    j=j0
    while j<fin and C[d,j]!=C[d,j]: j+=1
    if j>=fin or stop<=2*cost: return np.nan
    E=O[d,j];SL=E-s*stop;TP=E+s*rr*stop;px=E
    while j<fin:
        if C[d,j]==C[d,j]:
            px=C[d,j]
            if (L[d,j]<=SL) if s>0 else (H[d,j]>=SL): x=min(SL,O[d,j]) if s>0 else max(SL,O[d,j]); return ((x-E)*s-cost)/stop
            if rr>0 and ((H[d,j]>=TP) if s>0 else (L[d,j]<=TP)): return rr-cost/stop
        j+=1
    return ((px-E)*s-cost)/stop
rg=pd.Series(np.nanmax(H,1)-np.nanmin(L,1)); atr=rg.rolling(14).mean().shift(1).values; a=300; P=np.where(np.isfinite(O[:,a]),O[:,a],cf[:,a-1]); A0=np.where(np.isfinite(O[:,0]),O[:,0],np.nan); al=[]
def show(n,s,j,stop,rr,fin):
    out=[];ok=[];s=np.nan_to_num(s)
    r=np.array([tr(O,H,L,C,int(j[d]),int(s[d]),stop[d],rr,fin,.32,d) if s[d]!=0 and np.isfinite(stop[d]) and j[d]<fin else np.nan for d in range(len(u))])
    for p,x,z in PD: v=r[(y>=x)&(y<=z)];v=v[np.isfinite(v)]; out.append(f"{p} {100*(v>0).mean():4.1f}% {v.mean():+.3f}R t{v.mean()/v.std()*len(v)**.5:+.1f}"); ok.append(v.mean())
    al.append((min(ok),n)); print(f"{n:52s}"," | ".join(out))
print("== PEUT-ON SUIVRE LE SENS ? (stop 0.25 ATR jour, frais 0.32$)"); full=np.full(len(u),a)
for fin,fn in((420,"8h"),(660,"12h"),(1020,"18h")):
    for m in(5,15,30,60):
        s=np.sign(cf[:,a+m-1]-P); show(f"sens de la 1re bougie {m}min, sortie {fn} Paris",s,full+m,.25*atr,0,fin)
    s=np.sign(P-A0); show(f"sens de 1h->6h, sortie {fn}",s,full,.25*atr,0,fin); show(f"sens inverse de 1h->6h, sortie {fn}",-s,full,.25*atr,0,fin)
    show(f"toujours achat, sortie {fn}",np.ones(len(u)),full,.25*atr,0,fin)
    for k in(.05,.1):
        s=np.zeros(len(u));j=full.copy()
        for d in range(len(u)):
            t=k*atr[d]
            if t!=t: continue
            up=H[d,a:fin]>=P[d]+t;dn=L[d,a:fin]<=P[d]-t; iu=up.argmax() if up.any() else 9999; id=dn.argmax() if dn.any() else 9999
            if iu!=id: s[d]=1 if iu<id else -1; j[d]=a+min(iu,id)+1
        show(f"cassure de {k:.2f} ATR autour du prix de 6h, sortie {fn}",s,j,2*k*atr,0,fin); show(f"  idem objectif 2x, sortie {fn}",s,j,2*k*atr,2.,fin)
    hi=np.nanmax(H[:,0:a],1);lo=np.nanmin(L[:,0:a],1); s=np.zeros(len(u));j=full.copy()
    for d in range(len(u)):
        up=H[d,a:fin]>hi[d];dn=L[d,a:fin]<lo[d]; iu=up.argmax() if up.any() else 9999; id=dn.argmax() if dn.any() else 9999
        if iu!=id: s[d]=1 if iu<id else -1; j[d]=a+min(iu,id)+1
    show(f"cassure du range 1h-6h apres 6h, sortie {fn}",s,j,hi-lo,0,fin)
print("positifs sur les 3 periodes:",sum(x[0]>0 for x in al),"/",len(al))
