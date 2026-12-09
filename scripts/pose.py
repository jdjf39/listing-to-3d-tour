# pose.py cams_in.json cams_out.json X1,X2,...   solve full camera pose + focal for new listing photos
import cv2, json, sys, numpy as np
from scipy.optimize import least_squares
W, H = 2560, 1707
cams = json.load(open(sys.argv[1])); outp = sys.argv[2]; targets = sys.argv[3].split(',')
sift = cv2.SIFT_create(nfeatures=12000, contrastThreshold=0.02)
def load(n):
    im = cv2.imread(f'photos/{n}.jpg', cv2.IMREAD_GRAYSCALE)
    h, w = im.shape; s = 1600 / w
    sm = cv2.resize(im, (1600, round(h * s)), interpolation=cv2.INTER_AREA)
    kp, de = sift.detectAndCompute(sm, None)
    pts = np.array([k.pt for k in kp], np.float64) / s   # native full-res pixels
    return pts, de, (w, h)
def Rpos(c):
    if 'R' in c: return np.array(c['R']), np.array(c['pos']), c['f'], c['cx'], c['cy']
    psi = np.radians(c['psi'] - 90)
    Rz = np.array([[np.cos(psi), -np.sin(psi), 0], [np.sin(psi), np.cos(psi), 0], [0, 0, 1]])
    Rx = np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]])
    return Rz @ Rx, np.array(c['pos']), c['f'], W / 2, c['yh']
feat = {}
def F(n):
    if n not in feat: feat[n] = load(n)
    return feat[n]
bf = cv2.BFMatcher(cv2.NORM_L2)
def matches(a, b):
    pa, da, _ = F(a); pb, db, _ = F(b)
    m1 = bf.knnMatch(da, db, k=2); m2 = bf.knnMatch(db, da, k=2)
    good = {}
    for m in m1:
        if len(m) == 2 and m[0].distance < 0.78 * m[1].distance: good[m[0].queryIdx] = m[0].trainIdx
    back = {}
    for m in m2:
        if len(m) == 2 and m[0].distance < 0.78 * m[1].distance: back[m[0].queryIdx] = m[0].trainIdx
    pairs = [(i, j) for i, j in good.items() if back.get(j) == i]
    if not pairs: return np.zeros((0, 2)), np.zeros((0, 2))
    ii, jj = zip(*pairs)
    return pa[list(ii)], pb[list(jj)]
def lift(n, px):
    R, pos, f, cx, cy = Rpos(cams[n])
    D = cv2.imread(f'renders/depth/{n}.png', cv2.IMREAD_UNCHANGED).astype(np.float64) / 65535 * 100
    cw, ch = cams[n].get('W', W), cams[n].get('H', H)
    sx = D.shape[1] / cw; sy = D.shape[0] / ch
    u = np.clip((px[:, 0] * sx).astype(int), 0, D.shape[1] - 1); v = np.clip((px[:, 1] * sy).astype(int), 0, D.shape[0] - 1)
    # reject depth edges (big local depth variation)
    d = D[v, u]
    lo = cv2.erode(D, np.ones((5, 5)))[v, u]; hi = cv2.dilate(D, np.ones((5, 5)))[v, u]
    ok = (d > 0.3) & (d < 60) & ((hi - lo) < 0.06 * d)
    xb = (px[:, 0] - cx) / f * d; yb = (cy - px[:, 1]) / f * d; zb = -d
    Xw = (R @ np.stack([xb, yb, zb])).T + pos
    return Xw, ok
Dm = np.diag([1.0, -1.0, -1.0])
def solve(n, refs):
    P2, P3 = [], []
    for a in refs:
        pa, px = matches(a, n)
        if len(pa) < 12: continue
        X, ok = lift(a, pa)
        P3.append(X[ok]); P2.append(px[ok])
    if not P2: return None
    P2 = np.concatenate(P2); P3 = np.concatenate(P3)
    if len(P2) < 25: return None
    best = None
    w, h = F(n)[2]
    for f in np.arange(900, 3000, 50) * (max(w, h) / 2560):
        K = np.array([[f, 0, w / 2], [0, f, h / 2], [0, 0, 1]])
        okk, rv, tv, inl = cv2.solvePnPRansac(P3, P2, K, None, reprojectionError=14, iterationsCount=3000, confidence=0.999, flags=cv2.SOLVEPNP_SQPNP)
        if okk and inl is not None and (best is None or len(inl) > best[0]): best = (len(inl), f, rv, tv, inl.ravel())
    if best is None: return None
    ninl, f, rv, tv, inl = best
    p2, p3 = P2[inl], P3[inl]
    def res(x):
        K = np.array([[x[6], 0, w / 2], [0, x[6], h / 2], [0, 0, 1]])
        pr, _ = cv2.projectPoints(p3, x[:3], x[3:6], K, None)
        return (pr.reshape(-1, 2) - p2).ravel()
    sol = least_squares(res, np.concatenate([rv.ravel(), tv.ravel(), [f]]), loss='huber', f_scale=6)
    rv, tv, f = sol.x[:3], sol.x[3:6], sol.x[6]
    rms = float(np.sqrt(np.median(res(sol.x).reshape(-1, 2) ** 2 * 2)))
    Rcv, _ = cv2.Rodrigues(rv)
    Rb = Rcv.T @ Dm; pos = -Rcv.T @ tv
    return {'pos': pos.tolist(), 'R': Rb.tolist(), 'f': float(f), 'cx': w / 2, 'cy': h / 2, 'W': w, 'H': h, 'inliers': int(ninl), 'total': int(len(P2)), 'medpx': rms}
solved = list(cams.keys())
out = dict(cams); todo = list(targets)
for rnd in range(3):
    newly = []
    for n in list(todo):
        r = solve(n, solved)
        if r is None or r['inliers'] < 30: print(rnd, n, 'skip', None if r is None else r['inliers']); continue
        out[n] = r; cams[n] = r; newly.append(n); todo.remove(n)
        fwd = np.array(r['R']) @ np.array([0, 0, -1.0])
        print(rnd, n, 'inl %d/%d  med %.1fpx  f %.0f  pos %s  yaw %.0f pitch %.0f' % (r['inliers'], r['total'], r['medpx'], r['f'], np.round(r['pos'], 2), np.degrees(np.arctan2(fwd[1], fwd[0])), np.degrees(np.arcsin(fwd[2]))))
    json.dump(out, open(outp, 'w'), indent=1)
    if not newly: break
    import subprocess
    subprocess.run(['blender', '-b', 'house.blend', '-P', 'scenes/depthmaps.py', '--', outp.split('/')[-1], ','.join(newly)], capture_output=True)
    solved += newly
print('unsolved', todo)
