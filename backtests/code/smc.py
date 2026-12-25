import sys; sys.path.insert(0,sys.argv[1]+"/code")
from opr import load,fives,stats
import numpy as np,pandas as pd
from numba import njit
D,O,H,L,C=load(sys.argv[1]+"/m1.npz"); nd=len(D); g=np.full(1,0)
# grille continue (tous les jours civils) pour que l'indice = temps reel
cal=pd.date_range(D[0],D[-1]); pos=cal.get_indexer(D); N=len(cal)*1440
def ex(a): b=np.full((len(cal),1440),np.nan); b[pos]=a.reshape(nd,1440); return b.ravel()
O,H,L,C=map(ex,(O,H,L,C)); o5,h5,l5,c5=fives(O,H,L,C)
wk=((cal+pd.Timedelta(days=1)).to_period("W-SUN")).asi8 if False else np.array([(d+pd.Timedelta(days=1)).isocalendar()[0]*100+(d+pd.Timedelta(days=1)).isocalendar()[1] if d.dayofweek==6 else d.isocalendar()[0]*100+d.isocalendar()[1] for d in cal])
wid=pd.factorize(wk)[0]; dh=np.nanmax(np.where(np.isnan(H),-1e9,H).reshape(-1,1440),1); dl=np.nanmin(np.where(np.isnan(L),1e9,L).reshape(-1,1440),1)
WH=pd.Series(dh).groupby(wid).max().values; WL=pd.Series(dl).groupby(wid).min().values
PH=np.r_[np.nan,WH[:-1]][wid]; PL=np.r_[np.nan,WL[:-1]][wid]   # semaine precedente, par jour
def levels(kind):
    n5=len(cal)*288; up=np.repeat(PH,288); lo=np.repeat(PL,288)
    if kind=="sem": return lo.copy(),up.copy(),lo,up
    a=np.where(np.isnan(H),-1e9,H).reshape(-1,240).max(1); b=np.where(np.isnan(L),1e9,L).reshape(-1,240).min(1); v=np.where(a>-1e8)[0]; sl=np.full(len(a),np.nan); sh=sl.copy(); cl=ch=np.nan; nx={}
    for q in range(2,len(v)-2):
        i=v[q]
        if b[i]<b[v[q-2]] and b[i]<b[v[q-1]] and b[i]<b[v[q+1]] and b[i]<b[v[q+2]]: nx.setdefault(v[q+2]+1,[0,0])[0]=b[i]
        if a[i]>a[v[q-2]] and a[i]>a[v[q-1]] and a[i]>a[v[q+1]] and a[i]>a[v[q+2]]: nx.setdefault(v[q+2]+1,[0,0])[1]=a[i]
    for i in range(len(a)):
        if i in nx:
            if nx[i][0]: cl=nx[i][0]
            if nx[i][1]: ch=nx[i][1]
        sl[i]=cl; sh[i]=ch
    return np.repeat(sl,48),np.repeat(sh,48),lo,up
