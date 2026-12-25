import sys,numpy as np,pandas as pd
S=sys.argv[1]
def prep(f,sh):
    Z=np.load(f); d=pd.DatetimeIndex(Z["days"]); v=np.isfinite(Z["c"].ravel())
    t=(np.repeat(d.values,1440)+np.tile(np.arange(1440),len(d)).astype("timedelta64[m]"))[v]
    M=pd.DataFrame({k:Z[k].ravel()[v] for k in "ohlc"},index=pd.DatetimeIndex(t).tz_localize("Europe/London",ambiguous="NaT",nonexistent="NaT")); M=M[M.index.notna()]
    M.index=M.index.tz_convert("America/New_York").tz_localize(None)+pd.Timedelta(hours=sh); M=M[~M.index.duplicated()].sort_index(); g=M.groupby(M.index.normalize())
    B=g.agg({"o":"first","h":"max","l":"min","c":"last"}); B["n"]=g.size(); return M,B[B.n>600]
def signals(B):
    o,h,l,c=(B[k].values for k in "ohlc"); act=[]; out=[]
    for i in range(2,len(B)):
        rg=h[i]-l[i]; f={1:0,-1:0}
        for s,lo,hi in act:
            if s<0 and h[i]>=lo and c[i]<lo: f[-1]=1
            if s>0 and l[i]<=hi and c[i]>hi: f[1]=1
        act=[z for z in act if not((z[0]<0 and c[i]>z[2]) or (z[0]>0 and c[i]<z[1]))]
        if h[i]<l[i-2]: act.append((-1,h[i],l[i-2]))
        if l[i]>h[i-2]: act.append((1,h[i-2],l[i]))
        for s in(1,-1):
            if f[s] and not f[-s]:
                wick=(h[i]-max(o[i],c[i]) if s<0 else min(o[i],c[i])-l[i])/rg; col=(c[i]-o[i])*s>0; sw=h[i]>h[i-1] if s<0 else l[i]<l[i-1]
                out.append((i,s,1+(col and wick>=.25)+(col and wick>=.25 and sw)))
    return out
rng=np.random.default_rng(0)
for nm,f,sh,cost in(("NASDAQ","n1",6,1.5),("OR","x1",6,.32),("EURUSD","m1",7,1e-4)):
    M,B=prep(f"{S}/{f}.npz",sh); days=B.index; grp={d:x for d,x in M.groupby(M.index.normalize())}
    def day(i,s):
        x=grp[days[i+1]]; H,L,C0=B.h.iloc[i],B.l.iloc[i],B.c.iloc[i]; a=x[x.index>=days[i+1]+pd.Timedelta(hours=8.5+sh)]
        full=s*(x.c.iloc[-1]-x.o.iloc[0])/x.o.iloc[0]*1e4
        if len(a)<60: return None
        p=a.o.iloc[0]; aft=s*(a.c.iloc[-1]-p)/p*1e4; r=np.nan
        SL,TP=(H,L) if s<0 else (L,H)
        if (p-SL)*s>0 and (TP-p)*s>0:
            sl=((a.h>=SL) if s<0 else (a.l<=SL)).values; tp=((a.l<=TP) if s<0 else (a.h>=TP)).values; i1=sl.argmax() if sl.any() else 10**9; i2=tp.argmax() if tp.any() else 10**9
            e=SL if i1<=i2 and i1<10**9 else (TP if i2<10**9 else a.c.iloc[-1]); r=((e-p)*s-cost)/abs(p-SL)
        return full,aft,r
    A={s:np.array([day(i,s) or (np.nan,)*3 for i in range(2,len(B)-1)]) for s in(1,-1)}
    sg=signals(B); print(f"\n== {nm} {len(B)} jours | base: jour suivant haussier {100*np.nanmean(A[1][:,0]>0):.1f}%")
    for lv,t in((1,"FVG touche+respecte"),(2,"+ bougie et meche"),(3,"+ sweep = les 3")):
        for ss,tt in(((1,-1),"tous"),((-1,),"baissier"),((1,),"haussier")):
            q=[(i,s) for i,s,k in sg if k>=lv and s in ss and i<len(B)-1]
            if len(q)<5: print(t,tt,"n",len(q)); continue
            X=np.array([A[s][i-2] for i,s in q]); ns={s:sum(1 for _,z in q if z==s) for s in(1,-1)}
            P=np.array([np.nanmean(np.concatenate([A[s][rng.integers(0,len(A[s]),ns[s]),0]>0 for s in ns if ns[s]])) for _ in range(3000)]); hit=np.nanmean(X[:,0]>0); r=X[:,2][np.isfinite(X[:,2])]
            print(f"{t:20s} {tt:8s} n={len(q):4d} | jour bon sens {100*hit:.1f}% (hasard {100*P.mean():.1f}%, p={(P>=hit).mean():.2f}) | des 14h30 {100*np.nanmean(X[:,1]>0):.1f}% | trade n={len(r)} moy {r.mean():+.3f}R t={r.mean()/r.std()*len(r)**.5:+.2f}")
    for d in("2026-10-28",):
        i=days.get_loc(d); print(d,[z for z in sg if z[0]==i],"lendemain O/C",B.o.iloc[i+1],B.c.iloc[i+1])
