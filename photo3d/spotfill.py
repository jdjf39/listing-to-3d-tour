# usage: python photo3d/spotfill.py [outdoor,names]
# For each spot, gather other photos' filler splats that fall OUTSIDE this photo's view (so no doubling inside it).
import json, os, math
import numpy as np
from plyfile import PlyData, PlyElement
D = os.path.join(os.environ.get("PROJECT_ROOT", os.getcwd()), "splat", "world")
man = json.load(open(D + '/manifest.json'))
fills = {n: PlyData.read(f'{D}/{n}_fill.ply')['vertex'].data for n in man}
import sys
OUT = set(filter(None, (sys.argv[1] if len(sys.argv) > 1 else os.environ.get('OUTDOOR', '')).split(',')))  # e.g. p14,p15
LIMIT = 900000; rng = np.random.default_rng(2)
for n, c in man.items():
    pos = np.array(c['pos']); f = np.array(c['fwd']); u = np.array(c['up']); r = np.cross(f, u)
    tv = math.tan(math.radians(c['vfov']) / 2) * 0.97; th = tv * c['aspect'] * 0.97 / 0.97 * 0.97
    parts = []
    for k, v in fills.items():
        if k == n: continue
        if (k in OUT) != (n in OUT): continue  # outdoor spots only borrow from outdoor photos, indoor from indoor
        P = np.stack([v['x'], v['y'], v['z']], 1) - pos
        z = P @ f; x = P @ r; y = P @ u
        inside = ((z > 0.05) & (np.abs(x) < th * z) & (np.abs(y) < tv * z)) | (np.linalg.norm(P, axis=1) < 1.5)
        parts.append(v[~inside])
    allv = np.concatenate(parts)
    if len(allv) > LIMIT: allv = allv[rng.choice(len(allv), LIMIT, replace=False)]
    PlyData([PlyElement.describe(allv, 'vertex')]).write(f'{D}/{n}_spot.ply')
    print(n, len(allv))
print('SPOT_DONE')
