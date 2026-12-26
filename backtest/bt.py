import numpy as np,pandas as pd,glob,sys
from numba import njit
from concurrent.futures import ThreadPoolExecutor
def load():
    def one(f):
        z=np.load(f);t=z['t'].copy()
        s,e=[pd.Timestamp(x).value//10**6 for x in('2026-03-29 01:00','2026-10-25 02:00')]
        t[(t>=s)&(t<e)]-=3600000     # t = London clock -> UTC
        return np.maximum.accumulate(t),z['b'],z['a']
    with ThreadPoolExecutor(4) as p: r=list(p.map(one,sorted(glob.glob('npy/*.npz'))))
    t,b,a=[np.concatenate(x) for x in zip(*r)]
    return np.maximum.accumulate(t),b,a
@njit(cache=True)
def bars(t,b,a,tf,row):
    n=len(t);cap=400000
    T=np.zeros(cap,np.int64);S=np.zeros(cap+1,np.int64);X=np.zeros((cap,8)) # o h l c vol delta poc lowshare/..
    X2=np.zeros(cap);H=np.zeros(40000);k=-1;d=1;pm=0.;cur=-1
    def_=0
    for i in range(n+1):
        bt=t[i]//tf if i<n else -2
        if bt!=cur:
            if k>=0:
                lo,hi=X[k,2],X[k,1];r0=int(lo/row);r1=int(hi/row);best=-1.;br=r0;ls=0.;us=0.
                for r in range(r0,r1+1):
                    v=H[r]
                    if v>best: best=v;br=r
                    mid=(r+.5)*row
                    if mid<lo+(hi-lo)*.25: ls+=v
                    if mid>hi-(hi-lo)*.25: us+=v
                    H[r]=0
                X[k,6]=(br+.5)*row;X[k,7]=ls/X[k,4];X2[k]=us/X[k,4]
            if i==n: break
            k+=1;cur=bt;m=(b[i]+a[i])/2;T[k]=bt*tf;S[k]=i;X[k,0]=X[k,1]=X[k,2]=m
        m=(b[i]+a[i])/2
        if i>0:
            if m>pm:d=1
            elif m<pm:d=-1
        pm=m
        if m>X[k,1]:X[k,1]=m
        if m<X[k,2]:X[k,2]=m
        X[k,3]=m;X[k,4]+=1;X[k,5]+=d;H[int(m/row)]+=1
    S[k+1]=n
    return T[:k+1],S[:k+2],X[:k+1],X2[:k+1]
@njit(cache=True)
def sim(t,b,a,S,sig,sl,tp,spread):
    out=[];pos=0;e=0.;st=0.;tg=0.;et=0;risk=0.
    for k in range(1,len(sig)):
        i0=S[k];s=sig[k-1]
        M=(a[i0]+b[i0])/2;A=a[i0] if spread else M;B=b[i0] if spread else M
        fresh=False
        if s!=0:
            if pos==-s:
                x=B if pos==1 else A
                out.append((float(et),float(t[i0]),float(pos),e,x,risk,0.));pos=0
            st=sl[k-1];tg=tp[k-1]
            if pos==0:
                pos=s;e=A if s==1 else B;et=t[i0];fresh=True;risk=abs(st-(a[i0]+b[i0])/2)
        if pos!=0:
            for i in range(i0+(1 if fresh else 0),S[k+1]):
                q=(b[i] if pos==1 else a[i]) if spread else (a[i]+b[i])/2
                if (q-st)*pos<=0: out.append((float(et),float(t[i]),float(pos),e,q,risk,1.));pos=0;break
                if (q-tg)*pos>=0: out.append((float(et),float(t[i]),float(pos),e,tg,risk,2.));pos=0;break
    return out
def rma(x,n): return x.ewm(alpha=1/n,adjust=False).mean()
def frame(T,X,X2):
    d=pd.DataFrame(X,columns=['o','h','l','c','v','d','poc','ls']);d['us']=X2;d['T']=T
    pc=d.c.shift();d['atr']=rma(pd.concat([d.h-d.l,(d.h-pc).abs(),(d.l-pc).abs()],axis=1).max(axis=1),14)
    hr=(d['T']//3600000)%24;d['ses']=((hr>=8)&(hr<12))|((hr>=13)&(hr<17));return d
def base(d):
    f=d.c.ewm(span=9,adjust=False).mean();s=d.c.ewm(span=21,adjust=False).mean();g=d.c.diff()
    rsi=100-100/(1+rma(g.clip(lower=0),14)/rma(-g.clip(upper=0),14));mid=d.c.rolling(20).mean()
    ok=(rsi>30)&(rsi<70)&d.ses;up=(f>s)&(f.shift()<=s.shift());dn=(f<s)&(f.shift()>=s.shift())
    return np.where(up&ok&(d.c>mid),1,np.where(dn&ok&(d.c<mid),-1,0))
def foot(d,exh=False,zone=True,absorb=True,poc=True,P=10,rep=False):
    w=2*P+1
    pl=d.l.shift(P).where(d.l.shift(P)==d.l.rolling(w).min()).ffill();ph=d.h.shift(P).where(d.h.shift(P)==d.h.rolling(w).max()).ffill()
    big=d.d.abs()>d.d.abs().rolling(20).mean();p=d.shift();T=pd.Series(True,index=d.index);tol=.25*d.atr
    zl=(np.minimum(d.l,p.l)<=pl+tol)&(d.c>pl) if zone else T; zs=(np.maximum(d.h,p.h)>=ph-tol)&(d.c<ph) if zone else T
    b1=big.shift(fill_value=False)
    al=(p.d<0)&b1&(d.l>=p.l) if absorb else T; as_=(p.d>0)&b1&(d.h<=p.h) if absorb else T
    cl=(d.d>0)&(d.c>d.poc)&(d.c>p.poc) if poc else T; cs=(d.d<0)&(d.c<d.poc)&(d.c<p.poc) if poc else T
    L=zl&al&cl&d.ses;S=zs&as_&cs&d.ses
    if exh: L&=p.ls<.25;S&=p.us<.25
    if rep: r=(d.poc-p.poc).abs()<=.51;L&=r;S&=r
    return np.where(L,1,np.where(S,-1,0))
def stats(tr,cost=0):
    x=pd.DataFrame(tr,columns=['et','xt','dir','e','x','risk','why']);pnl=(x.x-x.e)*x.dir
    if cost: pnl-=.0007*(x.e+x.x)+.03+.03*(x.why!=2)
    R=pnl/x.risk;x['pnl']=pnl;x['R']=R;x['ret']=pnl/x.e
    return x
def line(x):
    if len(x)<5: return f'n={len(x)}'
    w=x.pnl[x.pnl>0].sum();l=-x.pnl[x.pnl<0].sum();eq=x.pnl.cumsum();se=x.R.std()/len(x)**.5
    return f'n={len(x):5d} win={100*(x.pnl>0).mean():4.1f}% PF={w/l:4.2f} avgR={x.R.mean():+.3f} (95% {x.R.mean()-1.96*se:+.3f}..{x.R.mean()+1.96*se:+.3f}) net$/oz={x.pnl.sum():+8.0f} maxDD={(eq.cummax().clip(lower=0)-eq).max():6.0f} acct5%={100*(np.prod(1+.05*x.ret)-1):+.2f}%'
