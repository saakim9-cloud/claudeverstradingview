# Programmes de test

    pip install numpy pandas numba
    bash backtests/fetch.sh              # données HistData, non versionnées (hôte www.histdata.com requis)
    cd backtests/code && python3 -W ignore asia2.py ..   # le paramètre est le dossier des .npz

`an.py` et `sim15.py` prennent le fichier lui-même : `an.py ../m1.npz sortie.csv`, `sim15.py ../m1.npz`.

| Programme | Contenu |
|---|---|
| `load.py` | Convertit les archives en tableaux jour x minute, **heure de Londres** |
| `an.py`, `deep.py`, `d2.py`, `d3.py` | Vente EURUSD : base, validation 2003-2014, choix de 9h45 |
| `or6h.py`, `asia.py`, `asia2.py`, `exp2.py` | Or : 6h Paris, cassure du range asiatique, filtres, rejeu du script Pine |
| `more.py`, `combo.py` | Momentum Nasdaq et combinaison avec EURUSD |
| `opr2.py`, `smc.py`, `fvg.py`, `fvg2.py`, `bias.py`, `sess.py`, `ifvg.py`, `kz.py`, `crt.py`, `po3.py` | Méthodes rejetées |
| `gold.py`, `gold2.py` | Pistes sur l'or rejetées ou fragiles |
| `synth.py` | Prix aléatoires, pour contrôler un simulateur |
