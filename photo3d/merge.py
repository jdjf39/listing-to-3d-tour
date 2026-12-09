# Place SHARP splats of calibrated listing photos into the shared house frame.
# usage: python merge.py  (reads out2/*.ply, cams_all.json, renders/depth/*.png) -> world/<n>.ply + world/manifest.json
import json, math, os, sys
import numpy as np
from plyfile import PlyData, PlyElement
from PIL import Image
from scipy.spatial.transform import Rotation as Rot

ROOT = os.environ.get('PROJECT_ROOT', os.getcwd())
SRC = ROOT + '/splat/out2'; DST = ROOT + '/splat/world'; os.makedirs(DST, exist_ok=True)
cams = json.load(open(ROOT + '/cams_all.json'))
KEEP = int(os.environ.get('KEEP', 450000))
rng = np.random.default_rng(1)

def cam_params(c, W, H):
    if 'R' in c: return np.array(c['R']), c['f'], c['cx'], c['cy']
    a = math.radians(c['psi'] - 90)
    Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])
    return Rz @ Rx, c['f'], W / 2, c['yh']

man = {}
for n, c in cams.items():
    p = f'{SRC}/{n}.ply'
    if not os.path.exists(p): print('skip', n); continue
    W, H = c.get('W', 2560), c.get('H', 1707)
    R, f, cx, cy = cam_params(c, W, H)
    v = PlyData.read(p)['vertex'].data
    xyz = np.stack([v['x'], v['y'], v['z']], 1).astype(np.float64)
    # SHARP intrinsics (centre principal point); our f override equals c['f']
    z = xyz[:, 2]; ok = z > 0.05
    u = f * xyz[:, 0] / np.maximum(z, 1e-6) + W / 2; vv = f * xyz[:, 1] / np.maximum(z, 1e-6) + H / 2
    # house planar depth render (value = depth*0.01, 16-bit raw)
    dimg = np.asarray(Image.open(f'{ROOT}/renders/depth/{n}.png')).astype(np.float64) / 65535 / 0.01
    dh, dw = dimg.shape; sx = dw / W
    # depth render uses the solved principal point (cx,cy); SHARP used centre -> shift
    ui = np.clip(((u - W / 2 + cx) * sx).astype(int), 0, dw - 1); vi = np.clip(((vv - H / 2 + cy) * sx).astype(int), 0, dh - 1)
    inside = ok & (u > 0) & (u < W) & (vv > 0) & (vv < H)
    dh_s = dimg[vi, ui]
    m = inside & (dh_s > 0.4) & (dh_s < 30)
    ratio = dh_s[m] / z[m]
    s = float(np.median(ratio)) if m.sum() > 1000 else 1.0; print(n, 'scale', round(s, 3), 'n', m.sum())
    # filter: opacity, absurd distance
    op = 1 / (1 + np.exp(-v['opacity']))
    keep = ok & (op > 0.02)
    idx = np.nonzero(keep)[0]
    if len(idx) > KEEP:
        w = op[idx]; idx = rng.choice(idx, KEEP, replace=False, p=w / w.sum())
    sub = v[idx]
    P = xyz[idx] * s
    M = R @ np.diag([1, -1, -1])           # OpenCV cam -> Blender cam -> world
    Pw = P @ M.T + np.array(c['pos'])
    q = np.stack([sub['rot_1'], sub['rot_2'], sub['rot_3'], sub['rot_0']], 1)  # xyzw
    qn = q / np.linalg.norm(q, axis=1, keepdims=True)
    Rw = Rot.from_matrix(M) * Rot.from_quat(qn)
    qw = Rw.as_quat()  # xyzw
    out = np.empty(len(idx), dtype=[(k, 'f4') for k in ('x', 'y', 'z', 'f_dc_0', 'f_dc_1', 'f_dc_2', 'opacity', 'scale_0', 'scale_1', 'scale_2', 'rot_0', 'rot_1', 'rot_2', 'rot_3')])
    out['x'], out['y'], out['z'] = Pw[:, 0], Pw[:, 1], Pw[:, 2]
    for k in ('f_dc_0', 'f_dc_1', 'f_dc_2', 'opacity'): out[k] = sub[k]
    for k in ('scale_0', 'scale_1', 'scale_2'): out[k] = sub[k] + math.log(s)
    out['rot_0'], out['rot_1'], out['rot_2'], out['rot_3'] = qw[:, 3], qw[:, 0], qw[:, 1], qw[:, 2]
    PlyData([PlyElement.describe(out, 'vertex')]).write(f'{DST}/{n}.ply')
    # filler version: only splats that sit on the real house surface, away from photo edges
    zi = z[idx] * s; dhi = dh_s[idx]; ui_ = u[idx]; vi_ = vv[idx]
    good = (zi < 40) & (dhi > 0.4) & (np.abs(zi - dhi) < 0.12 * dhi + 0.05) & (ui_ > 0.04 * W) & (ui_ < 0.96 * W) & (vi_ > 0.04 * H) & (vi_ < 0.96 * H)
    good &= (np.max(np.stack([sub['scale_0'], sub['scale_1'], sub['scale_2']], 1), 1) + math.log(s) < math.log(0.06))
    PlyData([PlyElement.describe(out[good], 'vertex')]).write(f'{DST}/{n}_fill.ply')
    print('  fill', int(good.sum()))
    # camera for the viewer: world position, forward and up (z-up world), vertical fov
    fwd = M @ np.array([0, 0, 1.0]); up = M @ np.array([0, -1.0, 0])
    man[n] = {'pos': list(map(float, c['pos'])), 'fwd': list(map(float, fwd)), 'up': list(map(float, up)),
              'vfov': math.degrees(2 * math.atan(H / 2 / f)), 'aspect': W / H, 'scale': s}
json.dump(man, open(DST + '/manifest.json', 'w'), indent=1)
print('MERGE_DONE', list(man))
