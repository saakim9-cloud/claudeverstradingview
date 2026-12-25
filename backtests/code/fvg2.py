import sys; from fvg import *
rows=[]
for s in G:
    for tf in(15,60,240):
        for m in range(4):
            for sl in(0,1):
                for rr in(1,2,3,5):
                    for en in(0,1):
                        a,b=go(s,tf,m,sl,rr,0,en),go(s,tf,m,sl,rr,1,en)
                        if len(b)<150: continue
                        t=lambda x:x.r.mean()/x.r.std()*len(x)**.5
                        rows.append((s,tf,MN[m],sl,rr,en,len(b),a.r.mean(),t(a),b.r.mean(),t(b),b.r[:'2020'].mean(),b.r['2021':].mean()))
d=pd.DataFrame(rows,columns="marche tf brique stop rr entree n brut t_brut net t_net net15_20 net21_26".split()); print(len(d),"variantes ; nettes positives:",int((d.net>0).sum()),"; positives sur les 2 periodes:",int(((d.net15_20>0)&(d.net21_26>0)).sum()),"; t_net>2:",int((d.t_net>2).sum()))
print(d.sort_values("t_net",ascending=False).head(10).round(3).to_string(index=False)); print(d.groupby(["marche","tf","brique"])[["brut","net"]].mean().round(3).to_string())
