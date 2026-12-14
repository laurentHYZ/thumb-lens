#!/usr/bin/env bash
# Refresh the data files from the sources build.py expects.
set -euo pipefail
cd "$(dirname "$0")"

curl -sSL -o dep.geojson \
  https://raw.githubusercontent.com/gregoiredavid/france-geojson/master/departements-version-simplifiee.geojson
curl -sSL -o dom.geojson \
  https://raw.githubusercontent.com/gregoiredavid/france-geojson/master/departements-avec-outre-mer.geojson
curl -sS --compressed -o communes.json \
  'https://geo.api.gouv.fr/communes?fields=nom,code,codeDepartement,population,surface'
curl -sS -o deps.json \
  'https://geo.api.gouv.fr/departements?fields=nom,code,region,chefLieu'

python3 build.py
