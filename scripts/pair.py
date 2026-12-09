# pair.py name -> scratch side-by-side (render | photo)
import sys
from PIL import Image
import os; S = os.environ.get('OUT_DIR', 'check')
for n in sys.argv[1:]:
    a = Image.open(f'renders/test/m_{n}.png').convert('RGB'); b = Image.open(f'photos/{n}.jpg').convert('RGB')
    w = 980; h = round(w * a.height / a.width)
    c = Image.new('RGB', (w * 2 + 8, h), 'white'); c.paste(a.resize((w, h)), (0, 0)); c.paste(b.resize((w, h)), (w + 8, 0))
    c.save(f'{S}/pair_{n}.jpg', quality=88)
