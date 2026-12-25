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
# rejeu bougie par bougie 15 min de la logique Pine
from collections import deque
n=len(uu); b=lambda a,fn:fn(a.reshape(n,96,15),axis=2); import warnings; warnings.simplefilter("ignore")
h15,l15=b(HH,np.nanmax),b(LL,np.nanmin); o15=np.take_along_axis(OO.reshape(n,96,15),np.isfinite(OO.reshape(n,96,15)).argmax(2)[...,None],2)[...,0]
Q=deque(maxlen=14);p={};amb=0
for d in range(n):
    aH,aL=np.nanmax(h15[d,:20]),np.nanmin(l15[d,:20]);rg=aH-aL
    if len(Q)==14 and .35<=rg/np.mean(Q)<.55:
        pos=0
        for i in range(20,68):
            H1,L1,O1=h15[d,i],l15[d,i],o15[d,i]
            if H1!=H1: continue
            if pos==0:
                u_=H1>=aH+.001;v_=L1<=aL-.001
                if u_ and v_: amb+=1; v_=abs(O1-L1)<abs(H1-O1); u_=not v_
                if u_: pos=1;E=max(aH+.001,O1)
                elif v_: pos=-1;E=min(aL-.001,O1)
                if pos: 
                    st=E-pos*rg; continue
            elif (L1<=st) if pos>0 else (H1>=st): p[uu[d]]=((st-E)*pos-.32)/rg*100;pos=9;break
        if pos in(1,-1): x_=o15[d,68] if o15[d,68]==o15[d,68] else E; p[uu[d]]=((x_-E)*pos-.32)/rg*100
    Q.append(np.nanmax(h15[d])-np.nanmin(l15[d]))
p=pd.Series(p); print("REJEU 15 MIN:"); 
for a,z in(("2009","2026"),("2018","2026"),("2026-07-01","2026-11-13")): v=p[a:z]; print(a,z,len(v),round(v.sum()),round(100*(v>0).mean(),1),"PF",round(v[v>0].sum()/-v[v<0].sum(),2))
k=p.index.intersection(o.index); print("trades communs",len(k),"/",len(o),"correlation",round(np.corrcoef(p[k],o[k])[0,1],4),"bougies ambigues",amb)
