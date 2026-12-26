import sys,zipfile,numpy as np,pandas as pd
z,out,m=sys.argv[1:]
with zipfile.ZipFile(z) as f:
    n=[x for x in f.namelist() if x.endswith('.csv')][0]
    d=pd.read_csv(f.open(n),header=None,names=['t','b','a','v'],usecols=['t','b','a'],dtype={'t':str,'b':'f8','a':'f8'},engine='c')
s=d.t.str
dt=pd.to_datetime(s.slice(0,15),format='%Y%m%d %H%M%S').to_numpy().astype('datetime64[ms]').astype('int64')+s.slice(15,18).astype(int).to_numpy()
raw=dt.copy(); order_bad=int((np.diff(dt)<0).sum())
t=dt+5*3600_000
b=d.b.to_numpy();a=d.a.to_numpy()
np.savez(f'{out}/{m}.npz',t=t,b=b,a=a)
sp=a-b; h=(raw//3600000)%24
ss=(((t//3600000)%24)>=8)&(((t//3600000)%24)<17)
cnt=np.bincount(h,minlength=24); wk=np.unique(raw//86400000)
print(m,'n',len(t),'unordered',order_bad,pd.to_datetime(raw[0],unit='ms'),pd.to_datetime(raw[-1],unit='ms'),'days',len(wk),'spread sess med/p90 %.2f %.2f neg %d'%(np.median(sp[ss]),np.percentile(sp[ss],90),(sp<0).sum()),'px %.0f-%.0f'%(b.min(),b.max()),'quiet hours',[(i,int(cnt[i])) for i in (15,16,17,18)],flush=True)
