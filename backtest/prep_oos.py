# Like prep.py, but the UTC offset is derived per ISO week from the 17:00-18:00 New York daily break.
import sys,zipfile,numpy as np,pandas as pd
z,out,m=sys.argv[1:]
with zipfile.ZipFile(z) as f:
    n=[x for x in f.namelist() if x.endswith('.csv')][0]
    d=pd.read_csv(f.open(n),header=None,names=['t','b','a','v'],usecols=['t','b','a'],dtype={'t':str,'b':'f8','a':'f8'})
s=d.t.str
raw=pd.to_datetime(s.slice(0,15),format='%Y%m%d %H%M%S').to_numpy().astype('datetime64[ms]').astype('int64')+s.slice(15,18).astype(int).to_numpy()
raw=np.maximum.accumulate(raw);H=3600000;day=raw//86400000
votes={}
for k in np.unique(day):
    if (k+3)%7>=4: continue
    c=np.bincount(((raw[day==k]//H)%24),minlength=24);e=[h for h in range(14,20) if c[h]<max(3,.02*np.median(c))]
    if len(e)!=1: continue
    ny=pd.Timestamp(int(k),unit='D').replace(hour=17).tz_localize('America/New_York')
    votes.setdefault((k+4)//7,[]).append(ny.tz_convert('UTC').hour-e[0])   # weeks start Sunday
off={w:max(set(v),key=v.count) for w,v in votes.items()}
wk=(day+4)//7;o=np.zeros(len(raw),np.int64)
for w in np.unique(wk):
    # no clean break (missing hours, e.g. Mar-Jul 2023): the files follow the London clock minus 5h
    lon=pd.Timestamp(int(w)*7-1,unit='D').tz_localize('Europe/London').utcoffset().seconds//3600
    o[wk==w]=off.get(w,5-lon)
t=raw+o*H;sp=(d.a-d.b).to_numpy();hr=(t//H)%24;ss=(hr>=8)&(hr<17)
np.savez(f'{out}/{m}.npz',t=t,b=d.b.to_numpy(),a=d.a.to_numpy())
print(m,'n',len(t),'offsets',sorted(set(off.values())),'weeks voted',len(off),'/',len(np.unique(wk)),'disagree',sum(len(set(v))>1 for v in votes.values()),'spread %.2f'%np.median(sp[ss]),'neg',int((sp<0).sum()),'px %.0f-%.0f'%(d.b.min(),d.b.max()),'days',len(np.unique(day)),flush=True)
