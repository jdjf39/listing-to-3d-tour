"""Turn photos into 3D Gaussian splats with Apple SHARP, using the REAL lens of each photo.

    python photo3d/run_sharp.py --in photos --out splat/out2 [--focal focal.json] [--default-f35 16]

Why the lens matters: SHARP guesses 30 mm when a photo has no EXIF (listing photos never do). Real-estate
photos are shot ultra-wide (14-18 mm), so the guess makes every room look stretched and warped.

focal.json maps photo name (no extension) -> focal length in pixels for a 2560 px wide copy of that photo.
Get it from scripts/vp.py or scripts/pose.py (camera solve), or estimate: f_px = 2560 * f_mm / 36.
If a <name>.widen.json sits next to an image (written by photo3d/widen.py), the focal is taken from the
ORIGINAL photo and kept at the same pixel scale, so the wider canvas just sees more of the same room.
"""
import argparse, json, logging, math, os
from pathlib import Path
import torch
from sharp.models import PredictorParams, create_predictor
from sharp.utils import io
from sharp.utils.gaussians import save_ply
from sharp.cli.predict import predict_image, DEFAULT_MODEL_URL

ap = argparse.ArgumentParser()
ap.add_argument('--in', dest='inp', required=True)
ap.add_argument('--out', required=True)
ap.add_argument('--focal', default=None, help='json: name -> f px at 2560 wide')
ap.add_argument('--default-f35', type=float, default=16.0, help='35mm-equivalent focal when a photo is not in focal.json')
ap.add_argument('--only', default=None, help='comma list of names')
ap.add_argument('--device', default='default')
ap.add_argument('--checkpoint', default=None)
a = ap.parse_args()
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(message)s')
FOC = json.load(open(a.focal)) if a.focal else {}
dev = a.device
if dev == 'default': dev = 'cuda' if torch.cuda.is_available() else ('mps' if torch.mps.is_available() else 'cpu')
sd = torch.load(a.checkpoint, weights_only=True) if a.checkpoint else torch.hub.load_state_dict_from_url(DEFAULT_MODEL_URL, progress=True)
model = create_predictor(PredictorParams()); model.load_state_dict(sd); model.eval(); model.to(dev)
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
only = set(a.only.split(',')) if a.only else None
paths = sorted(p for p in Path(a.inp).iterdir() if p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.heic', '.webp'))
for p in paths:
    stem = p.stem.replace('_wide', '')
    if only and stem not in only: continue
    img, _, _ = io.load_rgb(p)
    h, w = img.shape[:2]
    meta_p = p.with_name(stem + '.widen.json')
    if meta_p.exists():
        m = json.load(open(meta_p)); ow = m['orig_w']; scale = m.get('scale', 1.0)
    else:
        ow, scale = w, 1.0
    if stem in FOC: f_px = float(FOC[stem]) * ow / 2560.0 * scale
    else: f_px = ow * a.default_f35 / 36.0 * scale
    logging.info(f'{p.name}: {w}x{h}, f={f_px:.1f}px (hfov of original {2*math.degrees(math.atan(ow*scale/2/f_px)):.1f} deg)')
    g = predict_image(model, img, f_px, torch.device(dev))
    save_ply(g, f_px, (h, w), out / f'{stem}.ply')
print('SHARP_DONE')
