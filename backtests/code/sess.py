import sys,numpy as np,pandas as pd
S=sys.argv[1]; rng=np.random.default_rng(0)
def grid(f):
    Z=np.load(f); d=pd.DatetimeIndex(Z["days"]); v=np.isfinite(Z["c"].ravel()); t=(np.repeat(d.values,1440)+np.tile(np.arange(1440),len(d)).astype("timedelta64[m]"))[v]
    M=pd.DataFrame({k:Z[k].ravel()[v] for k in "ohlc"},index=pd.DatetimeIndex(t).tz_localize("Europe/London",ambiguous="NaT",nonexistent="NaT")); M=M[M.index.notna()]
    M.index=M.index.tz_convert("America/New_York").tz_localize(None)+pd.Timedelta(hours=6); M=M[~M.index.duplicated()]; D=M.index.normalize(); u=D.unique(); G={}
    i=u.get_indexer(D); m=M.index.hour*60+M.index.minute
    for k in "ohlc": a=np.full((len(u),1440),np.nan); a[i,m]=M[k].values; G[k]=a
    return u,G
T=lambda h,m=0:((h+6)%24)*60+m
SE={"Asie 20h-0h, Londres 2h-5h":(T(20),T(0),T(2),T(5)),"Asie 18h-3h, Londres 3h-8h30":(T(18),T(3),T(3),T(8,30))}
tot=[]
for nm,f,cost in(("NASDAQ","n1",1.5),("OR","x1",.32),("EURUSD","m1",1e-4)):
    u,G=grid(f"{S}/{f}.npz"); O,H,L,C=(G[k] for k in "ohlc"); a0,b0=T(9,30),T(16)
    for sn,(a,b,c,d) in SE.items():
        ok=(np.isfinite(C[:,a:b]).mean(1)>.7)&(np.isfinite(C[:,c:d]).mean(1)>.7)&(np.isfinite(C[:,a0:b0]).mean(1)>.7); X=[]
        base=[]
        for i in np.where(ok)[0]:
            AH,AL=np.nanmax(H[i,a:b]),np.nanmin(L[i,a:b]); lh,ll=H[i,c:d],L[i,c:d]; LH,LL=np.nanmax(lh),np.nanmin(ll); e=C[i,c:d][np.isfinite(C[i,c:d])][-1]
            o,h,l,cc=(q[i,a0:b0] for q in(O,H,L,C)); g=np.where(np.isfinite(cc))[0]; p=o[g[0]]; x=cc[g[-1]]; base.append((x-p)/p)
            su,sd=LH>AH,LL<AL; mid=(AH+AL)/2; r=None
            if not su and not sd:
                hu=np.where(h>AH)[0]; hd=np.where(l<AL)[0]; ku=hu[0] if len(hu) else 9999; kd=hd[0] if len(hd) else 9999
                if ku==kd: continue
                s=-1 if ku<kd else 1; k=min(ku,kd); n=g[g>k]
                if len(n)<5: continue
                p=o[n[0]]; w=AH-AL; st=p-s*w; tp=AL if s<0 else AH; r=2
            else:
                if su and sd:
                    fu,fd=np.where(lh>AH)[0][0],np.where(ll<AL)[0][0]
                    if fu==fd: continue
                    s=1 if fd<fu else -1
                else: s=1 if sd else -1
                run=(e>AH) if s>0 else (e<AL); half=(e>mid) if s>0 else (e<mid)
                r=1 if run else (3 if not half else 4)      # 4 = zone grise entre milieu et extreme
                n=g; st=LL if s>0 else LH; tp=np.nan
            if (p-st)*s<=0: R=np.nan
            else:
                n=g[g>=n[0]]; sl=(l[n]<=st) if s>0 else (h[n]>=st); t2=((h[n]>=tp) if s>0 else (l[n]<=tp)) if tp==tp else np.zeros(len(n),bool)
                i1=sl.argmax() if sl.any() else 9999; i2=t2.argmax() if t2.any() else 9999; E=st if i1<=i2 and i1<9999 else (tp if i2<9999 else x); R=((E-p)*s-cost)/abs(p-st)
            X.append((r,s,(x-p)*s/p,R,u[i].year))
        X=pd.DataFrame(X,columns=["r","s","m","R","y"]); base=np.array(base); up=(base>0).mean(); print(f"\n{nm} | {sn} | {ok.sum()} jours, NY haussier {100*up:.1f}%")
        for r,t in((1,"1 continuation"),(4,"(entre 1 et 3)"),(3,"3 NY livre"),(2,"2 oppose")):
            q=X[X.r==r]; z=q.R.dropna(); hit=(q.m>0).mean(); ex=np.where(q.s>0,up,1-up).mean(); tt=z.mean()/z.std()*len(z)**.5; tot.append(tt)
            print(f"  {t:15s} n={len(q):4d} bon sens {100*hit:.1f}% (hasard {100*ex:.1f}%, z={(hit-ex)/(.25/len(q))**.5:+.1f}) | trade {z.mean():+.3f}R t={tt:+.2f} | 15-20 {q.R[q.y<=2020].mean():+.3f} / 21-26 {q.R[q.y>2020].mean():+.3f}")
print("t max",round(max(tot),2),"sur",len(tot))
