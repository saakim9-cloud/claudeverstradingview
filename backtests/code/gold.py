from more import *
u,G=get(("x0","x1"));y=u.year.values;X=pd.DataFrame(G["c"]).ffill(axis=1).values;ok=np.isfinite(G["c"]).sum(1)>700
tot=np.nansum
def w(a,b,c): 
    p=G["o"][:,a].copy(); k=~np.isfinite(p); p[k]=X[k,max(a-1,0)]; r=(X[:,b-1]-p-c)/p*1e4; r[~ok]=np.nan; return r
print("achat, sortie 22h NY (4h Paris), frais 0.32$");
for a in(0,1,2,5,10,15,30,45,60,90,120): show(f"entree 18h+{a}min",w(a,240,.32),y)
print("spread plus large a l'entree"); 
for c in(.6,1.,1.5): show(f"18h15->22h frais {c}$",w(15,240,c),y); show(f"19h->22h frais {c}$",w(60,240,c),y)
print("derive par heure (pb, sans frais) : or monte-t-il partout ?")
for h in range(0,23): 
    r=w(h*60,h*60+60,0); print(f"{(h+18)%24:02d}h",*[f"{np.nanmean(r[(y>=a)&(y<=b)]):+.2f}" for _,a,b in PD],end=" ; ")
print(); r=w(15,240,.6); 
for n,z in(("18h15-22h",r),("19h-22h",w(60,240,.6)),("detenir 24h/24",(X[:,-1]/np.r_[np.nan,X[:-1,-1]]-1)*1e4)):
    s=pd.Series(z,index=u).dropna();q=s.cumsum()/100; print(n,"frais 0.6$ %/an:",{int(k):round(v/100,1) for k,v in s.groupby(s.index.year).sum().items()},"DD %",round((q.cummax()-q).max(),1),"Sharpe 21-26",round(s["2021":].mean()/s["2021":].std()*252**.5,2))
