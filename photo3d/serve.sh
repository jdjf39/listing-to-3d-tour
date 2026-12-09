#!/bin/zsh
# Serve the 3D tour viewer for this project:   photo3d/serve.sh [port]
# Expects (run from the repo root, or set PROJECT_ROOT):
#   photos/            the listing photos
#   splat/out2/*.ply   from photo3d/run_sharp.py
#   splat/world/       from photo3d/merge.py + spotfill.py (optional: only for photos with a solved camera)
#   focal.json         name -> focal px at 2560 wide
#   tour.json          optional walking order [[name,label],...]  (copy photo3d/tour.example.json)
#   widen.json         optional {name: ratio} for photos widened with photo3d/widen.py
set -e
HERE=${0:A:h}; ROOT=${PROJECT_ROOT:-$PWD}; PORT=${1:-5241}
S=$ROOT/splat; mkdir -p $S
[ -d $HERE/viewer/node_modules ] || (cd $HERE/viewer && npm install --silent)
ln -sf $HERE/viewer/index.html $S/index.html
ln -sf $HERE/viewer/tour.html $S/tour.html
ln -sfn $HERE/viewer/node_modules $S/node_modules
for f in focal.json tour.json widen.json; do [ -f $ROOT/$f ] && ln -sf $ROOT/$f $S/$f; done
[ -f $S/world/manifest.json ] || { mkdir -p $S/world; echo '{}' > $S/world/manifest.json; }
python3 - "$ROOT/photos" "$S/photos.json" <<'PY'
import sys, os, json
from PIL import Image
d, out = sys.argv[1], sys.argv[2]; r = {}
for f in sorted(os.listdir(d)):
    n, e = os.path.splitext(f)
    if e.lower() in ('.jpg', '.jpeg', '.png', '.webp'): r[n] = list(Image.open(os.path.join(d, f)).size)
json.dump(r, open(out, 'w')); print(len(r), 'photos')
PY
echo "Open http://localhost:$PORT"
python3 -m http.server $PORT -d $S
