import sys,numpy as np,pandas as pd
Z=np.load(sys.argv[1]); days=pd.DatetimeIndex(Z["days"]); O,H,Lo,C=(Z[k] for k in "ohlc"); dw=days.dayofweek.values; yr=days.year.values
def run(a=540,b=780,sl=40.,side=-1,dset=(1,2,3,4),spr=.3,comm=7.,extra=0.):
    """BID M1. Short: vend au bid, rachat/stop a l'ask (bid+spr). Stop en gap = prix d'ouverture de la minute."""
    o,h,l,c=O[:,a:b],H[:,a:b],Lo[:,a:b],C[:,a:b]; s=spr*1e-4
    ok=np.isin(dw,dset)&(np.isfinite(o[:,:5]).any(1))&(np.isfinite(c[:,-15:]).any(1))&(np.isfinite(c).mean(1)>.6)
    o,h,l,c=o[ok],h[ok],l[ok],c[ok]; n=np.arange(len(o))
    e=o[n,np.isfinite(o).argmax(1)]+(s if side>0 else 0); x=c[n,b-a-1-np.isfinite(c[:,::-1]).argmax(1)]+(s if side<0 else 0)
    p=side*(x-e)*1e4; hit=np.zeros(len(o),bool)
    if sl:
        adv=((h+s)-e[:,None])*1e4 if side<0 else (e[:,None]-l)*1e4; t=np.nan_to_num(adv,nan=-9e9)>=sl-1e-6; hit=t.any(1); k=t.argmax(1)
        op=((o[n,k]+s-e) if side<0 else (e-o[n,k]))*1e4; p=np.where(hit,-np.maximum(sl,op),p)
    return pd.DataFrame({"pips":p-extra,"usd":(p-extra)*10-comm,"hit":hit,"e":e,"x":x},index=days[ok])
def st(r):
    u=r.usd; q=u.cumsum(); dd=(q.cummax().clip(lower=0)-q).max(); w=u[u>0].sum(); l=-u[u<0].sum()
    return f"n={len(u)} net={u.sum():.0f} gagn={100*(u>0).mean():.1f}% PF={w/l:.3f} moy={u.mean():.1f} DD={dd:.0f} t={u.mean()/u.std()*len(u)**.5:.2f} SL={int(r.hit.sum())}"
if __name__=="__main__":
    r=run(); r.to_csv(sys.argv[2]); print("BASE      ",st(r)); print("depuis2020",st(r[r.index>="2020"])); print("2015-2019 ",st(r[r.index<"2020"]))
    print(r.loc[r.index.isin(pd.to_datetime(["2024-01-23","2024-01-12","2026-01-06"]))].round(5).to_string())
    for y,g in r.groupby(r.index.year): print(y,st(g))
    print("-- couts en plus (pips/trade)"); [print(k,st(run(extra=k))) for k in(.5,1,1.5,2)]
    print("-- stop"); [print(k,st(run(sl=k))) for k in(20,30,50,60,None)]
    print("-- jours"); [print(n,st(run(dset=(i,)))) for i,n in enumerate(["lun","mar","mer","jeu","ven"])]
    print("-- decalage entree"); [print(f"{a//60}:{a%60:02d}",st(run(a=a))) for a in(525,535,541,545,555,570)]
    print("-- decalage sortie"); [print(f"{b//60}:{b%60:02d}",st(run(b=b))) for b in(765,775,785,795,810)]
    mo=r.usd.groupby(r.index.to_period("M")).sum(); s=(r.usd<=0).astype(int); q=r.usd.cumsum(); hw=q.cummax(); sous=(q<hw); 
    print("mois gagnants %",round(100*(mo>0).mean()),"pire mois",round(mo.min()),"serie perdante",int(s.groupby((s==0).cumsum()).sum().max()),"sommet le",q.idxmax().date(),"dernier cumul",round(q.iloc[-1]))
    # balayage + correction de selection (reality check, bootstrap par jour)
    V,M=[],[]; base=days[np.isin(dw,(1,2,3,4))]
    for h0 in range(0,21):
        for n in range(1,9):
            if h0+n<=21:
                for sd in(-1,1):
                    k=run(h0*60,(h0+n)*60,side=sd); V.append((h0,h0+n,"V" if sd<0 else "A")); M.append(k.usd.reindex(base).fillna(0).values)
    M=np.array(M).T; N=len(M); mu,sg=M.mean(0),M.std(0); T=mu/sg*N**.5; od=np.argsort(-T); i0=V.index((9,13,"V"))
    print("-- balayage",len(V)); [print(V[i],round(M[:,i].sum()),round(T[i],2)) for i in od[:10]]; print("rang 9-13 V:",list(od).index(i0)+1)
    W=np.random.default_rng(0).multinomial(N,np.full(N,1/N),4000)/N; bs=((W@M-mu)/sg*N**.5).max(1); print("max|hasard median/95%:",np.round(np.percentile(bs,[50,95]),2),"p corrige 9-13 =",round((bs>=T[i0]).mean(),4))
    b=(W@M[:,i0])*N; print("IC95 du gain net",np.percentile(b,[2.5,97.5]).round())
