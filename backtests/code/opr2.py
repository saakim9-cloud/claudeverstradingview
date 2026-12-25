import sys; sys.path.insert(0,sys.argv[1]+"/code")
from opr import *
D,O,H,L,C=load(sys.argv[1]+"/m1.npz"); dw=D.dayofweek.values.astype(np.int64); yr=D.year.values; o5,h5,l5,c5=fives(O,H,L,C); R={n:rsi(c5,n) for n in range(7,22)}
tf=np.array([0,1,1,1,1,0,0],bool); all5=np.array([1,1,1,1,1,0,0],bool)
def go(start=530,end=535,rr=2.5,n=9,os=35.,ob=70.,mode=1,spr=.3e-4,comm=.7e-4,mask=tf,sel=None,last=1080,eod=0):
    d=dw if sel is None else np.where(sel,dw,6); return sim(d,O,H,L,C,h5,l5,c5,R[n],start,end,rr,float(os),float(ob),mode,0,last,spr,comm,mask,eod)
f=lambda s:" ".join(f"{k}={float(v):g}" for k,v in s.items())
COST={"sans frais":(0,0),"spread 0.3":(.3e-4,0),"spread 0.3 + 7$/lot":(.3e-4,.7e-4),"standard 1.0 pip":(1e-4,0)}
vid=(D>="2026-01-02")&(D<="2026-10-06"); oos=D<"2026-01-01"; post=D>"2026-10-06"
print("=== reglages de la video"); 
for c,(s,m) in COST.items():
    a,k=go(spr=s,comm=m); print(f"{c:22s} | video 2026: {f(stats(a[vid]))} | 2015-2025: {f(stats(a[oos]))} | apres video: {f(stats(a[post]))}")
a,k=go(); a0,_=go(spr=0,comm=0); print("risque median pips",np.nanmedian(k),"part des frais (R)",round(np.nanmean(a0)-np.nanmean(a),3))
print("par annee, R (sans frais / frais reels) + WR:"); [print(y,f(stats(a0[yr==y])),"|",f(stats(a[yr==y]))) for y in range(2015,2027)]
b,_=go(mode=0,mask=all5,spr=0,comm=0); print("OPR sans RSI, 5j, sans frais 2015-2025:",f(stats(b[oos])))
b,_=go(rr=2.5,eod=1260); print("variante cloture 21h:",f(stats(b[oos])))
print("=== methode de la video refaite chaque annee (spread 0.3 sans commission pour choisir) puis appliquee a l'annee suivante")
T=lambda a:np.nansum(a); W=[]
for y in range(2015,2027):
    s=yr==y; best=max(((T(go(st,en,rr,mode=0,comm=0,mask=all5,sel=s)[0]),st,en,rr) for st in range(480,540,5) for en in range(st+5,545,5) for rr in(1.,1.5,2.,2.5,3.)))
    _,st,en,rr=best; x=go(st,en,rr,mode=0,comm=0,mask=all5,sel=s)[0]; pj=[T(x[dw==i]) for i in range(5)]; mk=np.array([p>0 for p in pj]+[False]*2)
    if not mk.any(): mk=all5
    g=sorted(((T(go(st,en,rr,n,os,ob,1,comm=0,mask=mk,sel=s)[0]),n,os,ob) for n in range(7,22) for os in range(5,45,5) for ob in range(60,100,5)),reverse=True); b2=g[0]
    ins=stats(go(st,en,rr,*b2[1:],1,comm=0,mask=mk,sel=s)[0]); row=[y,f"{(st+60)//60}h{(st+60)%60:02d}-{(en+60)//60}h{(en+60)%60:02d}",rr,"".join("LMmJV"[i] for i in range(5) if mk[i]),b2[1:],best[0],ins]
    nx={}
    if y<2026:
        for c in("spread 0.3","spread 0.3 + 7$/lot"): nx[c]=stats(go(st,en,rr,*b2[1:],1,spr=COST[c][0],comm=COST[c][1],mask=mk,sel=yr==y+1)[0])
    W.append((ins.get("R"),*(nx[c]["R"] for c in nx))); print(y,row[1],"RR",rr,row[3],"RSI",b2[1:],"| choisi sur l'annee:",f(ins),"|| annee suivante:",{c[:18]:(float(v["R"]),float(v["wr"])) for c,v in nx.items()})
w=np.array([x for x in W if len(x)==3]); print("moyenne R/an : annee optimisee",w[:,0].mean().round(1),"| suivante spread seul",w[:,1].mean().round(1),"| suivante frais reels",w[:,2].mean().round(1),"| annees suivantes positives (frais reels)",int((w[:,2]>0).sum()),"/",len(w))
