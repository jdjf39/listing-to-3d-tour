# grade.py in.png out.jpg : course post chain (lessons 42-45, 48): gentle S-curve, colour correction by tonal range,
# weak fog-glow bloom, 0.005 lens dispersion, soft vignette (Fac 0.35), tiny sharpen.
import sys, numpy as np, cv2
im = cv2.imread(sys.argv[1], cv2.IMREAD_UNCHANGED).astype(np.float32)
im = im[..., :3] / (65535.0 if im.max() > 255 else 255.0)
h, w = im.shape[:2]
# gentle S-curve (3 inner points), applied on luminance-preserving basis
x = np.array([0, .25, .5, .75, 1.0]); y = np.array([0, .22, .5, .79, 1.0])
im = np.interp(im, x, y).astype(np.float32)
# colour correction: saturation by tonal range (highlights 0.5 -> we keep 0.75 to stay closer to the listing, mid 0.92, shadows 0.95)
L = (0.2126 * im[..., 2] + 0.7152 * im[..., 1] + 0.0722 * im[..., 0])[..., None]
sat = np.where(L > 0.7, 0.78, np.where(L < 0.2, 0.95, 0.92))
im = L + (im - L) * sat
# warm the highlights a touch, cool the shadows a touch (colour balance lift/gain, very small)
im[..., 2] += 0.012 * np.clip(L[..., 0] - 0.5, 0, 1); im[..., 0] += 0.010 * np.clip(0.35 - L[..., 0], 0, 1)
# fog glow: threshold 1.0 equivalent on display-referred -> use > 0.85, blurred, mixed weakly
hi = np.clip(im - 0.85, 0, None); glow = cv2.GaussianBlur(hi, (0, 0), w * 0.012)
im = im + glow * 0.6
# lens dispersion 0.005: scale red out, blue in, around centre
def scale(ch, s):
    M = cv2.getRotationMatrix2D((w / 2, h / 2), 0, s); return cv2.warpAffine(ch, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
im[..., 2] = scale(im[..., 2], 1.0 + 0.0025); im[..., 0] = scale(im[..., 0], 1.0 - 0.0025)
# vignette: ellipse mask, heavy blur, multiply, mix 0.35
yy, xx = np.mgrid[0:h, 0:w]; r = np.sqrt(((xx - w / 2) / (w * 0.53)) ** 2 + ((yy - h / 2) / (h * 0.53)) ** 2)
v = np.clip(1.15 - 0.55 * r ** 2, 0, 1)[..., None]
im = im * (1 - 0.35 + 0.35 * v)
# sharpen (unsharp, small)
bl = cv2.GaussianBlur(im, (0, 0), 1.0); im = im + (im - bl) * 0.35
out = np.clip(im * 255 + 0.5, 0, 255).astype(np.uint8)
cv2.imwrite(sys.argv[2], out, [cv2.IMWRITE_JPEG_QUALITY, 94])
