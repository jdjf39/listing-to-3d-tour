"""Make the colour-matched textures the Blender scenes and the Unreal export load from out/unreal/tex/.

    python scripts/make_textures.py        (after scripts/fetch_polyhaven.py)

Poly Haven gives realistic detail; we keep the detail and shift the average colour to the colour sampled from the
listing photos (eyedropper the floor, deck boards, oak shelves, sofa leather in the photos and put the hex here).
Also writes the golden-hour sky panorama (+ where the sun is in it) and a chunky-knit height map for the bed throw.
"""
import json, os, urllib.request
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter
Image.MAX_IMAGE_PIXELS = None
T = 'ph/tex/'; O = 'out/unreal/tex/'; os.makedirs(O, exist_ok=True)

# colour sampled from the photos: (source detail map, output, target hex, contrast, grey first?)
MATCH = [
    ('laminate_floor_02_diff.jpg', 'floor_col.jpg', '#6e4f33', 1.2, False),   # Unreal floor
    ('laminate_floor_02_diff.jpg', 'floor_col2.jpg', '#8c6947', 1.1, False),  # Blender floor
    ('laminate_floor_02_diff.jpg', 'oak_col.jpg', '#b89464', 0.6, False),     # shelves, TV console
    ('wood_floor_deck_diff.jpg', 'deck_col.jpg', '#bca57c', 0.9, True),       # new pressure-treated deck
    ('brown_leather_diff.jpg', 'leather_col.jpg', '#8a5837', 0.8, False),     # sofa
]
def hexrgb(h): h = h.lstrip('#'); return np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)], float)
for src, dst, target, contrast, gray in MATCH:
    a = np.asarray(Image.open(T + src).convert('RGB'), float)
    if gray:
        L = a.mean(axis=2, keepdims=True); out = ((L / L.mean() - 1) * contrast + 1) * hexrgb(target)
    else:
        m = a.reshape(-1, 3).mean(0); out = ((a / m - 1) * contrast + 1) * hexrgb(target)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(O + dst, quality=92); print(dst)

# sky: Poly Haven "sunny_vondelpark" tonemapped panorama (CC0), and the sun's position in it
sky_src = T + 'sunny_vondelpark_tm.jpg'
if not os.path.exists(sky_src):
    url = 'https://dl.polyhaven.org/file/ph-assets/HDRIs/extra/Tonemapped%20JPG/sunny_vondelpark.jpg'
    with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': 'listing-to-3d-tour/1.0'})) as r, open(sky_src, 'wb') as f: f.write(r.read())
im = Image.open(sky_src).convert('RGB')
g = gaussian_filter(np.asarray(im.resize((1024, 512)), float).sum(2), 6); y, x = np.unravel_index(g.argmax(), g.shape)
u, v = x / 1024, y / 512
im.resize((8192, 4096)).save(O + 'sky.jpg', quality=90)
json.dump({'u': u, 'v': v, 'elev': (0.5 - v) * 180}, open(O + 'sun.json', 'w')); print('sky.jpg, sun.json')

# chunky knit height map: interlocking V stitches in rows (hand-knit chenille throw)
S, n = 1024, 8
yy, xx = np.mgrid[0:S, 0:S] / S * n; fx = xx % 1.0; fy = yy % 1.0
def lobe(cx, ang):
    dx = fx - cx; dy = fy - 0.5; c, s = np.cos(ang), np.sin(ang)
    uu = dx * c + dy * s; vv = -dx * s + dy * c
    return np.clip(1 - ((uu / 0.2) ** 2 + (vv / 0.42) ** 2), 0, 1) ** 0.6
h = np.maximum(lobe(0.3, 0.45), lobe(0.7, -0.45)); h = h * 0.9 + 0.1 * np.random.default_rng(3).random((S, S))
Image.fromarray((np.clip(h, 0, 1) * 65535).astype(np.uint16)).save(O + 'knit_height.png'); print('knit_height.png')
print('TEXTURES_DONE')
