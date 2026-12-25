import sys; src=open("asia.py").read(); src=src[:src.index('x=base(("x0"')]
src=src.replace("return x.dropna","globals().update(HI=hi,LO=lo,OO=O,HH=H,LL=L,cl_=cl,uu=u); return x.dropna"); exec(src); x=base(("x0","x1"),.32); o={}
for d in range(len(uu)):  # entree au niveau (ordre stop), M1
    t=uu[d]
    if t not in x.index: continue
    q=x.loc[t]
    if not(.35<=q.rel<.55): continue
    s=q.s;j=int(q.j)-1;lv=HI[d]+.001 if s>0 else LO[d]-.001; E=max(lv,OO[d,j]) if s>0 else min(lv,OO[d,j]);k=q.k;S0=E-s*k;h,l=HH[d,j:1020],LL[d,j:1020]; b=(l<=S0) if s>0 else (h>=S0); b[0]=False
    xo=OO[d,1020] if OO[d,1020]==OO[d,1020] else OO[d,j:1020][np.isfinite(OO[d,j:1020])][-1]
    e=S0 if b.any() else xo; o[t]=((e-E)*s-.32)/k*100
o=pd.Series(o); 
for a,b in(("2009","2026"),("2018","2026"),("2026-07-01","2026-11-13"),("2026-01-01","2026-11-13")): v=o[a:b]; print(a,b,len(v),"net $ (risque 100)",round(v.sum()),"gagn",round(100*(v>0).mean(),1),"PF",round(v[v>0].sum()/-v[v<0].sum(),2))
print(o["2026-10-01":].round(0).to_dict())
