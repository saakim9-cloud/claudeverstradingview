import sys; src=open("sess.py").read(); exec(src[:src.index("SE={")])
from numba import njit
MK={"NASDAQ":(("n0","n1"),1.5),"S&P500":(("SPXUSD",),.4),"OR":(("x0","x1"),.32),"EURUSD":(("m0","m1"),1e-4)}
def get(fs):
    g=[grid(f"{S}/{f}.npz") for f in fs]; return pd.DatetimeIndex(np.concatenate([a[0].values for a in g])),{k:np.vstack([a[1][k] for a in g]) for k in "ohlc"}
@njit(cache=True)
def orb(O,H,L,C,a0,n,fin,cost,slm):
    """1re bougie de n min apres l'ouverture : on suit son sens, stop a l'autre extreme (slm 0) ou 10% ATR14 (1), sortie en cloture"""
    nd=len(O);R=np.full(nd,np.nan);P=R.copy();rg=np.zeros(14);k=0
    for d in range(nd):
        hi=-1e18;lo=1e18;op=np.nan;cl=np.nan;c=0
        for j in range(a0,a0+n):
            if C[d,j]==C[d,j]:
                if op!=op: op=O[d,j]
                hi=max(hi,H[d,j]);lo=min(lo,L[d,j]);cl=C[d,j];c+=1
        atr=rg.mean();DH=-1e18;DL=1e18
        for j in range(1440):
            if H[d,j]==H[d,j]: DH=max(DH,H[d,j]);DL=min(DL,L[d,j])
        if DH>0: rg[k%14]=DH-DL;k+=1
        if c<n*.6 or k<16 or cl==op: continue
        s=1 if cl>op else -1;j=a0+n
        while j<fin and C[d,j]!=C[d,j]: j+=1
        if j>=fin: continue
        E=O[d,j];S=(lo if s>0 else hi) if slm==0 else E-s*.1*atr;q=(E-S)*s
        if q<=2*cost: continue
        r=np.nan
        while j<fin:
            if C[d,j]==C[d,j]:
                px=C[d,j]
                if (L[d,j]<=S) if s>0 else (H[d,j]>=S): r=(min(S,O[d,j])-E) if s>0 else (E-max(S,O[d,j]));break
            j+=1
        if r!=r:r=(px-E)*s
        R[d]=(r-cost)/q;P[d]=(r-cost)/E*1e4
    return R,P
@njit(cache=True)
def noise(O,H,L,C,a0,fin,cost,step,vm):
    """Momentum de Zarattini : bande de bruit = ecart moyen 14 j a la meme heure ; controle toutes les `step` min ; sortie au retour sous la bande ou en cloture. Resultat en pb/jour"""
    nd=len(O);m=(fin-a0)//step;mv=np.full((14,m),np.nan);k=0;R=np.full(nd,np.nan);pc=np.nan;NT=np.zeros(nd)
    for d in range(nd):
        op=np.nan;c=np.full(m+1,np.nan)
        for j in range(a0,a0+10):
            if O[d,j]==O[d,j]: op=O[d,j];break
        if op!=op: continue
        lastc=op
        for i in range(m):
            for j in range(a0+i*step,a0+(i+1)*step):
                if C[d,j]==C[d,j]: lastc=C[d,j]
            c[i]=lastc
        if k>=14 and pc==pc:
            pos=0;e=0.;tot=0.;nt=0
            for i in range(m):
                sg=mv[:,i].mean()*vm;U=max(op,pc)*(1+sg);D=min(op,pc)*(1-sg);x=c[i];w=pos
                if i==m-1: w=0
                elif x>U: w=1
                elif x<D: w=-1
                else: w=0
                if w!=pos:
                    if pos!=0: tot+=(x-e)*pos-cost
                    if w!=0: e=x;nt+=1
                    pos=w
            R[d]=tot/op*1e4;NT[d]=nt
        for i in range(m): mv[k%14,i]=abs(c[i]/op-1)
        k+=1;pc=lastc
    return R,NT
PD=(("<=2014",0,2014),("15-20",2015,2020),("21-26",2021,2026))
def show(n,x,y,u="pb"):
    o=[]
    for p,a,b in PD:
        v=x[(y>=a)&(y<=b)];v=v[np.isfinite(v)]
        if len(v)>50: o.append(f"{p} n{len(v)} {v.mean():+.2f}{u} t{v.mean()/v.std()*len(v)**.5:+.1f}")
    print(f"{n:34s}"," | ".join(o))
if __name__=="__main__":
    for nm,(fs,ct) in MK.items():
        u,G=get(fs);A=[G[k] for k in "ohlc"];y=u.year.values;print("=====",nm,len(u),"(frais compris)")
        a0,f=(T(9,30),T(16)) if nm!="EURUSD" else (T(3),T(16))
        for n in(5,15,30):
            for sl in(0,1): show(f"ORB {n}min stop {'bougie' if sl==0 else '10%ATR'}",orb(*A,a0,n,f,ct,sl)[0],y,"R")
        if nm=="OR": show("ORB 30min depuis 8h20",orb(*A,T(8,20),30,f,ct,0)[0],y,"R")
        for vm in(1.,1.5): show(f"momentum bande de bruit x{vm}",noise(*A,a0,f,ct,30,vm)[0],y)
        X=pd.DataFrame(A[3]).ffill(axis=1).values; px=np.c_[A[0][:,:1],X]; ok=np.isfinite(A[3]).sum(1)>700; rows=[]
        for a in range(0,1410,30):
            for w in(60,120,180,240,360,480,720):
                b=a+w
                if b>1380: continue
                r=(px[:,b]/px[:,a]-1)*1e4; r[~ok]=np.nan; c1=ct/px[:,a]*1e4
                for s in(1,-1):
                    v=r*s-c1; t=[]
                    for _,p,q in PD: z=v[(y>=p)&(y<=q)&np.isfinite(v)]; t+=[z.mean(),z.mean()/z.std()*len(z)**.5] if len(z)>50 else [np.nan,np.nan]
                    rows.append((f"{(a//60+18)%24}h{a%60:02d}",f"{(b//60+18)%24}h{b%60:02d}","achat" if s>0 else "vente",*np.round(t,1)))
        d=pd.DataFrame(rows,columns="deb_NY fin_NY sens m_old t_old m15 t15 m21 t21".split()); print("  fenetres : 5 meilleures sur 2015-20\n",d.sort_values("t15",ascending=False).head(5).to_string(index=False)); d["min"]=d[["t_old","t15","t21"]].min(axis=1); print("  plus stables\n",d.sort_values("min",ascending=False).head(4).to_string(index=False))
