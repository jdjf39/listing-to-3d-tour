# Sharp accent-shot edit straight from the full-resolution listing photos: push-ins, pans, tilts, snap punch-ins. No 3D, no blur.
import cv2, numpy as np, subprocess, sys
FPS = 30; OW, OH = 1920, 1080
# (photo, (cx,cy,w) start, (cx,cy,w) end, seconds, ease)   w = crop width as a fraction of photo width
S = [
 ('p23', (.50,.50,1.0), (.60,.44,.74), 2.4, 'smooth'),
 ('p21', (.42,.50,.80), (.58,.50,.80), 1.7, 'smooth'),
 ('p22', (.50,.50,.95), (.46,.52,.72), 1.5, 'snap'),
 ('p03', (.38,.50,.76), (.62,.50,.76), 1.8, 'smooth'),
 ('p15', (.50,.50,1.0), (.56,.52,.76), 1.7, 'smooth'),
 ('p14', (.62,.50,.70), (.50,.50,1.0), 1.7, 'smooth'),
 ('p27', (.50,.45,1.0), (.50,.42,.66), 1.3, 'snap'),
 ('p09', (.40,.50,.80), (.60,.50,.80), 2.0, 'smooth'),
 ('p02', (.50,.50,1.0), (.38,.60,.70), 1.9, 'punch'),
 ('p10', (.50,.36,1.0), (.50,.68,1.0), 2.0, 'smooth'),
 ('p05', (.38,.50,.80), (.62,.50,.80), 1.8, 'smooth'),
 ('p26', (.34,.55,.74), (.66,.55,.74), 1.5, 'smooth'),
 ('p11', (.50,.50,1.0), (.50,.52,.74), 1.8, 'punch'),
 ('p04', (.50,.58,.80), (.50,.42,.80), 1.5, 'smooth'),
 ('p12', (.40,.50,.80), (.60,.50,.80), 1.4, 'smooth'),
 ('p13', (.50,.50,1.0), (.40,.50,.74), 1.4, 'snap'),
 ('p24', (.50,.26,1.0), (.50,.68,1.0), 1.7, 'smooth'),
 ('p25', (.50,.70,1.0), (.50,.32,1.0), 1.7, 'smooth'),
 ('p01', (.50,.50,1.0), (.42,.56,.72), 2.3, 'punch'),
 ('p16', (.50,.50,.72), (.50,.50,1.0), 1.6, 'smooth'),
 ('p18', (.50,.44,1.0), (.50,.70,1.0), 1.7, 'smooth'),
 ('p06', (.40,.50,.80), (.60,.50,.80), 1.7, 'smooth'),
 ('p17', (.50,.50,1.0), (.40,.55,.78), 1.4, 'snap'),
 ('p07', (.60,.50,.80), (.40,.50,.80), 1.5, 'smooth'),
 ('p20', (.50,.74,1.0), (.50,.50,1.0), 1.5, 'smooth'),
 ('p08', (.50,.50,1.0), (.52,.50,.76), 1.4, 'smooth'),
 ('p19', (.50,.56,1.0), (.50,.70,.72), 1.3, 'snap'),
 ('p23', (.60,.44,.74), (.50,.50,1.0), 2.4, 'smooth'),
]
def ease(t, kind):
    if kind == 'smooth': return t * t * (3 - 2 * t) * 0.7 + t * 0.3
    if kind == 'snap': return 1 - (1 - t) ** 3.2                      # fast in, settles
    if kind == 'punch':                                               # slow drift, then a quick punch-in, then settle
        if t < 0.55: return 0.22 * (t / 0.55)
        u = (t - 0.55) / 0.45; return 0.22 + 0.78 * (1 - (1 - u) ** 3.5)
    return t
out = sys.argv[1]
ff = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'bgr24', '-s', f'{OW}x{OH}', '-r', str(FPS), '-i', '-',
                       '-an', '-c:v', 'libx264', '-crf', '14', '-preset', 'slow', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
total = sum(int(round(s[3] * FPS)) for s in S); gi = 0
for (name, a, b, dur, kind) in S:
    im = cv2.imread(f'photos/{name}.jpg'); H, W = im.shape[:2]
    n = int(round(dur * FPS))
    def clamp(cx, cy, w):
        w = min(w, 1.0, H * 16 / 9 / W); cw = w * W; ch = cw * 9 / 16
        x = min(max(cx * W, cw / 2), W - cw / 2); y = min(max(cy * H, ch / 2), H - ch / 2)
        return x, y, cw
    xa, ya, wa = clamp(*a); xb, yb, wb = clamp(*b)
    for i in range(n):
        t = ease(i / (n - 1), kind)
        cw = wa * (wb / wa) ** t                                       # zoom in log space = constant-feel zoom
        x = xa + (xb - xa) * t; y = ya + (yb - ya) * t; ch = cw * 9 / 16
        x = min(max(x, cw / 2), W - cw / 2); y = min(max(y, ch / 2), H - ch / 2)
        s = OW / cw
        M = np.array([[s, 0, OW / 2 - x * s], [0, s, OH / 2 - y * s]])
        fr = cv2.warpAffine(im, M, (OW, OH), flags=cv2.INTER_AREA if s < 0.999 else cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)
        if s < 0.999:   # anti-aliased downscale: resample the crop with area filter instead
            x0, y0 = x - cw / 2, y - ch / 2
            big = cv2.warpAffine(im, np.array([[1, 0, -x0], [0, 1, -y0]]), (int(round(cw)), int(round(ch))), flags=cv2.INTER_LINEAR)
            fr = cv2.resize(big, (OW, OH), interpolation=cv2.INTER_AREA)
        k = 1.0
        if gi < 12: k = gi / 12
        if gi > total - 15: k = max(0.0, (total - 1 - gi) / 14)
        if k < 1: fr = (fr.astype(np.float32) * k).astype(np.uint8)
        ff.stdin.write(fr.tobytes()); gi += 1
ff.stdin.close(); ff.wait(); print('frames', gi, 'secs', gi / FPS)
