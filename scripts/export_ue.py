# blender -b house.blend -P scripts/export_ue.py   -> out/unreal/den.glb (+ baked plank textures), does not save the .blend
import bpy, bmesh, os, math, json
import numpy as np
from mathutils import Vector
ROOT = os.environ.get('PROJECT_ROOT', os.getcwd()); OUT = ROOT + '/out/unreal'; os.makedirs(OUT, exist_ok=True)
scn = bpy.context.scene
scn.cycles.device = 'GPU'; scn.cycles.samples = 6; scn.cycles.use_denoising = False

def principled(m):
    return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m.use_nodes else None

# ---------- 1. bake plank floors to textures
def bake(obj_name, res, tag):
    ob = bpy.data.objects[obj_name]; me = ob.data
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    uv = me.uv_layers.new(name='bake') if not me.uv_layers else me.uv_layers[0]
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            if poly.normal.z > 0.5:
                uv.data[li].uv = ((co.x - x0) / (x1 - x0), (co.y - y0) / (y1 - y0))
            else:
                uv.data[li].uv = (0.001, 0.001)
    m = ob.data.materials[0]; nt = m.node_tree
    img = bpy.data.images.new(tag, res[0], res[1]); tn = nt.nodes.new('ShaderNodeTexImage'); tn.image = img
    for n in nt.nodes: n.select = False
    tn.select = True; nt.nodes.active = tn
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, margin=4)
    path = f'{OUT}/{tag}.png'; img.filepath_raw = path; img.file_format = 'PNG'; img.save()
    nm = bpy.data.materials.new(tag + '_M'); nm.use_nodes = True; b = principled(nm)
    t2 = nm.node_tree.nodes.new('ShaderNodeTexImage'); t2.image = bpy.data.images.load(path)
    nm.node_tree.links.new(t2.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = principled(m).inputs['Roughness'].default_value
    ob.data.materials[0] = nm
    print('BAKED', tag)

# ---------- 2. flatten procedural materials to something glTF can carry
FLAT = {'Wall': '#454a3a', 'Quartz': '#eeede9', 'GrassVar': '#587f2e'}
def srgb(h):
    h = h.lstrip('#'); c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0]
