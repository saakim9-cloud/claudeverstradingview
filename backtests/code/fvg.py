import sys; sys.path.insert(0,sys.argv[1]+"/code")
from opr import load,stats
import numpy as np,pandas as pd
from numba import njit
def grid(p):
    D,O,H,L,C=load(p); cal=pd.date_range(D[0],D[-1]); pos=cal.get_indexer(D)
    def ex(a): b=np.full((len(cal),1440),np.nan); b[pos]=a.reshape(len(D),1440); return b.ravel()
    return (cal,*map(ex,(O,H,L,C)))
@njit(cache=True)
def bars(O,H,L,C,tf):
    n=len(C)//tf; o=np.empty(n);h=np.empty(n);l=np.empty(n);c=np.empty(n);t=np.empty(n,np.int64);m=0
    for i in range(n):
        s=False
        for j in range(i*tf,(i+1)*tf):
            if C[j]==C[j]:
                if not s: o[m]=O[j];h[m]=H[j];l[m]=L[j];s=True
                h[m]=max(h[m],H[j]);l[m]=min(l[m],L[j]);c[m]=C[j]
        if s: t[m]=(i+1)*tf;m+=1
    return o[:m],h[:m],l[:m],c[:m],t[:m]
@njit(cache=True)
def run(O,H,L,C,o,h,l,c,t,tf,mode,slm,rr,spr,comm,entry):
    """mode 0 FVG seul | 1 +structure (sens de la derniere cassure) | 2 +balayage de liquidite (<=20 bougies) | 3 balayage puis cassure de structure puis FVG | 4 temoin : bougie d'impulsion sans FVG
       slm 0 sous la 1re bougie du FVG | 1 sous le dernier creux/balayage. entry 0 bord du FVG, 1 milieu"""
    n=len(c);R=[];T=[];K=[];atr=0.;sh=sl=np.nan;st=0;bs=-1;be=-1;bl=0.;bh=0.;bu=-1;bd=-1;free=0
    for i in range(1,n):
        tr=max(h[i],c[i-1])-min(l[i],c[i-1]); atr=tr if i==1 else atr+(tr-atr)/14
        if i>=5:
            k=i-2
            if h[k]>h[k-1] and h[k]>h[k-2] and h[k]>h[k+1] and h[k]>h[k+2]: sh=h[k]
            if l[k]<l[k-1] and l[k]<l[k-2] and l[k]<l[k+1] and l[k]<l[k+2]: sl=l[k]
        if sl==sl and l[i]<sl and c[i]>sl: bs=i;bl=l[i]
        if sh==sh and h[i]>sh and c[i]<sh: be=i;bh=h[i]
        if sh==sh and c[i]>sh: st=1;bu=i
        if sl==sl and c[i]<sl: st=-1;bd=i
        if i<30 or t[i]<free: continue
        s=0
        if mode<4:
            if l[i]-h[i-2]>=.1*atr and c[i-1]>o[i-1]: s=1
            elif l[i-2]-h[i]>=.1*atr and c[i-1]<o[i-1]: s=-1
        else:
            if c[i-1]-o[i-1]>=atr and l[i]<=h[i-2]: s=1
            elif o[i-1]-c[i-1]>=atr and h[i]>=l[i-2]: s=-1
        if s==0: continue
        if mode==1 and st!=s: continue
        if mode in(2,3):
            q=bs if s==1 else be
            if q<0 or i-q>20: continue
            if mode==3:
                w=bu if s==1 else bd
                if w<q or st!=s: continue
        if mode<4: E=l[i] if s==1 else h[i]; F=h[i-2] if s==1 else l[i-2]
        else: E=(o[i-1]+c[i-1])/2; F=E
        if entry==1: E=(E+F)/2
        if slm==0: S=(min(l[i-2],l[i-1]) if s==1 else max(h[i-2],h[i-1]))-s*.05*atr
        else:
            S=(bl if s==1 else bh) if mode in(2,3) else (sl if s==1 else sh)
            if S!=S: continue
            S-=s*.05*atr
        if mode==4 and (c[i]-E)*s<0: continue   # ordre limite impossible si le prix est deja au-dela
        k=(E-S)*s
        if k<.2*atr or k>6*atr: continue
        tp=E+s*rr*k;j=t[i];lim=min(len(C),j+50*tf);f=False
        while j<lim:
            if C[j]==C[j]:
                if s==1:
                    if L[j]+spr<=E: f=True;break
                    if H[j]>=tp: break
                else:
                    if H[j]>=E: f=True;break
                    if L[j]+spr<=tp: break
            j+=1
        if not f:
            free=j; continue   # causal : on ignore les signaux tant que l'ordre etait en attente
        t0=j;q_=np.nan;lim=min(len(C),j+200*tf);px=E;first=True
        while j<lim:
            if C[j]==C[j]:
                if s==1:
                    px=C[j]
                    if L[j]<=S: q_=(S if first else min(S,O[j]))-E;break
                    if not first and H[j]>=tp: q_=tp-E;break
                else:
                    px=C[j]+spr
                    if H[j]+spr>=S: q_=E-(S if first else max(S,O[j]+spr));break
                    if not first and L[j]+spr<=tp: q_=E-tp;break
                first=False
            j+=1
        if q_!=q_: q_=(px-E)*s
        R.append((q_-comm)/k);T.append(t0);K.append(k);free=j
    return np.array(R),np.array(T),np.array(K)
G={"EURUSD":(grid(sys.argv[1]+"/m1.npz"),.3e-4,.7e-4,1e4),"OR":(grid(sys.argv[1]+"/x1.npz"),.25,.07,1.)}
B={(s,tf):bars(*G[s][0][1:],tf) for s in G for tf in(5,15,60,240)}
def go(s,tf,mode,slm=0,rr=2.,cost=1,entry=0):
    g,sp,cm,u=G[s]; r,t,k=run(*g[1:],*B[s,tf],tf,mode,slm,float(rr),sp*cost,cm*cost,entry); return pd.DataFrame(dict(r=r,k=k*u),index=g[0][0]+pd.to_timedelta(t,unit="m"))
MN=["FVG seul","FVG + structure","FVG + balayage","les trois","temoin sans FVG"]
if __name__=="__main__":
    print("RR 2, stop sous la 1re bougie : esperance par trade en R (sans frais) | avec frais")
    for s in G:
        for tf in(5,15,60,240):
            for m in range(5):
                a,b=go(s,tf,m,cost=0),go(s,tf,m); x,y=stats(a.r.values),stats(b.r.values)
                print(f"{s:6s} {tf:3d}m {MN[m]:16s} n={y['n']:6d} gagn={float(x['wr']):5.1f}% | {float(x['moy']):+.3f} (t {float(x['t']):5.2f}) | {float(y['moy']):+.3f} (t {float(y['t']):6.2f}) tot {float(y['R']):+8.0f} R  stop med {b.k.median():.1f}")
