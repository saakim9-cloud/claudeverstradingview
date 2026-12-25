import numpy as np,pandas as pd
from numba import njit
def load(p):
    Z=np.load(p); D=pd.DatetimeIndex(Z["days"]); O,H,L,C=(Z[k].ravel() for k in "ohlc"); return D,O,H,L,C
@njit(cache=True)
def fives(O,H,L,C):
    n=len(C)//5; o=np.full(n,np.nan);h=o.copy();l=o.copy();c=o.copy()
    for i in range(n):
        for j in range(5*i,5*i+5):
            if C[j]==C[j]:
                if o[i]!=o[i]: o[i]=O[j];h[i]=H[j];l[i]=L[j]
                h[i]=max(h[i],H[j]);l[i]=min(l[i],L[j]);c[i]=C[j]
    return o,h,l,c
@njit(cache=True)
def rsi(c,n):
    r=np.full(len(c),np.nan);g=0.;d=0.;k=0;p=np.nan
    for i in range(len(c)):
        if c[i]!=c[i]: continue
        if p==p:
            u=max(c[i]-p,0.);w=max(p-c[i],0.);k+=1
            if k<=n: g+=u/n;d+=w/n
            else: g=(g*(n-1)+u)/n;d=(d*(n-1)+w)/n
            if k>=n: r[i]=100. if d==0 else 100-100/(1+g/d)
        p=c[i]
    return r
@njit(cache=True)
def sim(dow,O,H,L,C,h5,l5,c5,R,start,end,rr,os,ob,mode,slm,last,spr,comm,mask,eod):
    """1 trade/jour. start/end/last en minutes de Londres. mode 0=sans RSI 1=filtre avec attente 2=filtre, jour saute 3=confirmation avec attente
       slm 0=SL bord oppose 1=milieu 2=extreme bougie de cassure. BID M1 ; SL touche avant TP si meme minute."""
    nd=len(dow);res=np.full(nd,np.nan);risk=np.full(nd,np.nan);busy=-1;N=len(C)
    for d in range(nd):
        if not mask[dow[d]]: continue
        b=d*288;hi=-1e9;lo=1e9
        for i in range(b+start//5,b+end//5):
            if c5[i]==c5[i]: hi=max(hi,h5[i]);lo=min(lo,l5[i])
        if hi<0 or d*1440+end<=busy: continue
        for i in range(b+end//5,b+last//5):
            x=c5[i]
            if x!=x: continue
            s=1 if x>hi else (-1 if x<lo else 0)
            if s==0: continue
            if mode in(1,2):
                bad=(s==1 and R[i]>=ob) or (s==-1 and R[i]<=os)
                if bad:
                    if mode==2: break
                    continue
            if mode==3 and not((s==1 and R[i]>=ob) or (s==-1 and R[i]<=os)): continue
            j=(i+1)*5
            while j<N and C[j]!=C[j]: j+=1
            if j>=N: break
            e=O[j]+(spr if s==1 else 0.)
            sl=(lo if s==1 else hi) if slm==0 else ((hi+lo)/2 if slm==1 else (l5[i] if s==1 else h5[i]))
            k=(e-sl)*s
            if k<=0.5e-4: break
            tp=e+s*rr*k;q=np.nan;lim=min(N,(d+1)*1440 if eod==0 else d*1440+eod);px=np.nan
            if eod==0: lim=min(N,j+1440*6)
            while j<lim:
                if C[j]==C[j]:
                    if s==1:
                        px=C[j]
                        if L[j]<=sl: q=(min(sl,O[j])-e);break
                        if H[j]>=tp: q=tp-e;break
                    else:
                        px=C[j]+spr
                        if H[j]+spr>=sl: q=e-max(sl,O[j]+spr);break
                        if L[j]+spr<=tp: q=e-tp;break
                j+=1
            if q!=q: q=(px-e)*s
            busy=j;res[d]=(q-comm)/k;risk[d]=k*1e4;break
    return res,risk
def stats(r):
    r=r[np.isfinite(r)];n=len(r)
    if n<2: return dict(n=n)
    q=np.cumsum(r);return dict(n=n,wr=round(100*(r>0).mean(),2),R=round(r.sum(),1),DD=round((np.maximum(np.maximum.accumulate(q),0)-q).max(),1),moy=round(r.mean(),3),t=round(r.mean()/r.std()*n**.5,2))
