#!/bin/bash
# Telecharge les bougies 1 minute HistData et construit les fichiers .npz. Usage : bash backtests/fetch.sh [nom...]
# noms : m0 m1 (EURUSD) x0 x1 (or) n0 n1 (Nasdaq) GBPUSD SPXUSD XAGUSD ; sans argument : tout.
R=$(cd "$(dirname "$0")" && pwd); LAST_YEAR=2026; LAST_MONTH=${LAST_MONTH:-11}
one() { # DOSSIER PAIRE ANNEE [MOIS]
  out=$1; P=$2; y=$3; m=$4; f=$out/${P}_$y$m.zip; [ -s "$f" ] && return; p=${P,,}
  u="https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/$p/$y${m:+/$m}"
  jar=$(mktemp); tk=$(curl -s -m 40 -c "$jar" "$u" | grep -o 'id="tk" value="[^"]*"' | head -1 | cut -d'"' -f4)
  dm=$y; [ -n "$m" ] && dm=$y$(printf %02d "$m")
  curl -s -m 100 -b "$jar" -e "$u" -o "$f.tmp" --data-urlencode "tk=$tk" --data "date=$y&datemonth=$dm&platform=ASCII&timeframe=M1&fxpair=$P" https://www.histdata.com/get.php
  rm -f "$jar"; if [ "$(head -c 2 "$f.tmp")" = PK ]; then mv "$f.tmp" "$f"; else rm -f "$f.tmp"; echo "echec $P $y$m"; fi
}
export -f one
get() { # NOM PAIRE DEBUT FIN
  d=$R/raw/$1; mkdir -p "$d"
  { for y in $(seq "$3" "$4"); do if [ "$y" = $LAST_YEAR ]; then for m in $(seq 1 "$LAST_MONTH"); do echo "$d $2 $y $m"; done; else echo "$d $2 $y"; fi; done; } | xargs -P 3 -L 1 bash -c 'one "$@"' _
  python3 "$R/code/load.py" "$d" "$R/$1.npz" | tail -1
}
for n in ${@:-m0 m1 x0 x1 n0 n1 GBPUSD SPXUSD XAGUSD}; do case $n in
  m0) get m0 EURUSD 2003 2014;; m1) get m1 EURUSD 2015 2026;; x0) get x0 XAUUSD 2009 2014;; x1) get x1 XAUUSD 2015 2026;;
  n0) get n0 NSXUSD 2011 2014;; n1) get n1 NSXUSD 2015 2026;; GBPUSD|SPXUSD|XAGUSD) get $n $n 2015 2026;; esac; done
