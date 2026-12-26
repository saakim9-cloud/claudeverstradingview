"""Out-of-sample 2018-2025: 15m footprint, stop beyond wick, 2R. Rules frozen from run.py.
mkdir -p zold nold; download.sh YYYYMM zold; prep_oos.py zold/YYYYMM.zip nold YYYYMM; oos.py YEAR (each year); oos.py report"""
import sys,os;sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from bt import *
def year(y):
    z=[np.load(f) for f in sorted(glob.glob(f'nold/{y}*.npz'))]
    t,b,a=[np.concatenate([q[k] for q in z]) for k in 'tba'];t=np.maximum.accumulate(t);out=[]
    def add(name,d,S,sig,s,p):
        sig=sig.astype(np.int64)
        for sp in(False,True):
            x=stats(sim(t,b,a,S,sig,np.asarray(s),np.asarray(p),sp));x['name']=name;x['spread']=sp;x['year']=y;out.append(x)
    for row,tag in((.5,''),(round(b.mean()/4500*.5,3),' scaled rows')):
        T,S,X,X2=bars(t,b,a,900000,row);d=frame(T,X,X2);f=foot(d)
        st=np.where(f>0,np.minimum(d.l,d.l.shift())-.1*d.atr,np.maximum(d.h,d.h.shift())+.1*d.atr)
        add('WICK 2R'+tag,d,S,f,st,d.c+2*(d.c-st))
        if not tag:
            add('FOOTPRINT 1ATR',d,S,f,d.c-f*d.atr,d.c+2*f*d.atr);g=base(d);add('CURRENT',d,S,g,d.c-g*d.atr,d.c+2*g*d.atr)
    pd.concat(out).to_pickle(f'nold/r{y}.pkl');print(y,'ticks',len(t),'bars',len(d),'ATR %.2f'%d.atr[d.ses].median(),'spread %.2f'%np.median((a-b)[::50]))
if sys.argv[1]!='report': year(sys.argv[1])
else:
    r=pd.concat([pd.read_pickle(f) for f in sorted(glob.glob('nold/r*.pkl'))])
    for n in['WICK 2R','WICK 2R scaled rows','FOOTPRINT 1ATR','CURRENT']:
        q=r[r.name==n];print('\n'+n)
        print('  no costs   ',line(q[~q.spread].reset_index(drop=True)));k=q[q.spread];print('  real spread',line(k.reset_index(drop=True)))
        if 'WICK' in n:
            for lab,g in list(k.groupby('year'))+[('long',k[k.dir>0]),('short',k[k.dir<0])]: print('   ',lab,line(g.reset_index(drop=True)))
        else: print('    PF by year',{y:round(g.pnl[g.pnl>0].sum()/-g.pnl[g.pnl<0].sum(),2) for y,g in k.groupby('year')})