for m in bpy.data.materials:
    if not m.use_nodes: continue
    nt = m.node_tree; b = principled(m)
    out = next((n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'), None)
    if m.name == 'DoorGlass' or (b and b.inputs['Transmission Weight'].default_value > 0.5):
        nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
        nt.links.new(b.outputs[0], o.inputs[0])
        dg_ = (m.name == 'DoorGlass')
        b.inputs['Base Color'].default_value = (0.9, 0.95, 0.95, 1); b.inputs['Roughness'].default_value = 0.02
        b.inputs['Alpha'].default_value = 0.2; m.blend_method = 'BLEND' if hasattr(m, 'blend_method') else None
        try: m.surface_render_method = 'BLENDED'
        except Exception: pass
        continue
    if b is None:   # pure emission material
        em = next((n for n in nt.nodes if n.type == 'EMISSION'), None)
        if em:
            col = list(em.inputs['Color'].default_value); st = em.inputs['Strength'].default_value
            nt.nodes.clear(); o = nt.nodes.new('ShaderNodeOutputMaterial'); b = nt.nodes.new('ShaderNodeBsdfPrincipled')
            nt.links.new(b.outputs[0], o.inputs[0])
            b.inputs['Base Color'].default_value = col; b.inputs['Emission Color'].default_value = col; b.inputs['Emission Strength'].default_value = st
        continue
    for k_ in ('Sheen Weight', 'Coat Weight', 'Anisotropic'):
        if k_ in b.inputs: b.inputs[k_].default_value = 0.0
    bc = b.inputs['Base Color']
    leaf = b.inputs['Alpha'].is_linked
    if bc.is_linked and bc.links[0].from_node.type != 'TEX_IMAGE':
        col = None
        if m.name in FLAT: col = srgb(FLAT[m.name])
        else:
            mixes = [n for n in nt.nodes if n.type == 'MIX' and n.data_type == 'RGBA' and not n.inputs['A'].is_linked and not n.inputs['B'].is_linked]
            if mixes:
                a_, b_ = mixes[0].inputs['A'].default_value, mixes[0].inputs['B'].default_value
                col = [(a_[i] + b_[i]) / 2 for i in range(3)] + [1.0]
        for l in list(bc.links): nt.links.remove(l)
        if col: bc.default_value = col
    for s in ('Normal', 'Alpha'):
        for l in list(b.inputs[s].links): nt.links.remove(l)
    if leaf:
        m.use_backface_culling = False
        # make sure the BSDF itself reaches the output (drop the translucent/transparent mix)
        for l in list(out.inputs['Surface'].links): nt.links.remove(l)
        nt.links.new(b.outputs[0], out.inputs['Surface'])

# ---------- 2b. real scanned materials (Poly Haven CC0): colour / normal / roughness
PH = ROOT + '/ph/tex/'; TX = OUT + '/tex/'
SPEC = {  # material: (colour map, normal map, rough map, tile metres, normal strength, swap uv)
    'Floor': (TX + 'floor_col.jpg', PH + 'laminate_floor_02_nor.jpg', PH + 'laminate_floor_02_rough.jpg', 1.7, 1.0, False),
    'Deck': (TX + 'deck_col.jpg', PH + 'wood_floor_deck_nor.jpg', PH + 'wood_floor_deck_rough.jpg', 1.8, 1.0, True),
    'RailWood': (TX + 'deck_col.jpg', PH + 'wood_floor_deck_nor.jpg', None, 1.8, 0.6, True),
    'Oak': (TX + 'oak_col.jpg', PH + 'laminate_floor_02_nor.jpg', None, 3.2, 0.3, False),
    'ShelfWood': (TX + 'oak_col.jpg', PH + 'laminate_floor_02_nor.jpg', None, 3.2, 0.3, False),
    'Leather': (TX + 'leather_col.jpg', PH + 'brown_leather_nor.jpg', PH + 'brown_leather_rough.jpg', 0.8, 0.8, False),
    'Boucle': (None, PH + 'wool_boucle_nor.jpg', None, 0.35, 1.5, False),
    'GreenBoucle': (None, PH + 'wool_boucle_nor.jpg', None, 0.35, 1.5, False),
    'Knit': (None, PH + 'knitted_fleece_nor.jpg', None, 0.27, 1.5, False),
    'Velvet': (None, PH + 'velour_velvet_nor.jpg', None, 0.28, 1.0, False),
    'Duvet': (None, PH + 'terry_cloth_nor.jpg', None, 0.3, 1.5, False),
    'CreamThrow': (None, PH + 'terry_cloth_nor.jpg', None, 0.3, 1.5, False),
    'Accent': (None, PH + 'terry_cloth_nor.jpg', None, 0.3, 1.5, False),
    'Linen': (None, PH + 'fabric_pattern_07_nor.jpg', None, 0.3, 1.0, False),
    'GreyPillow': (None, PH + 'fabric_pattern_07_nor.jpg', None, 0.3, 1.0, False),
    'PillowWhite': (None, PH + 'fabric_pattern_07_nor.jpg', None, 0.3, 0.7, False),
    'ChairCush': (None, PH + 'fabric_pattern_07_nor.jpg', None, 0.3, 1.0, False),
    'Wall': (None, PH + 'painted_plaster_wall_nor.jpg', None, 2.0, 0.5, False),
    'Ceiling': (None, PH + 'painted_plaster_wall_nor.jpg', None, 2.0, 0.4, False),
}
_img = {}
def img(path, noncolor):
    if path not in _img:
        im = bpy.data.images.load(path)
        if noncolor: im.colorspace_settings.name = 'Non-Color'
        _img[path] = im
    return _img[path]
for name, (col_, nor_, rgh_, tile, nstr, swap) in SPEC.items():
    m = bpy.data.materials.get(name)
    if not m: print('NOMAT', name); continue
    nt = m.node_tree; b = principled(m)
    if col_:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(col_, False); nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    if nor_:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(nor_, True)
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstr
        nt.links.new(t.outputs['Color'], nm.inputs['Color']); nt.links.new(nm.outputs['Normal'], b.inputs['Normal'])
    if rgh_:
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(rgh_, True); nt.links.new(t.outputs['Color'], b.inputs['Roughness'])
cm = bpy.data.materials.get('Ceiling')
if cm: principled(cm).inputs['Emission Strength'].default_value = 0.0

def box_uv(me, tile, swap):
    me.calc_loop_triangles() if False else None
    n = len(me.loops)
    vi = np.empty(n, np.int32); me.loops.foreach_get('vertex_index', vi)
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)[vi]
    pn = np.empty(len(me.polygons) * 3); me.polygons.foreach_get('normal', pn); pn = pn.reshape(-1, 3)
    lt = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', lt)
    ln = np.abs(np.repeat(pn, lt, axis=0)); ax = ln.argmax(1)
    u = np.where(ax == 0, co[:, 1], co[:, 0]); v = np.where(ax == 2, co[:, 1], co[:, 2])
    if swap: u, v = v, u
    uv = np.stack([u, v], 1) / tile
    while me.uv_layers: me.uv_layers.remove(me.uv_layers[0])
    L = me.uv_layers.new(name='UVMap'); L.data.foreach_set('uv', uv.ravel())

# ---------- 3. leaf cards -> real leaf-shaped (kite) polygons, since the alpha cut-out is gone
for ob in bpy.data.objects:
    if ob.type != 'MESH' or not ob.data.materials or ob.data.materials[0] is None: continue
    if not ob.data.materials[0].name.startswith(('Leaf', 'OakLeaf')): continue
    me = ob.data
    if len(me.polygons) == 0 or len(me.vertices) != 4 * len(me.polygons): continue
    co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 4, 3)
    c0, c1, c2, c3 = co[:, 0].copy(), co[:, 1].copy(), co[:, 2].copy(), co[:, 3].copy()
    co[:, 0] = (c0 + c1) / 2; co[:, 2] = (c2 + c3) / 2
    co[:, 1] = c1 + (c2 - c1) * 0.42; co[:, 3] = c0 + (c3 - c0) * 0.42
    me.vertices.foreach_set('co', co.ravel()); me.update()

