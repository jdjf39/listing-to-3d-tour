"""Vanishing-point camera solve for vertical-corrected (real-estate) photos.
usage: vp.py photo [mask_rects_json]  -> prints hfov, yaw of each VP, horizon row, and saves overlay."""
import sys, json, numpy as np, cv2, random
name = sys.argv[1]
img = cv2.imread(f'photos/{name}.jpg'); H, W = img.shape[:2]
g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
lsd = cv2.createLineSegmentDetector(cv2.LSD_REFINE_STD)
segs = lsd.detect(g)[0].reshape(-1, 4)
L = np.hypot(segs[:, 2] - segs[:, 0], segs[:, 3] - segs[:, 1])
segs = segs[L > 70]; L = L[L > 70]
ang = np.degrees(np.arctan2(segs[:, 3] - segs[:, 1], segs[:, 2] - segs[:, 0])) % 180
vert = np.abs(ang - 90) < 2.5
hs = segs[~vert]; hl = L[~vert]
lines = np.cross(np.c_[hs[:, :2], np.ones(len(hs))], np.c_[hs[:, 2:], np.ones(len(hs))])
def inl(p, lines, segs, tol=1.0):
    # angle between segment direction and direction from segment midpoint to p
    mid = (segs[:, :2] + segs[:, 2:]) / 2
    d1 = segs[:, 2:] - segs[:, :2]
    d2 = p[:2] / p[2] - mid if abs(p[2]) > 1e-9 else np.tile(p[:2], (len(mid), 1))
    c = np.abs((d1 * d2).sum(1)) / (np.linalg.norm(d1, axis=1) * np.linalg.norm(d2, axis=1) + 1e-9)
    return np.degrees(np.arccos(np.clip(c, -1, 1))) < tol
rng = random.Random(1)
def ransac(lines, segs, w, ycon=None):
    best = (0, None, None)
    n = len(lines)
    for _ in range(4000):
        i, j = rng.sample(range(n), 2)
        p = np.cross(lines[i], lines[j])
        if abs(p[2]) < 1e-12: continue
        if ycon is not None and abs(p[1] / p[2] - ycon) > 25: continue
        if ycon is None and abs(p[1] / p[2] - H / 2) > 200: continue
        m = inl(p, lines, segs)
        sc = w[m].sum()
        if sc > best[0]: best = (sc, p, m)
    sc, p, m = best
    # refine: least squares intersection of inlier lines
    A = lines[m][:, :2]; b = -lines[m][:, 2]
    nrm = np.linalg.norm(A, axis=1, keepdims=True); A = A / nrm; b = b / nrm[:, 0]
    q = np.linalg.lstsq(A, b, rcond=None)[0]
    return np.array([q[0], q[1], 1.0]), m
v1, m1 = ransac(lines, hs, hl)
rest = ~m1
v2, m2r = ransac(lines[rest], hs[rest], hl[rest], ycon=v1[1])
cx, cy_img = W / 2, H / 2
# real-estate photos: verticals parallel -> principal point lies on the horizon (lens shift)
yh = (v1[1] + v2[1]) / 2
f2 = -((v1[0] - cx) * (v2[0] - cx))
f = np.sqrt(f2) if f2 > 0 else float('nan')
hfov = 2 * np.degrees(np.arctan(W / 2 / f))
out = dict(photo=name, hfov=round(float(hfov), 2), f_px=round(float(f), 1), horizon_y=round(float(yh), 1),
           vp1=[round(float(v1[0]), 1), round(float(v1[1]), 1)], vp2=[round(float(v2[0]), 1), round(float(v2[1]), 1)],
           n1=int(m1.sum()), n2=int(m2r.sum()), n_vert=int(vert.sum()), vp_y_diff=round(float(v1[1] - v2[1]), 1))
print(json.dumps(out))
ov = img.copy()
for s, c in [(hs[m1], (0, 0, 255)), (hs[rest][m2r], (255, 0, 0)), (segs[vert], (0, 255, 0))]:
    for x0, y0, x1, y1 in s.astype(int):
        cv2.line(ov, (x0, y0), (x1, y1), c, 3)
cv2.line(ov, (0, int(yh)), (W, int(yh)), (0, 255, 255), 2)
cv2.imwrite(f'check/vp_{name}.jpg', cv2.resize(ov, (W // 2, H // 2)))
