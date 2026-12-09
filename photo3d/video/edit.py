# Assemble the tour frames into a video with crossfades, room titles and music.
import json, os, subprocess
import argparse
ap = argparse.ArgumentParser(description='frames -> finished tour video')
ap.add_argument('--shots', default='tour_shots.json')
ap.add_argument('--frames', default=os.path.join(os.environ.get('PROJECT_ROOT', os.getcwd()), 'splat', 'rec'))
ap.add_argument('--music', default=None, help='any wav/mp3 you have the rights to; omit for silent')
ap.add_argument('--title', default='Den on Daniels')
ap.add_argument('--subtitle', default='a 3D tour from the listing photos')
ap.add_argument('--out', default='out/photo-3d-tour.mp4')
A = ap.parse_args()
R = A.frames
shots = json.load(open(A.shots))
FPS, XF = 30, 0.7
MUSIC = A.music
FONT = '/System/Library/Fonts/Supplemental/Avenir Next.ttc'
if not os.path.exists(FONT): FONT = os.path.expanduser('~/Library/Fonts/Inter-Variable.ttf')
OUT = A.out; os.makedirs(os.path.dirname(OUT) or '.', exist_ok=True)
args = ['ffmpeg', '-y']
durs = []
for i, s in enumerate(shots):
    d = f'{R}/frames/{i:02d}'; n = len([f for f in os.listdir(d) if f.endswith('.jpg')]); durs.append(n / FPS)
    args += ['-framerate', str(FPS), '-i', f'{d}/%04d.jpg']
if MUSIC: args += ['-i', MUSIC]
f = []
from PIL import Image, ImageDraw, ImageFont
os.makedirs(f'{R}/titles', exist_ok=True)
def font(sz, bold=False):
    for p in ['/System/Library/Fonts/Avenir Next.ttc', '/System/Library/Fonts/HelveticaNeue.ttc']:
        if os.path.exists(p): return ImageFont.truetype(p, sz, index=(5 if bold else 7) if 'Avenir' in p else (1 if bold else 0))
    return ImageFont.truetype(os.path.expanduser('~/Library/Fonts/Inter-Variable.ttf'), sz)
def title_png(path, lines, center):
    im = Image.new('RGBA', (1920, 1080), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if center:
        y = 400
        for txt, sz, b in lines:
            fn = font(sz, b); w = d.textlength(txt, font=fn)
            for o in range(6, 0, -1): d.text(((1920 - w) / 2, y + 2), txt, font=fn, fill=(0, 0, 0, 22))
            d.text(((1920 - w) / 2, y), txt, font=fn, fill=(255, 255, 255, 255)); y += sz + 34
    else:
        # soft bottom gradient + label
        g = Image.new('L', (1, 260)); g.putdata([int(150 * (i / 259) ** 1.6) for i in range(260)])
        im.paste((0, 0, 0, 255), (0, 820, 1920, 1080), g.resize((1920, 260)))
        fn = font(48, True); d.text((84, 960), lines[0][0], font=fn, fill=(255, 255, 255, 255))
    im.save(path)
extra = []
for i, s in enumerate(shots):
    if i == len(shots) - 1: continue
    p = f'{R}/titles/{i:02d}.png'
    if i == 0: title_png(p, [(A.title, 110, True), (A.subtitle, 38, False)], True)
    else: title_png(p, [(s['label'], 48, True)], False)
    extra.append((i, p))
tin = {}
for k, (i, p) in enumerate(extra):
    tin[i] = len(shots) + (1 if MUSIC else 0) + k
for i, s in enumerate(shots):
    dur = durs[i]
    f.append(f'[{i}:v]format=yuv420p,setpts=PTS-STARTPTS[b{i}]')
    if i in tin:
        if i == 0: a0, a1 = 0.6, 3.8
        else: a0, a1 = XF + 0.15, dur - XF - 0.1
        f.append(f'[{tin[i]}:v]format=rgba,trim=duration={dur:.3f},fade=t=in:st={a0}:d=0.6:alpha=1,fade=t=out:st={a1-0.6:.3f}:d=0.6:alpha=1[t{i}]')
        f.append(f'[b{i}][t{i}]overlay=0:0:shortest=1,format=yuv420p[v{i}]')
    else:
        f.append(f'[b{i}]null[v{i}]')
cur, off = 'v0', durs[0] - XF
for i in range(1, len(shots)):
    nxt = f'x{i}'
    f.append(f'[{cur}][v{i}]xfade=transition=fade:duration={XF}:offset={off:.3f}[{nxt}]')
    cur = nxt; off += durs[i] - XF
total = off + XF
f.append(f'[{cur}]fade=t=in:st=0:d=0.8,fade=t=out:st={total-1.2:.3f}:d=1.2[vout]')
mi = len(shots)
if MUSIC: f.append(f'[{mi}:a]atrim=0:{total:.3f},afade=t=in:st=0:d=1.5,afade=t=out:st={total-3:.3f}:d=3,loudnorm=I=-16:TP=-1.5:LRA=11[aout]')
args += ['-filter_complex', ';'.join(f), '-map', '[vout]'] + (['-map', '[aout]'] if MUSIC else []) + [ '-c:v', 'libx264', '-preset', 'slow', '-crf', '18',
         '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', OUT]
for i, p in extra: args[args.index('-filter_complex'):args.index('-filter_complex')] = ['-loop', '1', '-framerate', str(FPS), '-i', p]
print('total', round(total, 2))
subprocess.run(args, check=True)
print('EDIT_DONE', OUT)
