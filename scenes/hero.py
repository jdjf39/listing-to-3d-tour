# blender -b house.blend -P scenes/hero.py     -> hero.blend : real scanned materials, real plant/tree/mirror/cabinet models, golden-hour sky
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix
ROOT = os.environ.get('PROJECT_ROOT', os.getcwd()); PH = ROOT + '/ph/tex/'; TX = ROOT + '/out/unreal/tex/'; MD = ROOT + '/ph/models/'
scn = bpy.context.scene; D = bpy.data
X1, Y1, G = 7.54, 7.652, -2.95
def kill(pred):
    for o in list(D.objects):
        if pred(o): D.objects.remove(o, do_unlink=True)
def starts(*p): return lambda o: o.name.startswith(p)
# ---------------- 1. remove fake stand-ins
kill(starts('Oak', 'TreeLine', 'Neighbour', 'Sun', 'Portal', 'FillHall'))
kill(lambda o: o.name.startswith(('MirrorFrame', 'MirrorBead', 'MirrorBack', 'MirrorGlass', 'Crest', 'MirrorFoot')))
kill(starts('Cons', 'Slat', 'Book', 'BoxDecor', 'MiniPot', 'MiniPlant', 'Basket'))
kill(starts('Olive_', 'SidePlant', 'SidePot', 'IslandPlant', 'IslandPot', 'CagePlant', 'Pothos', 'Snake_', 'Snake2_', 'PlantStand2', 'DeckPot', 'DeckSnake', 'ShelfPlant'))
# ---------------- 2. real scanned materials, box-projected (no UVs needed)
_img = {}
def img(path, noncolor=False):
    k = (path, noncolor)
    if k not in _img:
        im = D.images.load(path)
        if noncolor: im.colorspace_settings.name = 'Non-Color'
        _img[k] = im
    return _img[k]
def P(m): return next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
def scan(name, col=None, nor=None, rough=None, tile=1.0, nstr=1.0, rotz=0.0, disp=None):
    m = D.materials.get(name)
    if not m: print('NOMAT', name); return
    nt = m.node_tree; b = P(m); L = nt.links.new
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1 / tile, 1 / tile, 1 / tile); mp.inputs['Rotation'].default_value = (0, 0, rotz)
    L(tc.outputs['Object'], mp.inputs['Vector'])
    def T(path, nc):
        t = nt.nodes.new('ShaderNodeTexImage'); t.image = img(path, nc); t.projection = 'BOX'; t.projection_blend = 0.15
        L(mp.outputs[0], t.inputs['Vector']); return t
    if col:
        for l in list(b.inputs['Base Color'].links): nt.links.remove(l)
        L(T(col, False).outputs['Color'], b.inputs['Base Color'])
    if nor:
        for l in list(b.inputs['Normal'].links): nt.links.remove(l)
        nm = nt.nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value = nstr
        L(T(nor, True).outputs['Color'], nm.inputs['Color']); L(nm.outputs['Normal'], b.inputs['Normal'])
    if rough:
        L(T(rough, True).outputs['Color'], b.inputs['Roughness'])
