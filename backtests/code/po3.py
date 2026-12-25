import sys; src=open("sess.py").read(); exec(src[:src.index("SE={")])
from numba import njit
from synth import rw
@njit(cache=True)
def run(O,H,L,C,tf,w0,w1,fin,mode,rr,spr,comm):
    """Asie 20h-0h NY = accumulation. Prise d'un cote dans [w0,w1) (niveau intact avant). mode 0 CISD ; 1 CISD + bon cote de l'ouverture de minuit ; 2 sans CISD (cloture de retour dans le range). rr 0 = cote oppose"""
    nd=len(O);R=np.full(nd,np.nan);K=R.copy();nb=1440//tf
    for d in range(nd):
        hi=-1e18;lo=1e18;n=0
        for m in range(120,360):
            if C[d,m]==C[d,m]: hi=max(hi,H[d,m]);lo=min(lo,L[d,m]);n+=1
        if n<150: continue
        mo=np.nan
        for m in range(360,400):
            if O[d,m]==O[d,m]: mo=O[d,m];break
        bad=False
        for m in range(360,w0):
            if H[d,m]>hi or L[d,m]<lo: bad=True
        if bad or mo!=mo: continue
        o=np.empty(nb);h=np.empty(nb);l=np.empty(nb);c=np.empty(nb);e=np.empty(nb,np.int64);k=0
        for i in range(300//tf,fin//tf):
            s=False
            for j in range(i*tf,(i+1)*tf):
                if C[d,j]==C[d,j]:
                    if not s:o[k]=O[d,j];h[k]=H[d,j];l[k]=L[d,j];s=True
                    h[k]=max(h[k],H[d,j]);l[k]=min(l[k],L[d,j]);c[k]=C[d,j]
            if s:e[k]=(i+1)*tf;k+=1
        sd=0;ex=0.;xi=0;sg=0;at=0
        for i in range(1,k):
            if e[i]<=w0: continue
            if sd==0:
                if e[i]>w1: break
                u=h[i]>hi;v=l[i]<lo
                if u and v: break
                if u: sd=-1;ex=h[i];xi=i
                if v: sd=1;ex=l[i];xi=i
                if sd==0: continue
            if sd<0 and h[i]>ex: ex=h[i];xi=i
            if sd>0 and l[i]<ex: ex=l[i];xi=i
            if e[i]>w1+60: break
            if mode==2: ok=(c[i]<hi) if sd<0 else (c[i]>lo)
            else:
                z=xi                                   # serie de bougies dans le sens de la prise
                if (c[z]-o[z])*sd>=0 and z>0: z-=1
                if (c[z]-o[z])*sd>=0: continue
                while z>0 and (c[z-1]-o[z-1])*sd<0: z-=1
                ok=(c[i]<o[z]) if sd<0 else (c[i]>o[z])
                if mode==1 and ok and (c[i]-mo)*sd>0: ok=False
            if ok: sg=sd;at=e[i];break
        if sg==0: continue
        j=at
        while j<fin and C[d,j]!=C[d,j]: j+=1
        if j>=fin: continue
        E=O[d,j]+(spr if sg==1 else 0);q=(E-ex)*sg
        if q<=2*(spr+comm) or q<=0: continue
        tp=E+sg*rr*q if rr>0 else (lo if sg<0 else hi)
        if (tp-E)*sg<=.5*q: continue
        r=np.nan;px=E
        while j<fin:
            if C[d,j]==C[d,j]:
                if sg==1:
                    px=C[d,j]
                    if L[d,j]<=ex:r=min(ex,O[d,j])-E;break
                    if H[d,j]>=tp:r=tp-E;break
                else:
                    px=C[d,j]+spr
                    if H[d,j]+spr>=ex:r=E-max(ex,O[d,j]+spr);break
                    if L[d,j]+spr<=tp:r=E-tp;break
            j+=1
        if r!=r:r=(px-E)*sg
        R[d]=(r-comm)/q;K[d]=q
    return R,K
def f(r): r=r[np.isfinite(r)]; return f"{100*(r>0).mean():5.1f}% {r.mean():+.3f} (t{r.mean()/r.std()*len(r)**.5:+.1f})"
W=((T(2),T(5),T(12),"Londres"),(T(8,30),T(11),T(16),"New York"),(T(2),T(11),T(16),"les deux"))
z=[]
for s in range(12):
    q=[x[:1440*1000].reshape(1000,1440) for x in rw(s+200,1450000)]; z.append(run(*q,5,*W[2][:3],0,2.,0.,0.)[0])
z=np.concatenate(z); print("ALEATOIRE",np.isfinite(z).sum(),f(z)); al=[]
for nm,p,sp,cm in(("EURUSD","m1",.3e-4,.7e-4),("OR","x1",.25,.07),("NASDAQ","n1",1.5,0.)):
    u,G=grid(f"{S}/{p}.npz"); A=[G[k] for k in "ohlc"]; y=u.year.values; print("==",nm,"| sans frais | frais | 15-20/21-26 | annees>0")
    for tf in(5,15):
        for a,b,c,wn in W:
            for md,rr,n in((0,2.,"CISD RR2"),(0,3.,"CISD RR3"),(0,0.,"CISD cible opposee"),(1,2.,"CISD+minuit RR2"),(2,2.,"sans CISD RR2")):
                x,_=run(*A,tf,a,b,c,md,rr,0.,0.);r,k=run(*A,tf,a,b,c,md,rr,sp,cm); v=np.isfinite(r)
                if v.sum()<60: print(tf,wn,n,"n",v.sum());continue
                al.append((r[v].mean()/r[v].std()*v.sum()**.5,nm,tf,wn,n)); print(f"M{tf:<2d} {wn:8s} {n:18s} n={v.sum():4d} {f(x)} | {f(r)} | {np.nanmean(r[y<=2020]):+.3f}/{np.nanmean(r[y>2020]):+.3f} | {(pd.Series(r[v]).groupby(y[v]).sum()>0).sum()}")
print(sum(a[0]>0 for a in al),"positifs /",len(al),sorted(al)[-3:])
