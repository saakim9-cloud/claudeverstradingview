import sys; from fvg import grid,njit,stats
import numpy as np,pandas as pd
S=sys.argv[1]
@njit(cache=True)
def five(O,H,L,C,tf):
    n=len(C)//tf;r=np.full((4,n),np.nan)
    for i in range(n):
        for j in range(i*tf,(i+1)*tf):
            if C[j]==C[j]:
                if r[0,i]!=r[0,i]: r[0,i]=O[j];r[1,i]=H[j];r[2,i]=L[j]
                r[1,i]=max(r[1,i],H[j]);r[2,i]=min(r[2,i],L[j]);r[3,i]=C[j]
    return r
@njit(cache=True)
def swings(h,l,tf):
    """dernier sommet/creux 2-2 confirme, disponible pour chaque bougie 5m (causal)"""
    k=tf//5;n=len(h);sh=np.full(n*k,np.nan);sl=sh.copy();v=np.empty(n,np.int64);m=0;a=b=np.nan
    for i in range(n):
        sh[i*k:(i+1)*k]=a;sl[i*k:(i+1)*k]=b
        if h[i]!=h[i]: continue
        v[m]=i;m+=1
        if m>=5:
            q=v[m-3];ok=True;ok2=True
            for z in(m-5,m-4,m-2,m-1):
                if h[v[z]]>=h[q]: ok=False
                if l[v[z]]<=l[q]: ok2=False
            if ok:a=h[q]
            if ok2:b=l[q]
    return sh,sl
@njit(cache=True)
def run(O,H,L,C,o,h,l,c,sh,sl,h2,l2,sh2,sl2,smt,inv,retest,rr,spr,comm,W):
    n=len(c);R=[];T=[];K=[];free=0;st=np.zeros(2,np.int64);ext=np.zeros(2);t0=np.zeros(2,np.int64);used=np.full(2,np.nan);lev=np.zeros(2);div=np.zeros(2,np.int64)
    V=np.zeros(n,np.int64);m=0
    for i in range(n):
        if c[i]!=c[i]: continue
        V[m]=i;m+=1
        if m<60: continue
        for d in(0,1):   # 0 = vente apres prise du sommet, 1 = achat apres prise du creux
            s=-1 if d==0 else 1; X=sh[i] if d==0 else sl[i]
            if X==X and X!=used[d] and ((h[i]>X) if d==0 else (l[i]<X)):
                used[d]=X;lev[d]=X;st[d]=1;t0[d]=i;ext[d]=h[i] if d==0 else l[i];div[d]=1
            if st[d]==0: continue
            ext[d]=max(ext[d],h[i]) if d==0 else min(ext[d],l[i])
            # SMT : l'actif correle prend-il aussi SA liquidite pendant la fenetre (1 h avant -> maintenant) ?
            if smt:
                Y=sh2[t0[d]] if d==0 else sl2[t0[d]]
                for z in range(max(0,(t0[d]-12) if i==t0[d] else i),i+1):
                    if h2[z]==h2[z] and ((h2[z]>Y) if d==0 else (l2[z]<Y)): div[d]=0
                if Y!=Y or h2[i]!=h2[i]: div[d]=0 if Y!=Y else div[d]
            if i-t0[d]>W: st[d]=0;continue
            if not((c[i]<lev[d]) if d==0 else (c[i]>lev[d])): continue
            sig=not inv;E=0.
            if inv:
                p=c[V[m-2]]
                for z in range(m-2,max(2,m-30),-1):
                    a,b=V[z],V[z-2]
                    if d==0:
                        if l[a]>h[b] and c[i]<h[b] and p>=h[b]: sig=True;E=h[b];break
                    else:
                        if h[a]<l[b] and c[i]>l[b] and p<=l[b]: sig=True;E=l[b];break
            if not sig: continue
            st[d]=0
            if smt==1 and div[d]==0: continue
            if smt==2 and div[d]==1: continue
            j=(i+1)*5
            if j<free: continue
            while j<len(C) and C[j]!=C[j]: j+=1
            if j>=len(C): continue
            sp=0. if d==0 else spr
            if retest and inv:
                lim=min(len(C),j+240);f=False;S0=ext[d];tg=E+s*rr*abs(S0-E)
                while j<lim:
                    if C[j]==C[j]:
                        if (H[j]>=E) if d==0 else (L[j]+spr<=E): f=True;break
                        if (L[j]<=tg) if d==0 else (H[j]>=tg): break
                    j+=1
                if not f: free=j;continue
            else: E=O[j]+sp
            SL=ext[d];k=(E-SL)*s
            if k<=2*(spr+comm): continue
            tp=E+s*rr*k;e0=j;q=np.nan;lim=min(len(C),j+1440);px=E;first=retest and inv
            while j<lim:
                if C[j]==C[j]:
                    if s==1:
                        px=C[j]
                        if L[j]<=SL: q=(SL if first else min(SL,O[j]))-E;break
                        if not first and H[j]>=tp: q=tp-E;break
                    else:
                        px=C[j]+spr
                        if H[j]+spr>=SL: q=E-(SL if first else max(SL,O[j]+spr));break
                        if not first and L[j]+spr<=tp: q=E-tp;break
                    first=False
                j+=1
            if q!=q:q=(px-E)*s
            R.append((q-comm)/k);T.append(e0);K.append(k);free=j
    return np.array(R),np.array(T),np.array(K)