# ---------- 4. realise everything, cluster small props per material + 2.5 m cell, keep big pieces separate
dg = bpy.context.evaluated_depsgraph_get()
col = bpy.data.collections.new('EXPORT'); scn.collection.children.link(col)
groups = {}; singles = []
for ob in list(bpy.data.objects):
    if ob.type not in ('MESH', 'CURVE', 'FONT') or ob.name.startswith('film_'): continue
    if ob.name.startswith(('Oak', 'TreeLine', 'Neighbour', 'Fence', 'VinylFence', 'Ground', 'Pavers', 'Mulch')): continue
    try: me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    except Exception: continue
    if me is None or len(me.polygons) == 0: continue
    me.transform(ob.matrix_world)
    n = bpy.data.objects.new('X_' + ob.name, me); col.objects.link(n)
    bb = [Vector(v.co) for v in me.vertices]
    mn = Vector((min(v.x for v in bb), min(v.y for v in bb), min(v.z for v in bb))); mx = Vector((max(v.x for v in bb), max(v.y for v in bb), max(v.z for v in bb)))
    mname = me.materials[0].name if me.materials and me.materials[0] else 'none'
    if (mx - mn).length > 1.6 and not mname.startswith(('Leaf', 'OakLeaf')):
        n.name = 'Big_' + ob.name; singles.append(n)
    else:
        c = (mn + mx) / 2; cell = 2.5 if not mname.startswith('OakLeaf') else 12.0
        groups.setdefault((mname, int(c.x // cell), int(c.y // cell)), []).append(n)
for key, obs in groups.items():
    if len(obs) > 1:
        with bpy.context.temp_override(active_object=obs[0], selected_editable_objects=obs, selected_objects=obs, object=obs[0]):
            bpy.ops.object.join()
    obs[0].name = f'G_{key[0]}_{key[1]}_{key[2]}'.replace('.', '_').replace('-', 'm')
for o in col.objects:
    mn_ = o.data.materials[0].name if o.data.materials and o.data.materials[0] else ''
    if mn_ in SPEC: box_uv(o.data, SPEC[mn_][3], SPEC[mn_][5])
# photographed sky dome (inward-facing sphere, emissive) aligned so its sun sits at the scene sun azimuth
sunj = json.load(open(TX + 'sun.json')); AZ = math.radians(-28.0); R_ = 300.0
bm = bmesh.new(); uvl = bm.loops.layers.uv.new(); NU, NV = 96, 48; grid = []
for j in range(NV + 1):
    v_ = j / NV; th = (0.5 - v_) * math.pi; row = []
    for i in range(NU + 1):
        u_ = i / NU; ph = AZ + (sunj['u'] - u_) * 2 * math.pi
        row.append(bm.verts.new((R_ * math.cos(th) * math.cos(ph) + 4, R_ * math.cos(th) * math.sin(ph) + 4, R_ * math.sin(th))))
    grid.append(row)
for j in range(NV):
    for i in range(NU):
        f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
        for l, (a_, b_) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
            l[uvl].uv = (a_ / NU, 1 - b_ / NV)
dm = bpy.data.meshes.new('SkyDome'); bm.to_mesh(dm); bm.free()
sk = bpy.data.materials.new('SkyDomeM'); sk.use_nodes = True; sb = principled(sk)
st = sk.node_tree.nodes.new('ShaderNodeTexImage'); st.image = bpy.data.images.load(TX + 'sky.jpg')
sb.inputs['Base Color'].default_value = (0, 0, 0, 1); sk.node_tree.links.new(st.outputs['Color'], sb.inputs['Emission Color']); sb.inputs['Emission Strength'].default_value = 1.0
sk.use_backface_culling = False
dm.materials.append(sk); col.objects.link(bpy.data.objects.new('SkyDome', dm))
# axis markers so Unreal-side code can recover the coordinate mapping
for nm, p in (('AxisO', (0, 0, 0)), ('AxisX', (1, 0, 0)), ('AxisY', (0, 1, 0)), ('AxisZ', (0, 0, 1))):
    me = bpy.data.meshes.new(nm); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=0.02); bmesh.ops.translate(bm, vec=(p[0], p[1], p[2] - 20), verts=bm.verts); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(nm, me); col.objects.link(o)
exp = [o for o in col.objects]
bpy.ops.object.select_all(action='DESELECT')
for o in exp: o.select_set(True)
bpy.context.view_layer.objects.active = exp[0]
bpy.ops.export_scene.gltf(filepath=OUT + '/den.glb', use_selection=True, export_apply=False, export_yup=True, export_materials='EXPORT')
print('EXPORTED', len(exp), 'objects', os.path.getsize(OUT + '/den.glb') // 1000000, 'MB')
# lights + key positions for the Unreal script
info = {'sun': {'elev': 24, 'az': -28}, 'lights': []}
for o in bpy.data.objects:
    if o.type == 'LIGHT' and o.data.type in ('POINT', 'AREA') and not getattr(o.data.cycles, 'is_portal', False):
        info['lights'].append({'name': o.name, 'type': o.data.type, 'loc': list(o.matrix_world.translation), 'energy': o.data.energy,
                               'color': list(o.data.color), 'size': getattr(o.data, 'size', 0), 'size_y': getattr(o.data, 'size_y', 0), 'cam_vis': o.visible_camera})
json.dump(info, open(OUT + '/scene.json', 'w'), indent=1)
print('DONE')
