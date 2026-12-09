"""Widen a photo before turning it into 3D (outpainting), so the tour has room to look around.

The idea: a single photo only covers what the lens saw. Make a WIDER, realistic version of the photo (AI fills the
border), build the 3D scene from the wide version, then frame the viewer back to the ORIGINAL shot. Now when you
drag or the camera drifts, the edges are filled with believable room instead of black.

Rules that keep it correct:
  * Pad evenly on all sides (the lens centre must stay in the centre).
  * Never touch the original pixels: they are pasted back on top after the fill.
  * Keep the pixel scale: the original photo stays 1:1 inside the wide canvas, so its focal length is unchanged
    (photo3d/run_sharp.py reads the .widen.json written here and does the maths).

Usage
  python photo3d/widen.py prep   photos/p01.jpg wide/ --ratio 1.4     # canvas + mask for ANY outpaint tool
  python photo3d/widen.py finish photos/p01.jpg wide/p01_filled.png wide/   # paste original back, write meta
  python photo3d/widen.py auto   photos/p01.jpg wide/ --ratio 1.4 --backend sdxl   # free, local, Apple GPU / CUDA
  python photo3d/widen.py auto   photos/p01.jpg wide/ --ratio 1.4 --backend cv2    # instant test fill (blurry)

Backends
  prep/finish : use any outpaint tool you like on wide/<name>_canvas.png with wide/<name>_mask.png
                (white = fill). Photoshop Generative Expand, Krea, Higgsfield, Clipdrop, Firefly, ComfyUI...
                Save the result as wide/<name>_filled.png (same size as the canvas), then run `finish`.
  sdxl        : free and local: diffusers + "diffusers/stable-diffusion-xl-1.0-inpainting-0.1" (~7 GB download).
  cv2         : OpenCV inpaint, no download. Good only for testing the pipeline.
"""
import argparse, json, os, sys
import numpy as np
from PIL import Image, ImageFilter

PROMPT = ('photo of the same room continuing naturally, same walls, same floor, same ceiling, same lighting, '
          'real estate photography, sharp, realistic, high detail')
NEG = 'people, text, watermark, distorted, blurry, extra furniture floating, cartoon'

def geometry(w, h, ratio):
    W = int(round(w * ratio / 16) * 16); H = int(round(h * ratio / 16) * 16)
    pl = (W - w) // 2; pt = (H - h) // 2
    return W, H, pl, pt

def prep(src, outdir, ratio):
    im = Image.open(src).convert('RGB'); w, h = im.size
    W, H, pl, pt = geometry(w, h, ratio)
    # pre-fill the border with a stretched, blurred copy so any tool starts from the right colours
    base = im.resize((W, H), Image.BICUBIC).filter(ImageFilter.GaussianBlur(40))
    base.paste(im, (pl, pt))
    mask = Image.new('L', (W, H), 255); mask.paste(0, (pl + 8, pt + 8, pl + w - 8, pt + h - 8))
    stem = os.path.splitext(os.path.basename(src))[0]
    os.makedirs(outdir, exist_ok=True)
    base.save(f'{outdir}/{stem}_canvas.png'); mask.save(f'{outdir}/{stem}_mask.png')
    meta = {'orig_w': w, 'orig_h': h, 'W': W, 'H': H, 'pad_l': pl, 'pad_t': pt, 'ratio': ratio, 'scale': 1.0}
    json.dump(meta, open(f'{outdir}/{stem}.widen.json', 'w'), indent=1)
    print('canvas', f'{outdir}/{stem}_canvas.png', 'mask', f'{outdir}/{stem}_mask.png')
    return base, mask, meta, stem

def finish(src, filled, outdir):
    stem = os.path.splitext(os.path.basename(src))[0]
    meta = json.load(open(f'{outdir}/{stem}.widen.json'))
    im = Image.open(src).convert('RGB'); fill = Image.open(filled).convert('RGB')
    if fill.size != (meta['W'], meta['H']): fill = fill.resize((meta['W'], meta['H']), Image.LANCZOS)
    # paste the untouched original back with a soft 24 px feather so the seam disappears
    w, h = im.size; f = 24
    a = np.ones((h, w), np.float32)
    ramp = np.linspace(0, 1, f, dtype=np.float32)
    a[:f, :] *= ramp[:, None]; a[-f:, :] *= ramp[::-1, None]; a[:, :f] *= ramp[None, :]; a[:, -f:] *= ramp[None, ::-1]
    big = np.asarray(fill, np.float32).copy(); x, y = meta['pad_l'], meta['pad_t']
    region = big[y:y + h, x:x + w]
    big[y:y + h, x:x + w] = region * (1 - a[..., None]) + np.asarray(im, np.float32) * a[..., None]
    out = f'{outdir}/{stem}_wide.jpg'
    Image.fromarray(big.clip(0, 255).astype(np.uint8)).save(out, quality=95)
    print('WIDE', out); return out

def fill_cv2(canvas, mask):
    import cv2
    c = cv2.cvtColor(np.asarray(canvas), cv2.COLOR_RGB2BGR); m = np.asarray(mask)
    s = 0.25; small = cv2.resize(c, None, fx=s, fy=s); ms = cv2.resize(m, None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST)
    r = cv2.inpaint(small, ms, 6, cv2.INPAINT_TELEA)
    r = cv2.resize(r, (c.shape[1], c.shape[0]), interpolation=cv2.INTER_CUBIC)
    return Image.fromarray(cv2.cvtColor(r, cv2.COLOR_BGR2RGB))

def fill_sdxl(canvas, mask, prompt):
    import torch
    from diffusers import AutoPipelineForInpainting
    dev = 'cuda' if torch.cuda.is_available() else ('mps' if torch.backends.mps.is_available() else 'cpu')
    pipe = AutoPipelineForInpainting.from_pretrained('diffusers/stable-diffusion-xl-1.0-inpainting-0.1',
                                                     torch_dtype=torch.float16 if dev != 'cpu' else torch.float32).to(dev)
    W, H = canvas.size; k = 1024 / max(W, H); w8, h8 = int(W * k) // 8 * 8, int(H * k) // 8 * 8
    small = canvas.resize((w8, h8), Image.LANCZOS); ms = mask.resize((w8, h8), Image.NEAREST)
    r = pipe(prompt=prompt, negative_prompt=NEG, image=small, mask_image=ms, strength=0.99, guidance_scale=7.0,
             num_inference_steps=30).images[0]
    return r.resize((W, H), Image.LANCZOS)   # the border is generated at low res; the real photo is pasted back sharp

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('cmd', choices=['prep', 'finish', 'auto'])
    ap.add_argument('src'); ap.add_argument('a2'); ap.add_argument('a3', nargs='?')
    ap.add_argument('--ratio', type=float, default=1.4)
    ap.add_argument('--backend', default='cv2', choices=['cv2', 'sdxl'])
    ap.add_argument('--prompt', default=PROMPT)
    a = ap.parse_args()
    if a.cmd == 'prep': prep(a.src, a.a2, a.ratio)
    elif a.cmd == 'finish': finish(a.src, a.a2, a.a3)
    else:
        canvas, mask, meta, stem = prep(a.src, a.a2, a.ratio)
        filled = fill_cv2(canvas, mask) if a.backend == 'cv2' else fill_sdxl(canvas, mask, a.prompt)
        fp = f'{a.a2}/{stem}_filled.png'; filled.save(fp); finish(a.src, fp, a.a2)
