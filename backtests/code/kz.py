import sys,re; src=open("sess.py").read(); exec(src[:src.index("SE={")])
from numba import njit
@njit(cache=True)
def run(O,H,L,C,W,tf,last,mode,rr,spr,comm):
    """1 trade/jour. W=fenetres de session. mode 0=iFVG, 1=temoin : vente/achat des la prise. rr=0 : cible = niveau de session oppose non pris"""
    nd=len(O);R=np.full(nd,np.nan);K=R.copy();a0=930;fin=1320   # 9h30 et 16h, decales de +6h
    for d in range(1,nd):
        ups=np.full(3,np.nan);dns=ups.copy()
        for q in range(3):
            dd=d-1 if q==2 else d;hi=-1e18;lo=1e18;n=0
            for m in range(W[q,0],W[q,1]):
                if C[dd,m]==C[dd,m]: hi=max(hi,H[dd,m]);lo=min(lo,L[dd,m]);n+=1
            if n<60: continue
            u=True;v=True
            if q==2:
                for m in range(W[q,1],1440):
                    if H[dd,m]>hi:u=False
                    if L[dd,m]<lo:v=False
            for m in range(0 if q==2 else W[q,1],a0):
                if H[d,m]>hi:u=False
                if L[d,m]<lo:v=False
            if u:ups[q]=hi
            if v:dns[q]=lo
        nb=(fin-a0+120)//tf;o=np.full(nb,np.nan);h=o.copy();l=o.copy();c=o.copy()
        for i in range(nb):
            for j in range(a0-120+i*tf,a0-120+(i+1)*tf):
                if C[d,j]==C[d,j]:
                    if o[i]!=o[i]:o[i]=O[d,j];h[i]=H[d,j];l[i]=L[d,j]
                    h[i]=max(h[i],H[d,j]);l[i]=min(l[i],L[d,j]);c[i]=C[d,j]
        ts=np.full(2,-1);ext=np.array([-1e18,1e18]);sg=0;at=0
        for i in range(120//tf,(last-a0+120)//tf):
            if c[i]!=c[i] or c[i-1]!=c[i-1]: continue
            ext[0]=max(ext[0],h[i]);ext[1]=min(ext[1],l[i])
            for q in range(3):
                if ups[q]==ups[q] and h[i]>ups[q]: ts[0]=i;ups[q]=np.nan
                if dns[q]==dns[q] and l[i]<dns[q]: ts[1]=i;dns[q]=np.nan
            for e in(0,1):
                if ts[e]<0 or (i-ts[e])*tf>60: continue
                if mode==1: sg=-1 if e==0 else 1;break
                for a in range(i-1,max(2,i-30),-1):
                    b=a-2
                    if e==0 and l[a]>h[b] and c[i]<h[b] and c[i-1]>=h[b]: sg=-1;break
                    if e==1 and h[a]<l[b] and c[i]>l[b] and c[i-1]<=l[b]: sg=1;break
                if sg!=0: break
            if sg!=0: at=i;break
        if sg==0: continue
        j=a0-120+(at+1)*tf
        while j<fin and C[d,j]!=C[d,j]: j+=1
        if j>=fin: continue
        E=O[d,j]+(spr if sg==1 else 0);SL=ext[0] if sg==-1 else ext[1];k=(E-SL)*sg
        if k<=2*(spr+comm): continue
        if rr>0: tp=E+sg*rr*k
        else:
            tp=np.nan
            for q in range(3):
                z=dns[q] if sg==-1 else ups[q]
                if z==z and (z-E)*sg>k*.5 and (tp!=tp or (z-tp)*sg<0): tp=z
            if tp!=tp: continue
        q=np.nan;px=E
        while j<fin:
            if C[d,j]==C[d,j]:
                if sg==1:
                    px=C[d,j]
                    if L[d,j]<=SL:q=min(SL,O[d,j])-E;break
                    if H[d,j]>=tp:q=tp-E;break
                else:
                    px=C[d,j]+spr
                    if H[d,j]+spr>=SL:q=E-max(SL,O[d,j]+spr);break
                    if L[d,j]+spr<=tp:q=E-tp;break
            j+=1
        if q!=q:q=(px-E)*sg
        R[d]=(q-comm)/k;K[d]=k
    return R,K
W=np.array([[T(20),T(0)],[T(2),T(5)],[T(13,30),T(16)]])
def f(r): r=r[np.isfinite(r)]; return f"n={len(r):4d} {100*(r>0).mean():5.1f}% {r.mean():+.3f}R (t{r.mean()/r.std()*len(r)**.5:+.1f})"
from synth import rw
z=[]
for s in range(12):
    q=[x[:1440*1000].reshape(1000,1440) for x in rw(s+50,1440*1000+0 if False else 1450000)]
    z.append(run(*q,W,5,1050,0,2.,0.,0.)[0])
print("CONTROLE ALEATOIRE",f(np.concatenate(z)))
al=[]
for nm,p,sp,cm in(("NASDAQ","n1",1.5,0.),("S&P 500","SPXUSD",.4,0.),("OR","x1",.25,.07)):
    u,G=grid(f"{S}/{p}.npz"); A=[G[k] for k in "ohlc"]; y=u.year.values; print("==",nm,len(u))
    for tf in(1,5):
        for last,ln in((1050,"9h30-11h30"),(1290,"9h30-15h30")):
            for mode,rr in((0,1.),(0,2.),(0,3.),(0,0.),(1,2.)):
                a,_=run(*A,W,tf,last,mode,rr,0.,0.);b,k=run(*A,W,tf,last,mode,rr,sp,cm); v=b[np.isfinite(b)]; al.append(v.mean()/v.std()*len(v)**.5)
                print(f"M{tf} {ln} {'iFVG' if mode==0 else 'temoin sans FVG'} {'RR'+str(int(rr)) if rr else 'cible opposee'} | sans frais {f(a)} | frais {f(b)} | {np.nanmean(b[y<=2020]):+.3f}/{np.nanmean(b[y>2020]):+.3f} stop {np.nanmedian(k):.1f}")
print("t max",round(max(al),2),"/",len(al))