scan('Floor', TX + 'floor_col2.jpg', PH + 'laminate_floor_02_nor.jpg', PH + 'laminate_floor_02_rough.jpg', 1.7, 1.0)
scan('Deck', TX + 'deck_col.jpg', PH + 'wood_floor_deck_nor.jpg', PH + 'wood_floor_deck_rough.jpg', 1.8, 1.0, math.pi / 2)
scan('RailWood', TX + 'deck_col.jpg', PH + 'wood_floor_deck_nor.jpg', None, 1.8, 0.6)
scan('Oak', TX + 'oak_col.jpg', PH + 'laminate_floor_02_nor.jpg', None, 3.2, 0.3)
scan('ShelfWood', TX + 'oak_col.jpg', PH + 'laminate_floor_02_nor.jpg', None, 3.2, 0.3)
scan('Leather', TX + 'leather_col.jpg', PH + 'brown_leather_nor.jpg', PH + 'brown_leather_rough.jpg', 0.3, 0.35)
for n in ('Boucle', 'GreenBoucle'): scan(n, None, PH + 'wool_boucle_nor.jpg', None, 0.35, 1.6)
scan('Knit', None, PH + 'knitted_fleece_nor.jpg', None, 0.27, 1.5)
scan('Velvet', None, PH + 'velour_velvet_nor.jpg', None, 0.28, 1.0)
for n in ('Duvet', 'CreamThrow', 'Accent'): scan(n, None, PH + 'terry_cloth_nor.jpg', None, 0.3, 1.6)
for n in ('Linen', 'GreyPillow', 'PillowWhite', 'ChairCush'): scan(n, None, PH + 'fabric_pattern_07_nor.jpg', None, 0.3, 1.0)
scan('Wall', None, PH + 'painted_plaster_wall_nor.jpg', None, 2.0, 0.35)
cm = D.materials.get('Ceiling'); P(cm).inputs['Emission Strength'].default_value = 0.0
# honest architectural glass: reflects the sky and trees, lets light through
g = D.materials['DoorGlass']; nt = g.node_tree; nt.nodes.clear()
o = nt.nodes.new('ShaderNodeOutputMaterial'); gl = nt.nodes.new('ShaderNodeBsdfGlass'); gl.inputs['Roughness'].default_value = 0.0; gl.inputs['IOR'].default_value = 1.5
gl.inputs['Color'].default_value = (0.93, 0.97, 0.96, 1)
tr = nt.nodes.new('ShaderNodeBsdfTransparent'); lp = nt.nodes.new('ShaderNodeLightPath'); mx = nt.nodes.new('ShaderNodeMixShader')
sh = nt.nodes.new('ShaderNodeMath'); sh.operation = 'MAXIMUM'
nt.links.new(lp.outputs['Is Shadow Ray'], sh.inputs[0]); nt.links.new(lp.outputs['Is Diffuse Ray'], sh.inputs[1])
nt.links.new(sh.outputs[0], mx.inputs[0]); nt.links.new(gl.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2]); nt.links.new(mx.outputs[0], o.inputs[0])
# ---------------- 3. real models
def asset(name):
    before = set(D.objects)
    bpy.ops.import_scene.gltf(filepath=f'{MD}{name}/{name}.gltf')
    new = [o for o in D.objects if o not in before]
    root = D.objects.new('A_' + name, None); scn.collection.objects.link(root)
    for o in new:
        if o.parent is None: o.parent = root
    bpy.context.view_layer.update()
    pts = [o.matrix_world @ Vector(c) for o in new if o.type == 'MESH' for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); mx_ = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    return root, new, mn, mx_
def place(name, loc, height=None, length=None, rotz=0.0, extra_rot=None):
    root, new, mn, mx_ = asset(name)
    size = mx_ - mn
    s = (height / size.z) if height else (length / max(size.x, size.y) if length else 1.0)
    c = Vector(((mn.x + mx_.x) / 2, (mn.y + mx_.y) / 2, mn.z))
    M = Matrix.Translation(Vector(loc)) @ (extra_rot or Matrix.Identity(4)) @ Matrix.Rotation(rotz, 4, 'Z') @ Matrix.Scale(s, 4) @ Matrix.Translation(-c)
    root.matrix_world = M
    return root, size * s
def dup(root, loc, rotz, scale=1.0):
    r2 = root.copy(); scn.collection.objects.link(r2)
    def rec(src, dst):
        for ch in src.children:
            c2 = ch.copy(); scn.collection.objects.link(c2); c2.parent = dst; c2.matrix_parent_inverse = ch.matrix_parent_inverse.copy(); rec(ch, c2)
    rec(root, r2)
    loc0, rot0, sc0 = root.matrix_world.decompose()
    r2.matrix_world = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(rotz, 4, 'Z') @ Matrix.Scale(sc0.x * scale, 4) @ (Matrix.Translation(-loc0) @ root.matrix_world).to_3x3().normalized().to_4x4() if False else Matrix.Translation(Vector(loc)) @ Matrix.Rotation(rotz, 4, 'Z') @ Matrix.Translation(-loc0) @ root.matrix_world
    return r2
