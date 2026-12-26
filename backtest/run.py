"""Tick backtest: gold_scalping_strategy.pine vs footprint_absorption_strategy.pine.
Run from the repo root (needs numpy pandas numba), data stays out of git:
  mkdir -p zips npy; backtest/download.sh 202512 zips      # one call per month, HistData XAUUSD ticks
  python backtest/prep.py zips/202512.zip npy 202512       # one call per month
  python backtest/run.py
Buy/sell side is inferred from tick direction; volume is tick count. Spot gold has no real tape.
"""
import sys;sys.path.insert(0,'backtest')
from bt import *
t,b,a=load();print(len(t),pd.to_datetime(t[0],unit='ms'),pd.to_datetime(t[-1],unit='ms'))
D={}
for tf in(5,15):
    T,S,X,X2=bars(t,b,a,tf*60000,.5);d=frame(T,X,X2);D[tf]=d;d.to_pickle(f'npy/d{tf}.pkl')
    # independent check of bar building on 40 random bars
    for k in np.random.default_rng(1).integers(100,len(d),40):
        m=(b[S[k]:S[k+1]]+a[S[k]:S[k+1]])/2;c=np.bincount((m/.5).astype(int));r=d.iloc[k]
        assert abs(r.h-m.max())<1e-9 and abs(r.l-m.min())<1e-9 and r.c==m[-1] and r.v==len(m) and c[int(r.poc/.5)]==c.max()
        full=(b[S[k]-3000:S[k+1]]+a[S[k]-3000:S[k+1]])/2;s=pd.Series(np.sign(np.diff(full))).replace(0,np.nan).ffill().to_numpy()[-len(m):]
        assert s.sum()==r.d,(s.sum(),r.d)
    print(f'\n== {tf}m bars={len(d)} median ATR in session ${d.atr[d.ses].median():.2f} (bar checks passed)')
    def go(name,sig,sl=None,tp=None,full=False):
        sig=sig.astype(np.int64)
        s=(d.c-sig*d.atr).to_numpy() if sl is None else sl;p=(d.c+sig*2*d.atr).to_numpy() if tp is None else tp
        G=stats(sim(t,b,a,S,sig,s,p,False));N=stats(sim(t,b,a,S,sig,s,p,True));C=stats(sim(t,b,a,S,sig,s,p,False),1)
        print(name);print('  no costs   ',line(G));print('  real spread',line(N))
        if full:
            print('  script fees',line(C));h=pd.Timestamp('2026-06-01').value/1e6
            print('  spread H1  ',line(N[N.et<h].reset_index(drop=True)));print('  spread H2  ',line(N[N.et>=h].reset_index(drop=True)))
            print('  spread long',line(N[N.dir>0].reset_index(drop=True)));print('  spread shrt',line(N[N.dir<0].reset_index(drop=True)))
            N.to_csv(f'npy/{name}_{tf}.csv')
    go('CURRENT',base(d),full=True);go('FOOTPRINT',foot(d),full=True)
    f=foot(d);go(' +exhaustion',foot(d,exh=True));go(' +repeated POC',foot(d,rep=True))
    go(' no zone',foot(d,zone=False));go(' no absorption',foot(d,absorb=False));go(' no POC/delta confirm',foot(d,poc=False))
    st=np.where(f>0,np.minimum(d.l,d.l.shift())-.1*d.atr,np.maximum(d.h,d.h.shift())+.1*d.atr);go(' stop beyond wick, 2R',f,st,(d.c+2*(d.c-st)).to_numpy())