def go(g,g2,smt,inv,ret,rr,spr,cm,tf=60,W=36):
    a=five(*g,5);b=five(*g2,5);A=five(*g,tf);B=five(*g2,tf); return run(*g,*a,*swings(A[1],A[2],tf),b[1],b[2],*swings(B[1],B[2],tf),smt,inv,ret,float(rr),spr,cm,W)
def f(r): return f"{100*(r>0).mean():5.1f}% {r.mean():+.3f} (t{r.mean()/r.std()*len(r)**.5:+.1f})"
if __name__=="__main__":
    from synth import rw
    P=[rw(s,900000) for s in range(8)]
    for lab,ar in(("immediat",(1,1,0,2)),("retest",(1,1,1,2))):
        r=np.concatenate([go(P[i],P[i+1],*ar,0.,0.)[0] for i in(0,2,4,6)]); print("CONTROLE ALEATOIRE",lab,len(r),f(r))
    for nm,x,y,sp,cm in(("EURUSD/GBPUSD","m1","GBPUSD",.3e-4,.7e-4),("NASDAQ/SP500","n1","SPXUSD",1.5,0.),("OR/ARGENT","x1","XAGUSD",.25,.07)):
        g,g2=grid(f"{S}/{x}.npz"),grid(f"{S}/{y}.npz"); cal=g[0]; assert (cal[0]==g2[0][0]); n=min(len(cal),len(g2[0]))*1440; g=[z[:n] for z in g[1:]];g2=[z[:n] for z in g2[1:]]; print("==",nm,"| n, gagnants, R/trade sans frais | avec frais | 15-20 / 21-26 frais")
        for tf in(60,15):
            for lab,ar in(("prise seule",(0,0,0)),("prise+iFVG",(0,1,0)),("prise+SMT+iFVG",(1,1,0)),("idem retest",(1,1,1)),("iFVG SANS SMT",(2,1,0))):
                for rr in((2,) if lab!="prise+SMT+iFVG" else(1,2,3)):
                    a=go(g,g2,*ar,rr,0.,0.,tf)[0];b,t,k=go(g,g2,*ar,rr,sp,cm,tf); yr=(cal[0]+pd.to_timedelta(t,unit="m")).year; print(f"liq {tf}m {lab:15s} RR{rr} n={len(b):5d} {f(a)} | {f(b)} | {b[yr<=2020].mean():+.3f} / {b[yr>2020].mean():+.3f}")
