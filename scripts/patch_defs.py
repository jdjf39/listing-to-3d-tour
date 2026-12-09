# merge.py target.py patch.py : replace/append top-level defs from patch into target
import sys, re
t, p = sys.argv[1], sys.argv[2]
src = open(t).read(); pat = open(p).read()
def split(s):
    idx = [m.start() for m in re.finditer(r'^def (\w+)\(', s, re.M)]
    out = []
    for i, a in enumerate(idx):
        b = idx[i + 1] if i + 1 < len(idx) else len(s)
        blk = s[a:b]
        # stop a block at a top-level comment banner or other top-level statement
        nl = blk.index('\n') + 1
        m = re.search(r'^(?![ \t\n]|def )', blk[nl:], re.M)
        if m: blk = blk[:m.start() + nl]
        out.append((re.match(r'def (\w+)', blk).group(1), a, a + len(blk), blk))
    return out
for name, _, _, blk in split(pat):
    cur = {n: (a, b) for n, a, b, _ in split(src)}
    blk = blk.rstrip() + '\n\n\n'
    if name in cur:
        a, b = cur[name]; src = src[:a] + blk + src[b:]; print('replaced', name)
    else:
        k = src.index('def build(') if 'def build(' in src else len(src)
        src = src[:k] + blk + src[k:]; print('added', name)
open(t, 'w').write(src)
