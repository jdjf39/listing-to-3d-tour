"""Download the free (CC0) Poly Haven textures, HDRI and models the Blender scenes use into ph/.

    python scripts/fetch_polyhaven.py [--res 2k]

Writes ph/tex/<id>_diff.jpg, _nor.jpg, _rough.jpg + ph/tex/info.json (real-world size in mm),
ph/tex/spruit_sunrise_4k.hdr and ph/models/<id>/<id>.gltf (+ .bin, textures/).
Everything on polyhaven.com is CC0: free for any use, no credit needed.
"""
import argparse, json, os, urllib.request

TEXTURES = ['laminate_floor_02', 'wood_floor_deck', 'brown_leather', 'wool_boucle', 'knitted_fleece',
            'velour_velvet', 'terry_cloth', 'fabric_pattern_07', 'painted_plaster_wall']
HDRI = 'spruit_sunrise'
MODELS = ['calathea_orbifolia_01', 'ceramic_vase_01', 'island_tree_01', 'island_tree_02', 'jacaranda_tree',
          'modern_wooden_cabinet', 'ornate_mirror_01', 'potted_plant_01', 'potted_plant_02', 'potted_plant_04',
          'throw_pillows_01', 'tree_small_02']
UA = {'User-Agent': 'listing-to-3d-tour/1.0'}

def get_json(u): return json.load(urllib.request.urlopen(urllib.request.Request(u, headers=UA)))
def dl(u, p):
    if os.path.exists(p): return
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with urllib.request.urlopen(urllib.request.Request(u, headers=UA)) as r, open(p, 'wb') as f: f.write(r.read())
    print('  ', os.path.relpath(p))

ap = argparse.ArgumentParser(); ap.add_argument('--res', default='2k'); ap.add_argument('--out', default='ph')
a = ap.parse_args(); T = f'{a.out}/tex'; os.makedirs(T, exist_ok=True)
info = {}
for t in TEXTURES:
    print(t); fl = get_json(f'https://api.polyhaven.com/files/{t}'); meta = get_json(f'https://api.polyhaven.com/info/{t}')
    for key, suf in (('Diffuse', 'diff'), ('nor_gl', 'nor'), ('Rough', 'rough')):
        if key in fl: dl(fl[key][a.res]['jpg']['url'], f'{T}/{t}_{suf}.jpg')
    info[t] = {'dim': meta.get('dimensions'), 'diff': f'{t}_diff.jpg', 'nor': f'{t}_nor.jpg', 'rough': f'{t}_rough.jpg'}
json.dump(info, open(f'{T}/info.json', 'w'), indent=1)
print(HDRI); dl(get_json(f'https://api.polyhaven.com/files/{HDRI}')['hdri']['4k']['hdr']['url'], f'{T}/{HDRI}_4k.hdr')
for m in MODELS:
    print(m); g = get_json(f'https://api.polyhaven.com/files/{m}')['gltf'][a.res]['gltf']
    d = f'{a.out}/models/{m}'; dl(g['url'], f'{d}/{m}.gltf')
    for rel, inc in g.get('include', {}).items(): dl(inc['url'], f'{d}/{rel}')
print('POLYHAVEN_DONE')
