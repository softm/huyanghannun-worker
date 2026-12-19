#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
test -z "$(git status --porcelain)" || { echo 'Use a clean dedicated checkout'; exit 1; }
branch="$(git branch --show-current)"
test "$branch" = feature/initial-foundation || { echo 'Unexpected branch'; exit 1; }
git pull --ff-only origin "$branch"
tmp="$(mktemp -d)"
trap 'rm -rf "$tmp"' EXIT
command -v datagokr >/dev/null || { echo 'Install datagokr-mcp==0.1.5 first'; exit 1; }
datagokr download 15013111 --out "$tmp/download"
python3 -c 'from pathlib import Path; import shutil,sys; p=list(Path(sys.argv[1]).rglob("*.csv")); assert len(p)==1,p; shutil.copyfile(p[0],sys.argv[2])' "$tmp/download" "$tmp/official.csv"
node collectors/standard-csv.mjs "$tmp/official.csv"
node --input-type=module -e 'import fs from "node:fs";import {gunzipSync} from "node:zlib";const rows=JSON.parse(fs.readFileSync("input/forests.json"));const regions={};for(const r of rows)regions[r.region]=(regions[r.region]||0)+1;console.log(JSON.stringify({count:rows.length,regions}));if(rows.length<150||Object.keys(regions).length<10)throw Error("Incomplete coverage");if(fs.existsSync("data/manifest.json")){const old=JSON.parse(fs.readFileSync("data/manifest.json"));const previous=JSON.parse(gunzipSync(fs.readFileSync("data/"+old.files.forests.path)));if(rows.length<previous.filter(r=>r.forestId.startsWith("standard:")).length*0.95)throw Error("Unexpected count decline");}'
if test -f data/manifest.json; then cp data/manifest.json "$tmp/previous.json"; fi
node scripts/build-data.mjs
if test -f "$tmp/previous.json" && node --input-type=module -e 'import fs from "node:fs";const a=JSON.parse(fs.readFileSync(process.argv[1]));const b=JSON.parse(fs.readFileSync("data/manifest.json"));process.exit(a.dataVersion===b.dataVersion?0:1)' "$tmp/previous.json"; then
 cp "$tmp/previous.json" data/manifest.json
 echo 'Dataset unchanged'; exit 0
fi
git add data/manifest.json data/versions/
git diff --cached --quiet && exit 0
git commit -m "Update validated official forest dataset"
git push origin "$branch"

