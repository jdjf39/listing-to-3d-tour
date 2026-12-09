"""Solve a listing photo's camera from its metric depth map by fitting room planes.
usage: solvecam.py photo '{"floor":[[x0,y0,x1,y1],...], "wallA":[...], "wallB":[...], "ceil":[...]}'
wallA/wallB are two perpendicular walls. Output JSON: hfov, R (cam->room), cam position in room frame where
origin = floor corner where wallA meets wallB, axes: X along wallA's normal... see below."""
import sys, json, numpy as np
name = sys.argv[1]; regs = json.loads(sys.argv[2])
d = np.load(f'depth/{name}.npy'); H, W = d.shape
cx, cy = W / 2, H / 2
def pts(rects, f):
    out = []
    for x0, y0, x1, y1 in rects:
        ys, xs = np.mgrid[y0:y1:4, x0:x1:4]
        z = d[ys, xs]
        P = np.stack([(xs - cx) / f * z, (ys - cy) / f * z, z], -1).reshape(-1, 3)
        out.append(P)
    return np.concatenate(out)
def plane(P):
    c = P.mean(0); u, s, vt = np.linalg.svd(P - c, full_matrices=False); n = vt[2]
    # robust: refit on inliers
    r = np.abs((P - c) @ n); keep = r < np.percentile(r, 70)
    c = P[keep].mean(0); u, s, vt = np.linalg.svd(P[keep] - c, full_matrices=False); n = vt[2]
    return n / np.linalg.norm(n), c, np.sqrt(s[2] ** 2 / keep.sum())
best = None
for hf in np.arange(60, 115, 0.5):
    f = (W / 2) / np.tan(np.radians(hf / 2))
    pl = {k: plane(pts(v, f)) for k, v in regs.items() if v}
    ks = [k for k in ('floor', 'wallA', 'wallB') if k in pl]
    err = sum(abs(pl[a][0] @ pl[b][0]) for i, a in enumerate(ks) for b in ks[i + 1:])
    if 'ceil' in pl and 'floor' in pl:
        err += 1 - abs(pl['ceil'][0] @ pl['floor'][0])
    if best is None or err < best[0]:
        best = (err, hf, f, pl)
err, hf, f, pl = best
# orient normals to point from plane toward the camera (camera at origin)
def toward(n, c):
    return n if (-c) @ n > 0 else -n
nF = toward(*pl['floor'][:2]); nA = toward(*pl['wallA'][:2]); nB = toward(*pl['wallB'][:2])
# orthonormalise: up = nF, a = nA projected, b = up x a sign-fixed toward nB
up = nF / np.linalg.norm(nF)
a = nA - (nA @ up) * up; a /= np.linalg.norm(a)
b = np.cross(up, a)
if b @ nB < 0: b = -b
# distances from camera to planes
dist = lambda n, c: abs(n @ c)
hcam = dist(*pl['floor'][:2]); dA = dist(*pl['wallA'][:2]); dB = dist(*pl['wallB'][:2])
hc = dist(*pl['ceil'][:2]) + hcam if 'ceil' in pl else None
# room frame: origin at corner on floor; axis a points away from wallA into room, b away from wallB, up
R = np.stack([a, b, up])   # rows: room axes expressed in camera coords -> room = R @ cam
cam_room = np.array([dA, dB, hcam])
print(json.dumps(dict(photo=name, hfov=round(float(hf), 2), ortho_err=round(float(err), 4), cam_room=cam_room.round(3).tolist(),
      ceiling=None if hc is None else round(float(hc), 3), R=R.round(5).tolist(),
      fit_rms={k: round(float(v[2]), 4) for k, v in pl.items()})))