# mirror: arched gilt mirror leaning on the bedroom wall, same pose as before
mroot = D.objects['Mirror']; mm = mroot.matrix_world.copy()
r, sz = place('ornate_mirror_01', (0, 0, 0), height=1.62)
r.matrix_world = mm @ Matrix.Rotation(math.pi / 2, 4, 'Z') @ Matrix.Translation(Vector((0, 0, 0))) @ (Matrix.Translation(-r.matrix_world.translation) @ r.matrix_world)
# media console: real slatted cabinet under the TV
cab, csz = place('modern_wooden_cabinet', (5.35, 3.94, 0), length=1.8, rotz=math.pi)
dz = csz.z - 0.66
for o in D.objects:
    if o.name.startswith(('TV', 'Remote', 'FlowerVase', 'Dried')): o.location.z += dz
# plants
place('potted_plant_01', (7.16, 3.78, 0), height=1.55, rotz=0.6)
place('potted_plant_02', (6.32, 0.38, 0.55), height=0.42, rotz=1.0)
place('calathea_orbifolia_01', (2.9, 0.34, 0.93), height=0.3)
place('potted_plant_04', (6.74, 4.56, 0.512), height=0.42, rotz=0.4)
place('potted_plant_02', (6.86, 4.44, 0.512), height=0.3, rotz=2.2)
place('potted_plant_04', (X1 + 0.6, 4.21, -0.19 + 0.47), height=0.6, rotz=1.1)
place('potted_plant_04', (0.14, 1.62, 1.775), height=0.2)
# trees around the lot: real scanned trees, scaled up to live-oak size
R = random.Random(5)
spots = [('island_tree_02', (15.5, 3.0), 11), ('jacaranda_tree', (16.5, 11.5), 13), ('island_tree_01', (13.0, -9.5), 11), ('tree_small_02', (4.0, -9.0), 10),
         ('island_tree_01', (-7.5, 3.0), 12), ('jacaranda_tree', (5.0, 17.0), 13), ('island_tree_02', (24, -12), 14), ('tree_small_02', (20, 20), 12),
         ('island_tree_02', (-6, 15), 12), ('jacaranda_tree', (28, 6), 15), ('island_tree_01', (12.5, 19), 12), ('tree_small_02', (22, -2), 11)]
for nm, (x, y), h in spots:
    place(nm, (x, y, G), height=h, rotz=R.uniform(0, 6.28))
# ---------------- 4. golden-hour light: real HDR sky (its own sun), warm practicals
w = scn.world; nt = w.node_tree; nt.nodes.clear()
ow = nt.nodes.new('ShaderNodeOutputWorld'); bg = nt.nodes.new('ShaderNodeBackground'); env = nt.nodes.new('ShaderNodeTexEnvironment')
env.image = D.images.load(PH + 'spruit_sunrise_4k.hdr'); tcw = nt.nodes.new('ShaderNodeTexCoord'); mpw = nt.nodes.new('ShaderNodeMapping')
mpw.inputs['Rotation'].default_value = (0, 0, math.radians(float(os.environ.get('SKYROT', '344'))))
nt.links.new(tcw.outputs['Generated'], mpw.inputs['Vector']); nt.links.new(mpw.outputs[0], env.inputs['Vector'])
nt.links.new(env.outputs[0], bg.inputs['Color']); nt.links.new(bg.outputs[0], ow.inputs[0]); bg.inputs['Strength'].default_value = 1.0
for o in D.objects:
    if o.type != 'LIGHT': continue
    if o.name.startswith('Fill'): o.data.energy *= 0.12
    elif o.name.startswith('CanL'): o.data.energy *= 0.9; o.data.color = (1.0, 0.86, 0.68)
    elif o.name.startswith(('Lamp', 'ChanL')): o.data.energy *= 2.2
cy = scn.cycles; cy.samples = 96; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02; cy.use_denoising = True
cy.max_bounces = 10; cy.diffuse_bounces = 5; cy.glossy_bounces = 6; cy.transmission_bounces = 10; cy.transparent_max_bounces = 24
cy.sample_clamp_indirect = 6; cy.caustics_reflective = False; cy.caustics_refractive = False
scn.view_settings.view_transform = 'AgX'; scn.view_settings.look = 'AgX - Medium High Contrast'; scn.view_settings.exposure = 0.0
bpy.ops.wm.save_as_mainfile(filepath=ROOT + '/hero.blend')
print('HERO_SAVED', len(D.objects))
