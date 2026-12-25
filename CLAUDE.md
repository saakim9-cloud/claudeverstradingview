# Stratégies de trading : mémoire du projet

Répondre en français simple. L'utilisateur trade surtout l'or (XAUUSD) et suit l'heure de Paris (= Londres + 1 h toute l'année).

## Stratégies retenues, en DÉMO uniquement

Rien n'est validé en réel. Chiffres frais compris, données jusqu'au 13 novembre 2026.

**EURUSD, `eurusd_frankfurt_fix_short.pine`** : vente 9h45, clôture 13h00 Londres (10h45-14h00 Paris), lundi-vendredi, stop 40 pips, sans objectif.
- 2003-2026, 1 lot : +89 464 $, 21 années gagnantes sur 24, pire baisse 7 915 $. Depuis 2015 : +36 867 $.
- Environ 1,5 pip par trade : très sensible aux frais. 9h45 a été choisi en voyant toutes les périodes.
- Cause probable : achats de dollars avant le fixing BCE (Krohn, Mueller, Whelan, Journal of Finance 2024).
- La version d'origine (9h00, mardi-vendredi) donnait peu en 2003-2014. Elle est enregistrée sur TradingView et a perdu 763 $ du 17 novembre au 24 décembre 2026.

**Or, `xauusd_asian_range_breakout.pine`** : range 1h-6h Paris, premier côté cassé après 6h, stop = taille du range, clôture 18h, seulement si le range fait 35 à 55 % de l'amplitude moyenne sur 14 jours.
- 2009-2017 : +0,14 R par trade ; 2018-2026 (vérification) : +0,14 R. 15 années sur 18, pire baisse 16 R, environ 63 trades par an.
- Réserves : ne marche que sur l'or, 21 filtres essayés, gain nul en sortant à 14h Paris.

**À faire** : compiler sur TradingView la version EURUSD 9h45 et le script de l'or (quota atteint le 25 décembre 2026).

## Déjà testé, sans avantage prouvé (ne pas refaire sans idée nouvelle)

- OPR + RSI EURUSD ; FVG seul, avec structure ou balayage ; FVG inversé + SMT ; killzones + FVG inversé ; CRT ; PO3 + CISD ; biais daily FVG + PDH ; séquence Asie-Londres-New York.
- Liquidité hebdomadaire ou 4h + FVG, objectif lointain : positif mais repose sur quelques trades.
- MSNR 4h or, objectif 3R : positif sur 2009-2026 mais presque nul depuis 2019.
- Or : direction unique à partir de 6h Paris (faux), achat à la réouverture (artefact de spread).
- EURUSD : achat après le fixing de Londres, tendance 1 à 12 mois, cassure d'ouverture.
- Momentum Nasdaq (Zarattini) : bon depuis 2021, perdant avant 2015, très sensible aux frais.

## Pièges

- **HistData est en heure de New York avec heure d'été**, pas en EST fixe comme annoncé. Prix BID. 2023 est incomplète.
- Le prix de l'or à la réouverture (18h New York) est faussé par le spread : tester une entrée quelques minutes plus tard.
- **Contrôler tout nouveau simulateur sur des prix aléatoires** (`synth.py`) : le résultat sans frais doit être proche de 0. Un ordre en attente ne doit jamais utiliser le futur.
- Choisir les réglages sur une période, juger sur une autre, et dire combien de variantes ont été essayées.
- Pine v6 : marge par défaut de 100 %, à régler, sinon les ordres sont refusés.
- TradingView : quota d'appels journalier faible, pas de Deep Backtesting avec cet abonnement.

Programmes et mode d'emploi : `backtests/README.md`.
