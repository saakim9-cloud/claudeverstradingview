#!/bin/bash
# $1=YYYYMM $2=outdir
y=${1:0:4}; m=$((10#${1:4:2})); f=$2/$1.zip
unzip -tq $f >/dev/null 2>&1 && { echo "$1 have"; exit; }
u="https://www.histdata.com/download-free-forex-historical-data/?/ascii/tick-data-quotes/xauusd/$y/$m"
tk=$(curl -s --max-time 25 "$u" | grep -oP 'id="tk" value="\K[^"]+' | head -1)
[ -z "$tk" ] && { echo "$1 no token"; exit; }
curl -s --max-time 100 -o $f -w "$1 %{http_code} %{size_download} %{time_total}s\n" -e "$u" --data-urlencode "tk=$tk" -d "date=$y&datemonth=$1&platform=ASCII&timeframe=T&fxpair=XAUUSD" https://www.histdata.com/get.php
unzip -tq $f 2>&1 | tail -1
