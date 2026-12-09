"""Den on Daniels: full 3D rebuild. Run: blender -b -P scenes/house.py  -> saves house.blend
Plan (metres, z=0 apartment floor, east = +x is the deck side):
  living/kitchen  x 0..8, y 0..4.2   (kitchen back wall x=0, French doors east wall y~2.1)
  bedroom         x 3.2..8, y 4.2..8.6 (headboard on north wall y=8.6, French doors east wall y~6.9)
  bath/hall       x 0..3.2, y 4.2..8.6
  deck            x 8..10.2, y -1..8.8
"""
import bpy, bmesh, math, random, sys, os
from mathutils import Vector, Euler, Matrix
sys.path.insert(0, os.path.dirname(__file__))
import importlib, lib
importlib.reload(lib)
from lib import *

random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
H = 2.93           # ceiling (measured)
X1, Y1 = 7.54, 7.652  # footprint (measured from the photos)

# ============================================================ MATERIALS
def m_wall():
    m = bpy.data.materials.new('Wall'); nt, b = lib._bsdf(m)
    tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (60, 60, 1.2)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    n = node(nt, 'ShaderNodeTexNoise', Scale=6.0, Detail=6.0, Roughness=0.6)
    nt.links.new(mp.outputs[0], n.inputs['Vector'])
    ramp = node(nt, 'ShaderNodeMix', data_type='RGBA')
    ramp.inputs['A'].default_value = srgb('#363b33'); ramp.inputs['B'].default_value = srgb('#444a40')
    nt.links.new(n.outputs['Fac'], ramp.inputs['Factor'])
    nt.links.new(ramp.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.55
    fine = node(nt, 'ShaderNodeTexNoise', Scale=900.0, Detail=2.0)
    mx = node(nt, 'ShaderNodeMath', operation='ADD')
    nt.links.new(n.outputs['Fac'], mx.inputs[0]); nt.links.new(fine.outputs['Fac'], mx.inputs[1])
    bump(nt, b, mx.outputs[0], 0.12, 0.004)
    return m

def m_planks(name, c1, c2, w, rowh, rough, axis='x', gap='#3a2a1c', grain=True, mortar=0.0025, grain_mix=0.6, bump_s=0.25):
    """Staggered planks (length w, width rowh, metres) with per-board colour and long wood grain. Boards run along `axis`."""
    m = bpy.data.materials.new(name); nt, b = lib._bsdf(m)
    L = nt.links.new
    def math_(op, a, b_=None):
        n = node(nt, 'ShaderNodeMath', operation=op)
        for i, v in enumerate((a, b_)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping')
    L(tc.outputs['Object'], mp.inputs['Vector'])
    if axis == 'y':
        mp.inputs['Rotation'].default_value = (0, 0, math.pi / 2)
    sep = node(nt, 'ShaderNodeSeparateXYZ'); L(mp.outputs[0], sep.inputs[0])
    vy = math_('DIVIDE', sep.outputs['Y'], rowh)
    row = math_('FLOOR', vy); fy = math_('FRACT', vy)
    wn1 = node(nt, 'ShaderNodeTexWhiteNoise', noise_dimensions='1D'); L(row, wn1.inputs['W'])
    ux = math_('ADD', math_('DIVIDE', sep.outputs['X'], w), wn1.outputs['Value'])
    pid = math_('FLOOR', ux); fx = math_('FRACT', ux)
    cmb = node(nt, 'ShaderNodeCombineXYZ'); L(row, cmb.inputs['X']); L(pid, cmb.inputs['Y'])
    wn2 = node(nt, 'ShaderNodeTexWhiteNoise', noise_dimensions='2D'); L(cmb.outputs[0], wn2.inputs['Vector'])
    base = node(nt, 'ShaderNodeMix', data_type='RGBA')
    base.inputs['A'].default_value = srgb(c1); base.inputs['B'].default_value = srgb(c2)
    L(wn2.outputs['Value'], base.inputs['Factor'])
    out = base.outputs['Result']
    gsock = None
    if grain:
        # grain: noise stretched along the board, shifted per board so boards do not continue each other
        gx = math_('ADD', math_('MULTIPLY', sep.outputs['X'], 1.6), math_('MULTIPLY', wn2.outputs['Value'], 57.0))
        gy = math_('MULTIPLY', sep.outputs['Y'], 55.0)
        gv = node(nt, 'ShaderNodeCombineXYZ'); L(gx, gv.inputs['X']); L(gy, gv.inputs['Y']); L(math_('MULTIPLY', row, 3.1), gv.inputs['Z'])
        gn = node(nt, 'ShaderNodeTexNoise', Scale=1.0, Detail=6.0, Roughness=0.65, Distortion=0.6)
        L(gv.outputs[0], gn.inputs['Vector'])
        cr = node(nt, 'ShaderNodeValToRGB')
        cr.color_ramp.elements[0].position = 0.3; cr.color_ramp.elements[0].color = (0.5, 0.42, 0.35, 1)
        cr.color_ramp.elements[1].position = 0.7; cr.color_ramp.elements[1].color = (1, 1, 1, 1)
        L(gn.outputs['Fac'], cr.inputs[0])
        mixc = node(nt, 'ShaderNodeMix', data_type='RGBA', blend_type='MULTIPLY')
        mixc.inputs['Factor'].default_value = grain_mix
        L(out, mixc.inputs['A']); L(cr.outputs[0], mixc.inputs['B'])
        out = mixc.outputs['Result']; gsock = gn.outputs['Fac']
    seam = mortar / 3.0
    sm = math_('MAXIMUM', math_('LESS_THAN', fy, seam / rowh), math_('LESS_THAN', fx, seam / w))
    fin = node(nt, 'ShaderNodeMix', data_type='RGBA'); fin.inputs['B'].default_value = srgb(gap)
    L(sm, fin.inputs['Factor']); L(out, fin.inputs['A'])
    L(fin.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    hgt = math_('SUBTRACT', 1.0, sm)
    if gsock is not None:
        hgt = math_('ADD', hgt, math_('MULTIPLY', gsock, 0.15))
    bump(nt, b, hgt, bump_s, 0.002)
    return m


def m_siding():
    m = bpy.data.materials.new('Siding'); nt, b = lib._bsdf(m)
    tc = node(nt, 'ShaderNodeTexCoord')
    sep = node(nt, 'ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    wv = node(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='Z', wave_profile='SAW', Scale=1.0)
    mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 1 / 0.2)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs[0], wv.inputs['Vector'])
    wv.inputs['Scale'].default_value = 1.0 / (2 * math.pi) * 2 * math.pi  # one band per unit
    b.inputs['Base Color'].default_value = srgb('#474a4d')
    b.inputs['Roughness'].default_value = 0.7
    bump(nt, b, wv.outputs['Fac'], 0.5, 0.01)
    return m

def m_fabric(name, color, rough=0.9, scale=400, strength=0.3, sheen=0.4):
    m = bpy.data.materials.new(name); nt, b = lib._bsdf(m)
    b.inputs['Base Color'].default_value = srgb(color)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Sheen Weight'].default_value = sheen
    n = node(nt, 'ShaderNodeTexVoronoi', Scale=scale)
    bump(nt, b, n.outputs['Distance'], strength, 0.002)
    return m

def m_knit(name, color):
    m = bpy.data.materials.new(name); nt, b = lib._bsdf(m)
    b.inputs['Base Color'].default_value = srgb(color); b.inputs['Roughness'].default_value = 0.95
    b.inputs['Sheen Weight'].default_value = 0.1
    tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (18, 18, 18)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    v = node(nt, 'ShaderNodeTexVoronoi', Scale=1.0, feature='SMOOTH_F1')
    mp2 = node(nt, 'ShaderNodeMapping'); mp2.inputs['Scale'].default_value = (1.0, 2.2, 1.0)
    nt.links.new(mp.outputs[0], mp2.inputs['Vector']); nt.links.new(mp2.outputs[0], v.inputs['Vector'])
    bump(nt, b, v.outputs['Distance'], 1.0, 0.02)
    return m

def m_waffle(name, color):
    m = bpy.data.materials.new(name); nt, b = lib._bsdf(m)
    b.inputs['Base Color'].default_value = srgb(color); b.inputs['Roughness'].default_value = 0.9
    b.inputs['Sheen Weight'].default_value = 0.3
    tc = node(nt, 'ShaderNodeTexCoord'); mp = node(nt, 'ShaderNodeMapping'); mp.inputs['Scale'].default_value = (60, 60, 60)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    ck = node(nt, 'ShaderNodeTexWave', wave_type='RINGS', rings_direction='SPHERICAL', Scale=1.0)
    w1 = node(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='X', Scale=1.0)
    w2 = node(nt, 'ShaderNodeTexWave', wave_type='BANDS', bands_direction='Y', Scale=1.0)
    nt.links.new(mp.outputs[0], w1.inputs['Vector']); nt.links.new(mp.outputs[0], w2.inputs['Vector'])
    mm = node(nt, 'ShaderNodeMath', operation='MULTIPLY')
    nt.links.new(w1.outputs['Fac'], mm.inputs[0]); nt.links.new(w2.outputs['Fac'], mm.inputs[1])
    bump(nt, b, mm.outputs[0], 0.35, 0.003)
    return m

def m_quartz():
    m = bpy.data.materials.new('Quartz'); nt, b = lib._bsdf(m)
    n = node(nt, 'ShaderNodeTexNoise', Scale=2.5, Detail=10, Distortion=4.0)
    cr = node(nt, 'ShaderNodeValToRGB')
    cr.color_ramp.elements[0].position = 0.48; cr.color_ramp.elements[0].color = srgb('#f2f1ee')
    cr.color_ramp.elements[1].position = 0.52; cr.color_ramp.elements[1].color = srgb('#c9c3b8')
    e = cr.color_ramp.elements.new(0.56); e.color = srgb('#f2f1ee')
    nt.links.new(n.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.12; b.inputs['Coat Weight'].default_value = 0.3
    return m

def m_hammered():
    m = bpy.data.materials.new('Hammered'); nt, b = lib._bsdf(m)
    b.inputs['Base Color'].default_value = srgb('#c8c2b4'); b.inputs['Metallic'].default_value = 1.0
    b.inputs['Roughness'].default_value = 0.25
    v = node(nt, 'ShaderNodeTexVoronoi', Scale=60.0)
    bump(nt, b, v.outputs['Distance'], 0.6, 0.004)
    return m

def m_leaf(name, c1, c2):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    oi = node(nt, 'ShaderNodeObjectInfo'); mx = node(nt, 'ShaderNodeMix', data_type='RGBA')
    mx.inputs['A'].default_value = srgb(c1); mx.inputs['B'].default_value = srgb(c2)
    att = node(nt, 'ShaderNodeAttribute', attribute_name='rnd', attribute_type='GEOMETRY')
    nt.links.new(att.outputs['Fac'], mx.inputs['Factor'])
    nt.links.new(mx.outputs['Result'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.5
    b.inputs['Subsurface Weight'].default_value = 0.0
    # leaf silhouette from UV (ellipse)
    tc = node(nt, 'ShaderNodeTexCoord'); sep = node(nt, 'ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['UV'], sep.inputs[0])
    def sq(sock, off, s):
        a = node(nt, 'ShaderNodeMath', operation='SUBTRACT'); a.inputs[1].default_value = off
        nt.links.new(sock, a.inputs[0])
        c = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); c.inputs[1].default_value = s
        nt.links.new(a.outputs[0], c.inputs[0])
        p = node(nt, 'ShaderNodeMath', operation='POWER'); p.inputs[1].default_value = 2
        nt.links.new(c.outputs[0], p.inputs[0]); return p.outputs[0]
    ad = node(nt, 'ShaderNodeMath', operation='ADD')
    nt.links.new(sq(sep.outputs['X'], 0.5, 2.0), ad.inputs[0]); nt.links.new(sq(sep.outputs['Y'], 0.5, 3.4), ad.inputs[1])
    lt = node(nt, 'ShaderNodeMath', operation='LESS_THAN'); lt.inputs[1].default_value = 1.0
    nt.links.new(ad.outputs[0], lt.inputs[0]); nt.links.new(lt.outputs[0], b.inputs['Alpha'])
    # translucency
    tr = node(nt, 'ShaderNodeBsdfTranslucent'); nt.links.new(mx.outputs['Result'], tr.inputs['Color'])
    ms = node(nt, 'ShaderNodeMixShader'); ms.inputs[0].default_value = 0.3
    out = nt.nodes['Material Output']
    nt.links.new(b.outputs[0], ms.inputs[1]); nt.links.new(tr.outputs[0], ms.inputs[2])
    # keep alpha via transparent mix
    tp = node(nt, 'ShaderNodeBsdfTransparent'); ms2 = node(nt, 'ShaderNodeMixShader')
    nt.links.new(lt.outputs[0], ms2.inputs[0]); nt.links.new(tp.outputs[0], ms2.inputs[1]); nt.links.new(ms.outputs[0], ms2.inputs[2])
    nt.links.new(ms2.outputs[0], out.inputs['Surface'])
    return m

def m_doorglass():
    # clear from inside; from outside it mirrors the trees and sky like the listing photo
    m = bpy.data.materials.new('DoorGlass'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = node(nt, 'ShaderNodeOutputMaterial'); geo = node(nt, 'ShaderNodeNewGeometry'); lp = node(nt, 'ShaderNodeLightPath')
    gl = node(nt, 'ShaderNodeBsdfGlass', Roughness=0.0, IOR=1.45); gs = node(nt, 'ShaderNodeBsdfGlossy', Roughness=0.015)
    gs.inputs['Color'].default_value = (0.82, 0.86, 0.88, 1)
    tr = node(nt, 'ShaderNodeBsdfTransparent')
    fac = node(nt, 'ShaderNodeMath', operation='MULTIPLY'); fac.inputs[1].default_value = -0.86
    add = node(nt, 'ShaderNodeMath', operation='ADD'); add.inputs[1].default_value = 0.86
    nt.links.new(geo.outputs['Backfacing'], fac.inputs[0]); nt.links.new(fac.outputs[0], add.inputs[0])
    m1 = node(nt, 'ShaderNodeMixShader'); nt.links.new(add.outputs[0], m1.inputs[0])
    nt.links.new(gl.outputs[0], m1.inputs[1]); nt.links.new(gs.outputs[0], m1.inputs[2])
    m2 = node(nt, 'ShaderNodeMixShader'); nt.links.new(lp.outputs['Is Shadow Ray'], m2.inputs[0])
    nt.links.new(m1.outputs[0], m2.inputs[1]); nt.links.new(tr.outputs[0], m2.inputs[2])
    nt.links.new(m2.outputs[0], out.inputs['Surface'])
    return m

M = dict(
    wall=m_wall(),
    ceiling=mat('Ceiling', '#f3f2ee', 0.9, **{'Emission Color': (1, 0.98, 0.95, 1), 'Emission Strength': 0.55}),
    trim=mat('Trim', '#495045', 0.35),
    white=mat('WhitePaint', '#f4f3ef', 0.35),
    floor=m_planks('Floor', '#86623f', '#6d4f36', 1.22, 0.185, 0.4, gap='#3a2a1d', mortar=0.008, grain_mix=0.9, bump_s=0.45),
    railwood=m_planks('RailWood', '#c7ab72', '#b89a60', 3.0, 0.5, 0.8, gap='#b58f4c', grain_mix=0.9),
    deck=m_planks('Deck', '#b9a27c', '#a38b66', 3.2, 0.14, 0.85, axis='y', gap='#3a2f22', mortar=0.02, grain_mix=1.0, bump_s=0.9),
    siding=m_siding(),
    soffit=mat('Soffit', '#101112', 0.5),
    glass=mat_glass(),
    doorglass=m_doorglass(),
    black=mat('BlackMatte', '#1b1c1e', 0.45),
    blackgloss=mat('BlackGloss', '#0e0e10', 0.15),
    gold=mat('Gold', '#d8a548', 0.22, 1.0),
    brass=mat('Brass', '#c9a065', 0.3, 1.0),
    chrome=mat('Chrome', '#d6d6d6', 0.08, 1.0),
    steel=mat('Steel', '#c7c8c8', 0.28, 1.0, **{'Anisotropic': 0.6}),
    cab=mat('Cabinet', '#1c1e21', 0.38),
    quartz=m_quartz(),
    oak=m_planks('Oak', '#b08a5c', '#a07a4e', 3.0, 0.4, 0.5, gap='#b08a5c'),
    shelfwood=m_planks('ShelfWood', '#a8774a', '#93673e', 3.0, 0.4, 0.55, gap='#a8774a'),
    leather=m_fabric('Leather', '#6f4e3a', 0.45, 120, 0.15, 0.0),
    boucle=m_fabric('Boucle', '#232524', 0.95, 520, 1.0, 0.15),
    headboard=m_fabric('Linen', '#b7ab96', 0.9, 900, 0.25, 0.05),
    duvet=m_waffle('Duvet', '#eeeeeb'),
    pillowwhite=m_fabric('PillowWhite', '#f1f1ef', 0.8, 500, 0.1, 0.4),
    green_boucle=m_fabric('GreenBoucle', '#1f3a26', 0.95, 600, 0.9, 0.05),
    knit=m_knit('Knit', '#14291a'),
    velvet=m_fabric('Velvet', '#323a1f', 0.6, 800, 0.15, 0.12),
    greypillow=m_fabric('GreyPillow', '#7f7c77', 0.9, 600, 0.3, 0.05),
    cream=m_waffle('CreamThrow', '#9d978d'),
    accentpillow=m_waffle('Accent', '#bdb3a2'),
    hammered=m_hammered(),
    pot=mat('Pot', '#2b2b2b', 0.6),
    terracotta=mat('Ceramic', '#efede8', 0.3),
    soil=mat('Soil', '#2d2219', 1.0),
    leaf=m_leaf('Leaf', '#2f5a24', '#5f8a3a'),
    leaf_plant=m_leaf('LeafPlant', '#3c6a2e', '#6f9a45'),
    oakleaf=m_leaf('OakLeaf', '#33521f', '#6c8c35'),
    bark=mat('Bark', '#3d352d', 0.95),
    grass=mat('Grass', '#4f7a2a', 0.9),
    paver=m_planks('Paver', '#8c8c88', '#7d7d78', 0.4, 0.2, 0.85, gap='#5a5a56', grain=False),
    fence=m_planks('Fence', '#6b5440', '#5e4836', 0.14, 3.0, 0.9, axis='y', gap='#3a2e22', grain=True),
    mirror=mat('Mirror', '#ffffff', 0.02, 1.0),
    bulb=mat_emit('Bulb', '#ffcf8a', 25),
    canlight=mat_emit('CanLight', '#fff1dc', 30),
    neon=mat_emit('Neon', '#e9fbff', 18),
    roof=mat('Roof', '#3b3c3e', 0.8),
    concrete=mat('Concrete', '#8f8f8b', 0.85),
    screen=mat_image('TVScreen', TEX + '/tv.jpg', 0.1, 0.25, 0.6),
    rug=mat_image('Rug', TEX + '/rug.jpg', 0.95),
)
for k, f in [('metro', 'art_metro'), ('arch', 'art_arch'), ('gold1', 'art_gold1'), ('gold2', 'art_gold2'), ('swirl', 'art_swirl')]:
    M['art_' + k] = mat_image('Art_' + k, f'{TEX}/{f}.jpg', 0.6 if 'gold' not in k else 0.35)

# ============================================================ ARCHITECTURE
def wall(name, axis, fixed, a0, a1, t, h, openings, material, coll='House', z0=0.0):
    """axis='x': wall runs along x at y=fixed. openings: (start, end, bottom, top) along the run."""
    pieces = []
    cur = a0
    ops = sorted(openings)
    def seg(s, e, zb, zt):
        if e - s < 1e-4 or zt - zb < 1e-4:
            return
        c = (s + e) / 2; L = e - s
        if axis == 'x':
            pieces.append(box(name, (L, t, zt - zb), (c, fixed, z0 + (zb + zt) / 2), material, coll=coll))
        else:
            pieces.append(box(name, (t, L, zt - zb), (fixed, c, z0 + (zb + zt) / 2), material, coll=coll))
    for s, e, zb, zt in ops:
        seg(cur, s, 0, h); seg(s, e, 0, zb); seg(s, e, zt, h); cur = e
    seg(cur, a1, 0, h)
    return pieces

def baseboard(axis, fixed, a0, a1, side, gaps=()):
    cur = a0
    for s, e in sorted(gaps) + [(a1, a1)]:
        if s - cur > 0.02:
            c = (cur + s) / 2; L = s - cur
            if axis == 'x':
                box('Base', (L, 0.015, 0.1), (c, fixed + side * 0.0075, 0.05), M['trim'])
            else:
                box('Base', (0.015, L, 0.1), (fixed + side * 0.0075, c, 0.05), M['trim'])
        cur = e

def casing(axis, fixed, s, e, top, side, w=0.075, depth=0.02, bottom=0.0):
    """door/window trim on one face. side=+1/-1 direction of the face normal."""
    off = fixed + side * depth / 2
    if axis == 'x':
        box('Casing', (w, depth, top - bottom), (s - w / 2, off, (top + bottom) / 2), M['trim'])
        box('Casing', (w, depth, top - bottom), (e + w / 2, off, (top + bottom) / 2), M['trim'])
        box('Casing', (e - s + 2 * w, depth, w), ((s + e) / 2, off, top + w / 2), M['trim'])
        if bottom > 0:
            box('Casing', (e - s + 2 * w, depth * 2, 0.04), ((s + e) / 2, off, bottom - 0.02), M['trim'])
    else:
        box('Casing', (depth, w, top - bottom), (off, s - w / 2, (top + bottom) / 2), M['trim'])
        box('Casing', (depth, w, top - bottom), (off, e + w / 2, (top + bottom) / 2), M['trim'])
        box('Casing', (depth, e - s + 2 * w, w), (off, (s + e) / 2, top + w / 2), M['trim'])
        if bottom > 0:
            box('Casing', (depth * 2, e - s + 2 * w, 0.04), (off, (s + e) / 2, bottom - 0.02), M['trim'])

LIV_DOOR = (1.44, 3.29)   # y range of living French doors (east wall)  [measured p05]
BED_DOOR = (5.02, 6.85)   # [measured p01/p06]
DOOR_TOP = 2.05
KIT_WIN = (1.02, 1.60)    # x range, south wall, z 1.18..2.08 [p02]
YL = 4.16                 # living north wall (inner face)
YB = 4.28                 # bedroom south wall (inner face)
XJ = 1.16                 # jog wall with the white door, right of the fridge
YJ = 2.74                 # fridge alcove north side
JOG_DOOR = (2.98, 3.80)
XBW = 3.45                # bedroom west wall
CLOSET = (5.75, 7.35)
BED_IN = (4.45, 5.25)
T_IN, T_OUT = 0.03, 0.17
east_ops = [(LIV_DOOR[0], LIV_DOOR[1], 0, DOOR_TOP), (BED_DOOR[0], BED_DOOR[1], 0, DOOR_TOP)]
wall('WallE_in', 'y', X1 - T_IN / 2 + 0.03, 0, Y1, T_IN, H, east_ops, M['wall'])
wall('WallE_out', 'y', X1 + 0.03 + T_OUT / 2, -T_OUT, Y1 + T_OUT, T_OUT, H + 0.35, east_ops, M['siding'])
wall('WallW_in', 'y', -T_IN / 2, 0, YJ, T_IN, H, [], M['wall'])
wall('WallW_out', 'y', -T_OUT / 2 - T_IN, -T_OUT, Y1 + T_OUT, T_OUT, H + 0.35, [], M['siding'])
south_ops = [(KIT_WIN[0], KIT_WIN[1], 1.18, 2.08)]
wall('WallS_in', 'x', -T_IN / 2, 0, X1, T_IN, H, south_ops, M['wall'])
wall('WallS_out', 'x', -T_OUT / 2 - T_IN, -T_OUT, X1 + T_OUT, T_OUT, H + 0.35, south_ops, M['siding'])
wall('WallN_in', 'x', Y1 + T_IN / 2, 0, X1, T_IN, H, [], M['wall'])
wall('WallN_out', 'x', Y1 + T_OUT / 2 + T_IN, -T_OUT, X1 + T_OUT, T_OUT, H + 0.35, [], M['siding'])
# fridge alcove + jog wall (white door right next to the fridge)
wall('Alcove', 'x', YJ + 0.06, 0, XJ - 0.121, 0.12, H, [], M['wall'])
wall('Jog', 'y', XJ - 0.06, YJ, Y1, 0.12, H, [(JOG_DOOR[0], JOG_DOOR[1], 0, 2.03)], M['wall'])
# living north wall / bedroom south wall (TV wall) with hall opening at its west end
wall('Part_LB', 'x', (YL + YB) / 2, 2.3, X1, YB - YL, H, [], M['wall'])
wall('HallE', 'y', 2.3 + 0.06, YB, Y1, 0.12, H, [], M['wall'])
wall('Part_Bed', 'y', XBW - 0.06, YB, Y1, 0.12, H, [(BED_IN[0], BED_IN[1], 0, 2.03), (CLOSET[0], CLOSET[1], 0, 2.03)], M['wall'])
box('HallBack', (1.2, 0.05, H), (1.75, Y1 - 0.3, H / 2), M['wall'])

def lap_siding(y_a, y_b, z_a, z_b):
    """Real overlapping lap boards on the deck-side wall so the courses catch light like the photo."""
    xo = X1 + 0.03 + T_OUT
    k = 0
    while z_a + k * 0.2 < z_b - 0.01:
        z = z_a + k * 0.2
        box('Lap', (0.016, y_b - y_a, 0.208), (xo + 0.006, (y_a + y_b) / 2, z + 0.1), M['siding'], rot=(0, math.radians(-3.5), 0))
        k += 1

for (ya_, yb2_) in ((-0.17, LIV_DOOR[0] - 0.09), (LIV_DOOR[1] + 0.09, BED_DOOR[0] - 0.09), (BED_DOOR[1] + 0.09, Y1 + 0.17)):
    lap_siding(ya_, yb2_, -0.4, 2.46)
for dr_ in (LIV_DOOR, BED_DOOR):
    lap_siding(dr_[0] - 0.09, dr_[1] + 0.09, DOOR_TOP + 0.1, 2.46)

box('Floor', (X1, Y1, 0.04), (X1 / 2, Y1 / 2, -0.02), M['floor'])
box('Ceiling', (X1 + 0.1, Y1 + 0.1, 0.04), (X1 / 2, Y1 / 2, H + 0.02), M['ceiling'])

baseboard('x', 0.0, 0, X1, +1)
baseboard('x', YL, 2.3, X1, -1)
baseboard('x', YB, XBW, X1, +1)
baseboard('x', Y1, XBW, X1, -1)
baseboard('y', X1, 0, Y1, -1, [LIV_DOOR, BED_DOOR])
baseboard('y', 0.0, 0, YJ, +1)
baseboard('y', XJ, YJ, YL + 1.0, +1, [JOG_DOOR])
baseboard('y', XBW, YB, Y1, +1, [CLOSET, BED_IN])

casing('y', X1, *LIV_DOOR, DOOR_TOP, -1)
casing('y', X1, *BED_DOOR, DOOR_TOP, -1)
casing('x', 0.0, *KIT_WIN, 2.08, +1, bottom=1.18)
casing('y', XJ, *JOG_DOOR, 2.03, +1)
casing('y', XBW, *CLOSET, 2.03, +1)
casing('y', XBW, *BED_IN, 2.03, +1)

# ---- French doors (two leaves; living right leaf can swing open)
def french_leaf(name, hinge, width, swing_sign, open_deg, active):
    """One French-door leaf: white slab with a full glass lite in a raised moulding. Hardware only on the active leaf.
    hinge: (x,y) on east wall line; leaf extends along +y*sign from hinge. Local +x = outside (deck)."""
    piv = empty(name + '_hinge', (hinge[0], hinge[1], 0))
    d = swing_sign
    parts = []
    th, ht = 0.045, DOOR_TOP - 0.012
    st, rt, rb = 0.135, 0.15, 0.27          # stile width, top rail, bottom rail
    cy = d * width / 2
    gw, gz0, gz1 = width - 2 * st, rb, ht - rt
    parts.append(box(name + '_stile1', (th, st, ht), (0, d * st / 2, ht / 2), M['white'], 0.003))
    parts.append(box(name + '_stile2', (th, st, ht), (0, d * (width - st / 2), ht / 2), M['white'], 0.003))
    parts.append(box(name + '_rail_t', (th * 0.98, gw, rt), (0, cy, ht - rt / 2), M['white']))
    parts.append(box(name + '_rail_b', (th * 0.98, gw, rb), (0, cy, rb / 2), M['white']))
    # raised lite frame (both faces)
    mw, md = 0.034, 0.014
    for sx in (-1, 1):
        xo = sx * (th / 2 + md / 2 - 0.002)
        parts.append(box(name + '_lite', (md, gw + 0.02, mw), (xo, cy, gz1 - mw / 2 + 0.01), M['white'], 0.005))
        parts.append(box(name + '_lite', (md, gw + 0.02, mw), (xo, cy, gz0 + mw / 2 - 0.01), M['white'], 0.005))
        for e in (-1, 1):
            parts.append(box(name + '_lite', (md, mw, gz1 - gz0 + 0.02 - 2 * mw), (xo, cy + e * (gw / 2 + 0.01 - mw / 2), (gz0 + gz1) / 2), M['white'], 0.005))
    parts.append(plane(name + '_glass', gz1 - gz0, gw, (0, cy, (gz0 + gz1) / 2), (0, math.pi / 2, 0), M['doorglass']))
    # raised blind cassette at the top of the glass, seen from inside
    parts.append(box(name + '_blind', (0.012, gw - 0.07, 0.035), (-0.008, cy, gz1 - 0.05), M['white']))
    # hinges on the jamb edge
    for hz in (0.25, 1.0, 1.8):
        parts.append(box(name + '_hinge', (0.012, 0.03, 0.1), (th / 2 + 0.004, d * 0.004, hz), mat('HingeM', '#cfcfcf', 0.3, 1.0)))
    if active:
        hy = d * (width - st / 2)
        blk = M['black']
        for sx in (-1, 1):
            xo = sx * (th / 2)
            parts.append(box(name + '_rose', (0.012, 0.062, 0.062), (xo + sx * 0.006, hy, 0.95), blk, 0.004))
            parts.append(cyl(name + '_stem', 0.011, 0.045, (xo + sx * 0.03, hy, 0.95), blk, 16, rot=(0, math.pi / 2, 0)))
            parts.append(box(name + '_lever', (0.016, 0.125, 0.022), (xo + sx * 0.05, hy - d * 0.05, 0.95), blk, 0.005))
        # deadbolt: round keypad outside, square thumb-turn plate inside
        parts.append(cyl(name + '_keypad', 0.036, 0.022, (th / 2 + 0.011, hy, 1.17), blk, 32, rot=(0, math.pi / 2, 0), bevel=0.004))
        parts.append(cyl(name + '_keyring', 0.024, 0.004, (th / 2 + 0.024, hy, 1.17), mat('KeyRing', '#3a3a3c', 0.3, 0.8), 32, rot=(0, math.pi / 2, 0)))
        parts.append(box(name + '_turnplate', (0.014, 0.066, 0.066), (-th / 2 - 0.007, hy, 1.17), blk, 0.005))
        parts.append(box(name + '_turn', (0.02, 0.014, 0.04), (-th / 2 - 0.02, hy, 1.17), blk, 0.003))
    else:
        # astragal strip where the leaves meet
        parts.append(box(name + '_astragal', (0.016, 0.04, ht), (th / 2 + 0.006, d * (width - 0.005), ht / 2), M['white'], 0.003))
    parent(parts, piv)
    piv.rotation_euler = (0, 0, math.radians(open_deg))
    return piv


def french_pair(name, y0, y1, open_right=0):
    xm = X1 + 0.145
    w = (y1 - y0) / 2
    # white jamb lining the opening through the wall
    for yy, sg_ in ((y0, 1), (y1, -1)):
        box(name + '_jamb', (T_OUT + 0.03, 0.012, DOOR_TOP), (X1 + 0.03 + (T_OUT + 0.03) / 2 - 0.03, yy + sg_ * 0.006 - sg_ * 0.012, DOOR_TOP / 2), M['white'])
    box(name + '_jambtop', (T_OUT + 0.03, y1 - y0, 0.012), (X1 + 0.03 + (T_OUT + 0.03) / 2 - 0.03, (y0 + y1) / 2, DOOR_TOP + 0.006), M['white'])
    french_leaf(name + 'L', (xm, y0), w, +1, 0, False)          # south leaf: fixed, no hardware
    french_leaf(name + 'R', (xm, y1), w, -1, open_right, True)   # north leaf: lever + deadbolt
    box(name + '_threshold', (0.25, y1 - y0, 0.02), (X1, (y0 + y1) / 2, 0.01), M['white'])
    # exterior: dark sill + charcoal casing around the opening
    ext = mat('ExtTrim', '#2b2d30', 0.6)
    xo = X1 + 0.03 + T_OUT + 0.012
    box(name + '_sill', (0.1, y1 - y0 + 0.2, 0.05), (xo + 0.02, (y0 + y1) / 2, -0.025), ext)
    for yy in (y0 - 0.045, y1 + 0.045):
        box(name + '_extcase', (0.024, 0.09, DOOR_TOP + 0.09), (xo, yy, (DOOR_TOP + 0.09) / 2), ext)
    box(name + '_extcase', (0.024, y1 - y0 + 0.18, 0.09), (xo, (y0 + y1) / 2, DOOR_TOP + 0.045), ext)


french_pair('LivDoor', *LIV_DOOR, open_right=0)
french_pair('BedDoor', *BED_DOOR, open_right=0)

# ---- interior 6-panel doors
def panel_door(name, axis, fixed, s, e, side, open_deg=0, hinge_at_s=True):
    """Moulded six-panel interior door (recessed panels with raised fields) and a black lever handle."""
    w = e - s; ht = 2.02
    hx = s if hinge_at_s else e
    piv = empty(name, (hx, fixed, 0) if axis == 'x' else (fixed, hx, 0))
    sg = 1 if hinge_at_s else -1
    core = 0.03; prot = 0.007
    parts = [box(name + '_core', (w - 0.01, core, ht), (sg * w / 2, 0, ht / 2), M['white'])]
    stile, mull = 0.115, 0.1
    pw = (w - 0.01 - 2 * stile - mull) / 2
    rows = [(0.2, 0.83), (1.07, 1.58), (1.7, 1.89)]
    zcuts = [0.0] + [v for r in rows for v in r] + [ht]
    for f in (-1, 1):
        yo = f * (core / 2 + prot / 2)
        # stiles + centre mullion
        for xc, ww in ((stile / 2, stile), (w - 0.01 - stile / 2, stile), ((w - 0.01) / 2, mull)):
            parts.append(box(name + '_stile', (ww, prot, ht), (sg * (xc + 0.005), yo, ht / 2), M['white'], 0.002))
        # rails between panel rows
        for k in range(0, len(zcuts), 2):
            z0, z1 = zcuts[k], zcuts[k + 1]
            for c in (0, 1):
                xc = stile + pw / 2 + c * (pw + mull)
                parts.append(box(name + '_rail', (pw + 0.002, prot, z1 - z0), (sg * (xc + 0.005), yo, (z0 + z1) / 2), M['white']))
        # raised field inside each recessed panel
        for (z0, z1) in rows:
            for c in (0, 1):
                xc = stile + pw / 2 + c * (pw + mull)
                parts.append(box(name + '_field', (pw - 0.07, prot * 0.9, z1 - z0 - 0.07), (sg * (xc + 0.005), f * (core / 2 + prot * 0.4), (z0 + z1) / 2), M['white'], 0.006, 3))
        hxl = sg * (w - 0.07)
        parts.append(box(name + '_rose', (0.06, 0.01, 0.06), (hxl, f * (core / 2 + prot + 0.005), 0.95), M['black'], 0.004))
        parts.append(cyl(name + '_stem', 0.01, 0.04, (hxl, f * (core / 2 + prot + 0.025), 0.95), M['black'], 16, rot=(math.pi / 2, 0, 0)))
        parts.append(box(name + '_lever', (0.125, 0.015, 0.02), (hxl - sg * 0.05, f * (core / 2 + prot + 0.045), 0.95), M['black'], 0.004))
    parent(parts, piv)
    rz = 0 if axis == 'x' else math.pi / 2
    piv.rotation_euler = (0, 0, rz + math.radians(open_deg))
    return piv


panel_door('JogDoor', 'y', XJ - 0.06, *JOG_DOOR, 1, hinge_at_s=False)
panel_door('BedInDoor', 'y', XBW - 0.06, *BED_IN, 1)
for i, (a_, b_) in enumerate([(CLOSET[0], (CLOSET[0] + CLOSET[1]) / 2 + 0.03), ((CLOSET[0] + CLOSET[1]) / 2 - 0.03, CLOSET[1])]):
    panel_door(f'Closet{i}', 'y', XBW - 0.06 + (0.03 if i else -0.01), a_, b_, 1)

# kitchen window (double hung) + bath window
def window(axis, fixed, s, e, z0, z1, inside_sign):
    w = e - s
    if axis == 'y':
        box('WinFrame', (0.1, w, 0.05), (fixed, (s + e) / 2, z0 + 0.025), M['white'])
        box('WinFrame', (0.1, w, 0.05), (fixed, (s + e) / 2, z1 - 0.025), M['white'])
        box('WinFrame', (0.1, 0.05, z1 - z0), (fixed, s + 0.025, (z0 + z1) / 2), M['white'])
        box('WinFrame', (0.1, 0.05, z1 - z0), (fixed, e - 0.025, (z0 + z1) / 2), M['white'])
        box('WinMid', (0.08, w, 0.045), (fixed, (s + e) / 2, (z0 + z1) / 2), M['white'])
        box('WinGlass', (0.01, w - 0.08, z1 - z0 - 0.08), (fixed, (s + e) / 2, (z0 + z1) / 2), M['glass'])
    else:
        box('WinFrame', (w, 0.1, 0.05), ((s + e) / 2, fixed, z0 + 0.025), M['white'])
        box('WinFrame', (w, 0.1, 0.05), ((s + e) / 2, fixed, z1 - 0.025), M['white'])
        box('WinGlass', (w - 0.08, 0.01, z1 - z0 - 0.08), ((s + e) / 2, fixed, (z0 + z1) / 2), mat_glass('Frosted', '#f4f6f6', 0.35))

def window_s(s_, e_, z0, z1):
    w = e_ - s_; y = -0.08
    for (sz, loc) in [((w, 0.1, 0.05), ((s_ + e_) / 2, y, z0 + 0.025)), ((w, 0.1, 0.05), ((s_ + e_) / 2, y, z1 - 0.025)),
                      ((0.05, 0.1, z1 - z0), (s_ + 0.025, y, (z0 + z1) / 2)), ((0.05, 0.1, z1 - z0), (e_ - 0.025, y, (z0 + z1) / 2)),
                      ((w, 0.08, 0.045), ((s_ + e_) / 2, y, (z0 + z1) / 2))]:
        box('WinFrame', sz, loc, M['white'])
    box('WinGlass', (w - 0.08, 0.01, z1 - z0 - 0.08), ((s_ + e_) / 2, y, (z0 + z1) / 2), M['glass'])
window_s(*KIT_WIN, 1.18, 2.08)

# recessed can lights (living + kitchen) and HVAC grille
for (x, y) in [(2.98, 1.61), (2.99, 0.41), (1.16, 1.62), (1.15, 0.44), (1.22, 2.82), (4.8, 0.45), (4.8, 1.65), (6.6, 0.5), (4.6, 3.2), (2.2, 3.4)]:
    cyl('Can', 0.075, 0.01, (x, y, H - 0.004), M['canlight'], 32)
    cyl('CanTrim', 0.09, 0.008, (x, y, H - 0.002), M['white'], 32)
    area_light('CanL', 0.12, (x, y, H - 0.02), (0, 0, 0), 9, '#ffe9cc', 'DISK')
box('HVAC', (0.4, 0.25, 0.01), (6.07, 3.63, H - 0.005), mat('Grille', '#e8e8e6', 0.5))


# ============================================================ NEON SIGN
def neon_sign():
    fp = '/System/Library/Fonts/Supplemental/Brush Script.ttf'
    cu = bpy.data.curves.new('NeonTxt', 'FONT')
    cu.body = 'Den on Daniels'
    cu.font = bpy.data.fonts.load(fp)
    cu.size = 0.125; cu.extrude = 0.004; cu.bevel_depth = 0.0025
    cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    ob = bpy.data.objects.new('Neon', cu); link(ob)
    ob.data.materials.append(M['neon'])
    ob.location = (X1 - 0.02, sum(LIV_DOOR) / 2, 2.25)
    ob.rotation_euler = (math.pi / 2, 0, -math.pi / 2)
    box('NeonBack', (0.008, 0.6, 0.16), (X1 - 0.012, sum(LIV_DOOR) / 2, 2.25), mat_glass('Acrylic', '#ffffff', 0.15))
    area_light('NeonGlow', 0.5, (X1 - 0.1, sum(LIV_DOOR) / 2, 2.25), (0, -math.pi / 2, 0), 3, '#dff6ff', size_y=0.15)
neon_sign()
box('SwitchPlate', (0.008, 0.12, 0.12), (X1 - 0.004, LIV_DOOR[0] - 0.42, 1.2), mat('SwitchM', '#3c4139', 0.4), 0.004)
for dy_ in (-0.025, 0.025):
    box('Switch', (0.012, 0.03, 0.06), (X1 - 0.006, LIV_DOOR[0] - 0.42 + dy_, 1.2), mat('SwitchM2', '#2f332d', 0.3), 0.003)
cyl('Smoke', 0.065, 0.03, (6.3, 2.9, H - 0.015), M['white'], 32, bevel=0.008)

# ============================================================ FURNITURE / EXTERIOR / LIGHT
import furniture, exterior
furniture.build(M, X1, H, Y1)
exterior.build(M, X1, Y1, H)
exterior.sky_and_sun(elev_deg=33, az_deg=-28, strength=7.5)
bpy.context.scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.9
# soft photographic fill (what a real-estate shooter's bounce flash / HDR brings), invisible to camera
def fill(name, size, sy, loc, energy):
    o = area_light(name, size, loc, (0, 0, 0), energy, '#fff6ea', size_y=sy)
    o.visible_camera = False; o.visible_glossy = False
fill('FillBed', 3.0, 2.6, (5.5, 5.95, H - 0.08), 255)
fill('FillLiv', 3.2, 3.2, (5.5, 2.1, H - 0.08), 255)
fill('FillKit', 2.2, 2.4, (1.6, 1.4, H - 0.08), 205)
fill('FillHall', 1.0, 2.0, (1.75, 5.5, H - 0.08), 40)
# light portals in openings help Cycles sample the sky indoors
for (y0, y1) in (LIV_DOOR, BED_DOOR):
    area_light('Portal', y1 - y0, (X1 + 0.12, (y0 + y1) / 2, DOOR_TOP / 2), (0, math.pi / 2, 0), 1, size_y=DOOR_TOP, portal=True)
area_light('PortalWin', 0.58, (sum(KIT_WIN) / 2, -0.05, 1.63), (-math.pi / 2, 0, 0), 1, size_y=0.9, portal=True)

# ============================================================ RENDER SETTINGS
scn.render.engine = 'CYCLES'
cy = scn.cycles
cy.device = 'GPU'
try:
    prefs = bpy.context.preferences.addons['cycles'].preferences
    prefs.compute_device_type = 'METAL'
    prefs.get_devices()
    for d in prefs.devices:
        d.use = True
except Exception as e:
    print('GPU setup', e)
cy.samples = 96
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.02
cy.use_denoising = True
cy.max_bounces = 8; cy.diffuse_bounces = 4; cy.glossy_bounces = 4; cy.transmission_bounces = 8; cy.transparent_max_bounces = 16
cy.sample_clamp_indirect = 8
cy.caustics_reflective = False; cy.caustics_refractive = False
scn.view_settings.view_transform = 'AgX'
try:
    scn.view_settings.look = 'AgX - Punchy'
except Exception:
    pass
scn.view_settings.exposure = 0.6
scn.render.resolution_x = 1080; scn.render.resolution_y = 1920
scn.render.fps = 30
scn.render.film_transparent = False
bpy.ops.wm.save_as_mainfile(filepath=lib.ROOT + '/house.blend')
print('SAVED house.blend', len(bpy.data.objects), 'objects')
