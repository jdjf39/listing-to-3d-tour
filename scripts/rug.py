import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, zoom
rng = np.random.default_rng(7)
W, H = 2160, 1440   # 2.74 m x 1.83 m
def noise(h, w, cells, seed):
    r = np.random.default_rng(seed)
    a = r.random((cells, max(2, int(cells * w / h))))
    z = zoom(a, (h / a.shape[0], w / a.shape[1]), order=3)
    return z[:h, :w]
def sym_tile(n, seed, k=16.0):
    """4-fold mirrored swirly ornament tile -> 0..1 mask"""
    q = noise(n // 2, n // 2, 5, seed) + 0.5 * noise(n // 2, n // 2, 11, seed + 1)
    yy, xx = np.mgrid[0:n // 2, 0:n // 2] / (n / 2)
    q = q + 0.6 * (xx + yy)            # makes petals radiate from the tile centre when mirrored
    t = np.block([[q[::-1, ::-1], q[::-1, :]], [q[:, ::-1], q]])
    m = (np.sin(t * k) > 0.15).astype(float)
    m2 = (np.sin(t * k * 2.3 + 1.0) > 0.75).astype(float)
    return np.clip(m * 0.85 + m2 * 0.5, 0, 1)
B_OUT, B_W = 22, 190           # navy edge, border band
img_mask = np.zeros((H, W))
# field: repeating ornament
T = 360
tile = sym_tile(T, 3)
fy0, fx0 = B_OUT + B_W, B_OUT + B_W
fh, fw = H - 2 * fy0, W - 2 * fx0
reps = np.tile(tile, (fh // T + 2, fw // T + 2))
oy, ox = (reps.shape[0] - fh) // 2, (reps.shape[1] - fw) // 2
field = reps[oy:oy + fh, ox:ox + fw].copy()
# centre medallion
yy, xx = np.mgrid[0:fh, 0:fw]
cx, cy = fw / 2, fh / 2
dx, dy = (xx - cx) / (fw * 0.33), (yy - cy) / (fh * 0.42)
r = np.hypot(dx, dy); th = np.arctan2(dy, dx)
pet = (r - 0.07 * np.cos(8 * th) - 0.025 * np.cos(24 * th)) / 0.72
inside = pet < 1.0
mt = sym_tile(300, 31, 19.0)
mrep = np.tile(mt, (fh // 300 + 2, fw // 300 + 2))[:fh, :fw]
mrep = np.roll(mrep, (int(cy) % 300 - 150, int(cx) % 300 - 150), axis=(0, 1))
field[inside] = 1.0 - 0.8 * mrep[inside]
for rr_, wd in ((1.0, 0.03), (0.9, 0.012), (0.42, 0.02)):
    field[np.abs(pet - rr_) < wd] = 0.0 if rr_ < 1 else 1.0
img_mask[fy0:fy0 + fh, fx0:fx0 + fw] = field
# border: mirrored strip pattern (inverted colours: light ground, blue ornament)
bt = sym_tile(B_W - 30, 9, 13.0)
bm = np.zeros((H, W)); isb = np.zeros((H, W), bool)
def put(y0, x0, h, w):
    rr = np.tile(bt, (h // bt.shape[0] + 2, w // bt.shape[1] + 2))[:h, :w]
    bm[y0:y0 + h, x0:x0 + w] = rr; isb[y0:y0 + h, x0:x0 + w] = True
o = B_OUT + 15; bw = B_W - 30
put(o, o, bw, W - 2 * o); put(H - o - bw, o, bw, W - 2 * o); put(o, o, H - 2 * o, bw); put(o, W - o - bw, H - 2 * o, bw)
navy = np.array([38, 46, 66.]); slate = np.array([74, 86, 110.]); light = np.array([196, 199, 205.]); cream = np.array([214, 213, 210.])
out = np.zeros((H, W, 3))
m = gaussian_filter(img_mask, 1.2)[..., None]
out[:] = slate * (1 - m) + light * m
b = gaussian_filter(bm, 1.2)[..., None]
bcol = cream * (1 - b * 0.8) + slate * (b * 0.8)
out[isb] = bcol[isb]
# thin navy lines: outer edge, between border and field
edge = np.zeros((H, W), bool)
edge[:B_OUT] = edge[-B_OUT:] = True; edge[:, :B_OUT] = edge[:, -B_OUT:] = True
l0 = B_OUT + B_W - 12
for a in (l0, ):
    edge[a:a + 9, a:W - a] = True; edge[H - a - 9:H - a, a:W - a] = True; edge[a:H - a, a:a + 9] = True; edge[a:H - a, W - a - 9:W - a] = True
gl = ~edge & ~isb
gl[fy0:fy0 + fh, fx0:fx0 + fw] = False
out[gl] = cream * 0.93
out[edge] = navy
# distressed fade + woven grain
d = noise(H, W, 9, 21) * 0.6 + noise(H, W, 40, 22) * 0.4
fade = np.clip((d - 0.35) * 3.2, 0, 1)[..., None]
grey = out.mean(axis=2, keepdims=True) * 0.55 + np.array([110, 116, 128.]) * 0.45
out = out * (0.45 + 0.55 * fade) + grey * (0.55 * (1 - fade))
weave = (rng.random((H, W)) - 0.5) * 16
out += weave[..., None]
out = (out - 128) * 1.15 + 128
out *= 0.66
out[:, ::3] *= 0.965
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save('tex/rug.jpg', quality=92)
print('ok')