@njit(cache=True)
def run(O,H,L,C,o,h,l,c,tf,LL,UL,TL,TH,slm,tpm,eng,react,spr,comm,hold,both):
    """Balayage du niveau -> bougie englobante + FVG (tf minutes) dans `react` minutes apres le nouvel extreme -> ordre limite au bord du FVG.
       slm 0=sous la bougie du FVG 1=sous l'extreme du balayage ; tpm 0=extreme hebdo oppose, >0 = RR fixe. Marge de 0.5 pip sous le stop."""
    n=len(c);R=[];T=[];K=[];Q=[];SD=[];f=0
    for sd in(1,-1):
        if both==0 and sd==-1: continue
        i=2;act=False;ext=0.;ei=0;used=np.nan;p1=-1;p2=-1
        while i<n:
            if c[i]!=c[i]: i+=1;continue
            lev=LL[(i*tf)//5] if sd==1 else UL[(i*tf)//5]
            if lev==lev and lev!=used:
                if (sd==1 and l[i]<lev) or (sd==-1 and h[i]>lev): act=True;ext=l[i] if sd==1 else h[i];ei=i;used=lev
            if act:
                if sd==1 and l[i]<ext: ext=l[i];ei=i
                if sd==-1 and h[i]>ext: ext=h[i];ei=i
                if (i-ei)*tf>react: act=False
                elif p1>=0 and p2>=0 and i-p2<=3 and p2>=ei-1:
                    ok=(l[i]-h[p2]>=.3e-4 and c[p1]>o[p1]) if sd==1 else (l[p2]-h[i]>=.3e-4 and c[p1]<o[p1])
                    if ok and eng: ok=(c[p1]>max(o[p2],c[p2]) and o[p1]<=min(o[p2],c[p2])+.2e-4 and c[p2]<=o[p2]) if sd==1 else (c[p1]<min(o[p2],c[p2]) and o[p1]>=max(o[p2],c[p2])-.2e-4 and c[p2]>=o[p2])
                    if ok:
                        act=False;E=l[i] if sd==1 else h[i]
                        if slm==1: S=ext-sd*.5e-4
                        else: S=(min(l[p1],l[p2]) if sd==1 else max(h[p1],h[p2]))-sd*.5e-4
                        k=(E-S)*sd;tp=(TH[(i*tf)//5] if sd==1 else TL[(i*tf)//5]) if tpm==0 else E+sd*tpm*k
                        if k>=1.5e-4 and (tp-E)*sd>=2*k*(1 if tpm==0 else 0) and tp==tp:
                            j=(i+1)*tf;lim=min(len(C),j+1440);fill=False
                            while j<lim:
                                if C[j]==C[j]:
                                    if sd==1:
                                        if L[j]+spr<=E: fill=True;break
                                        if H[j]>=tp: break
                                    else:
                                        if H[j]>=E: fill=True;break
                                        if L[j]+spr<=tp: break
                                j+=1
                            i=max(i,j//tf) if not fill else i
                            if fill:
                                t0=j;q=np.nan;lim=min(len(C),j+hold);px=E;first=True
                                while j<lim:
                                    if C[j]==C[j]:
                                        if sd==1:
                                            px=C[j]
                                            if L[j]<=S: q=(S if first else min(S,O[j]))-E;break
                                            if not first and H[j]>=tp: q=tp-E;break
                                        else:
                                            px=C[j]+spr
                                            if H[j]+spr>=S: q=E-(S if first else max(S,O[j]+spr));break
                                            if not first and L[j]+spr<=tp: q=E-tp;break
                                        first=False
                                    j+=1
                                if q!=q: q=(px-E)*sd
                                R.append((q-comm)/k);T.append(t0);K.append(k*1e4);Q.append((tp-E)*sd/k);SD.append(sd);i=max(i,j//tf)
            p2=p1;p1=i;i+=1
    return np.array(R),np.array(T),np.array(K),np.array(Q),np.array(SD)
def go(kind="sem",tf=5,slm=0,tpm=0.,eng=1,react=240,spr=.3e-4,comm=.7e-4,hold=14400):
    LL,UL,TL,TH=LV[kind]; A=(o5,h5,l5,c5) if tf==5 else (O,H,L,C); r,t,k,q,s=run(O,H,L,C,*A,tf,LL,UL,TL,TH,slm,float(tpm),eng,react,spr,comm,hold,1)
    x=pd.DataFrame(dict(r=r,k=k,rr=q,sd=s),index=cal[0]+pd.to_timedelta(t,unit="m")).sort_index(); return x
LV={k:levels(k) for k in("sem","h4")}
if __name__=="__main__":
    print("niveau tf stop        cible | n  gagnants%  RR median risque(pips) | R sans frais (t) | R frais reels (t) DD | 2015-19 / 2020-26")
    for kind in("sem","h4"):
        for tf in(5,1):
            for slm in(0,1):
                for tpm in(0,2,5,10,20):
                    a=go(kind,tf,slm,tpm); b=go(kind,tf,slm,tpm,spr=0,comm=0); s,z=stats(a.r.values),stats(b.r.values)
                    print(f"{kind:4s} M{tf} {'bougie FVG' if slm==0 else 'extreme   '} {'hebdo oppose' if tpm==0 else 'RR '+str(tpm):12s}| {s['n']:4d} {float(s['wr']):5.1f} {a.rr.median():5.1f} {a.k.median():5.1f} | {float(z['R']):7.1f} ({float(z['t']):5.2f}) | {float(s['R']):7.1f} ({float(s['t']):5.2f}) {float(s['DD']):6.1f} | {a.r[:'2019'].sum():7.1f} / {a.r['2020':].sum():7.1f}")
