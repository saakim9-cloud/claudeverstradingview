# HistData M1 (BID, heure de New York, ete compris) -> tableau par jour de Londres, minute par minute
import sys,glob,zipfile,io,numpy as np,pandas as pd
L=[]
for f in sorted(glob.glob(sys.argv[1]+"/*.zip")):
    z=zipfile.ZipFile(f); n=[i for i in z.namelist() if i.endswith(".csv")][0]
    L.append(pd.read_csv(io.BytesIO(z.read(n)),sep=";",header=None,names=["t","o","h","l","c","v"],usecols=range(5),dtype={"t":str}))
d=pd.concat(L); t=pd.DatetimeIndex(pd.to_datetime(d.t,format="%Y%m%d %H%M%S")); g=pd.Series(t,index=t).sort_index()
# controle : ouverture du dimanche en heure du fichier (17h toute l'annee = heure de New York avec heure d'ete)
su=g[g.index.dayofweek==6]; su=su[su.index.hour>=12].groupby(su[su.index.hour>=12].index.date).min(); su.index=pd.to_datetime(su.index); print("heure d'ouverture du dimanche, ete (avr-sept) / hiver (dec-fev) :"); hh=su.dt.hour
print(pd.DataFrame({"ete":hh[hh.index.month.isin(range(4,10))].groupby(lambda x:x.year).agg(lambda v:v.value_counts().to_dict()),"hiver":hh[hh.index.month.isin([12,1,2])].groupby(lambda x:x.year).agg(lambda v:v.value_counts().to_dict())}).to_string())
d.index=t.tz_localize("America/New_York",ambiguous="NaT",nonexistent="NaT"); d=d[d.index.notna()]; d.index=d.index.tz_convert("Europe/London"); d=d.drop(columns="t"); d=d[~d.index.duplicated()].sort_index()
d=d[d.index<pd.Timestamp("2026-12-01",tz="Europe/London")]
days=d.index.normalize().tz_localize(None); m=d.index.hour*60+d.index.minute; u=days.unique()
i=u.get_indexer(days); A={}
for k in "ohlc": a=np.full((len(u),1440),np.nan,np.float64); a[i,m]=d[k].values; A[k]=a
np.savez(sys.argv[2],days=u.values.astype("datetime64[D]"),**A)
print(len(d),"minutes",u[0],u[-1]); print(pd.Series(1,index=days).groupby(days.year).sum().to_string())
