"""Deck, shell, roof, yard, live oaks, sky + sun."""
import bpy, bmesh, math, random
from mathutils import Vector, Euler, Matrix
from lib import *
import lib

R = random.Random(23)
G = -2.95  # ground z


def deck(M, X1, Y1):
    DZ = -0.19                       # deck surface sits a step below the apartment floor (measured from the photos)
    x0, x1, y0, y1 = X1 + 0.2, X1 + 2.0, -0.75, Y1 + 0.3
    box('DeckFloor', (x1 - x0, y1 - y0, 0.05), ((x0 + x1) / 2, (y0 + y1) / 2, DZ - 0.025), M['deck'])
    box('DeckRim', (0.05, y1 - y0, 0.25), (x1, (y0 + y1) / 2, DZ - 0.15), M['deck'])
    box('DeckRim', (x1 - x0, 0.05, 0.25), ((x0 + x1) / 2, y1, DZ - 0.15), M['deck'])
    box('DeckStepBand', (0.03, y1 - y0, -DZ + 0.02), (x0 + 0.015, (y0 + y1) / 2, DZ / 2), mat('ExtTrim', '#2b2d30', 0.6))
    col_m = mat('Column', '#3d3f42', 0.85)
    for y in (y0 + 0.3, 3.6, y1 - 0.3):
        box('Column', (0.38, 0.38, -G - 0.3 + DZ), (x1 - 0.2, y, G + (-G - 0.3 + DZ) / 2), col_m, 0.01)
    for k in range(int((y1 - y0) / 0.4)):
        box('Joist', (x1 - x0, 0.05, 0.2), ((x0 + x1) / 2, y0 + 0.2 + k * 0.4, DZ - 0.16), M['deck'])
    rail_h = 1.0
    rw = M['railwood']
    def rail(axis, fixed, a0, a1):
        L = a1 - a0; c = (a0 + a1) / 2
        if axis == 'y':
            box('RailCap', (0.14, L, 0.038), (fixed, c, DZ + rail_h), rw, 0.004)
            box('RailTop', (0.04, L, 0.09), (fixed - 0.035, c, DZ + rail_h - 0.07), rw)
            box('RailBot', (0.04, L, 0.09), (fixed - 0.035, c, DZ + 0.12), rw)
        else:
            box('RailCap', (L, 0.14, 0.038), (c, fixed, DZ + rail_h), rw, 0.004)
            box('RailTop', (L, 0.04, 0.09), (c, fixed - 0.035, DZ + rail_h - 0.07), rw)
            box('RailBot', (L, 0.04, 0.09), (c, fixed - 0.035, DZ + 0.12), rw)
        n = int(L / 0.13)
        for k in range(n + 1):
            t = a0 + k * L / n
            if axis == 'y':
                box('Baluster', (0.035, 0.035, rail_h - 0.06), (fixed, t, DZ + (rail_h - 0.02) / 2 + 0.02), rw)
            else:
                box('Baluster', (0.035, 0.035, rail_h - 0.06), (t, fixed, DZ + (rail_h - 0.02) / 2 + 0.02), rw)
        npost = max(1, int(L / 1.9))
        for k in range(npost + 1):
            t = a0 + k * L / npost
            p = (fixed, t) if axis == 'y' else (t, fixed)
            box('RailPost', (0.09, 0.09, rail_h + 0.3), (p[0], p[1], DZ + (rail_h + 0.3) / 2 - 0.3), rw)
    rail('y', x1 - 0.03, y0 + 0.03, y1 - 0.03)
    rail('x', y1 - 0.03, x0, x1 - 0.03)
    rail('x', y0 + 0.03, x0, x1 - 0.03)
    for k in range(15):
        z = DZ - 0.2 - k * 0.185
        box('Tread', (1.0, 0.28, 0.04), (x0 + 1.15, y0 - 0.15 - k * 0.25, z), M['deck'])
    # two rope lounge chairs between the doors, backs to the wall, with a side table and snake plant between
    for y in (3.66, 4.76):
        deck_chair(M, X1 + 0.72, y, -math.pi / 2, DZ)
    tx, ty = X1 + 0.6, 4.21
    blk = M['black']
    box('DeckTableTop', (0.42, 0.42, 0.02), (tx, ty, DZ + 0.46), blk, 0.004)
    box('DeckTableShelf', (0.38, 0.38, 0.015), (tx, ty, DZ + 0.16), blk, 0.003)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box('DeckTableLeg', (0.02, 0.02, 0.46), (tx + sx * 0.19, ty + sy * 0.19, DZ + 0.23), blk)
    cyl('DeckPot', 0.085, 0.15, (tx, ty, DZ + 0.47 + 0.075), mat('DeckPotM', '#e9e7e2', 0.5), 28, r2=0.1, bevel=0.006)
    bm = bmesh.new()
    for i in range(8):
        a = R.uniform(0, 2 * math.pi); r = R.uniform(0, 0.04)
        h = R.uniform(0.35, 0.72) if i else 0.78; w = 0.05
        tilt = R.uniform(-0.12, 0.12)
        base = Vector((tx + r * math.cos(a), ty + r * math.sin(a), DZ + 0.6))
        dd = Vector((math.cos(a + 1.3), math.sin(a + 1.3), 0)) * w / 2
        top = base + Vector((tilt * h, tilt * h * 0.6, h))
        v = [bm.verts.new(base - dd * 0.6), bm.verts.new(base + dd * 0.6), bm.verts.new(base + (top - base) * 0.6 + dd), bm.verts.new(top), bm.verts.new(base + (top - base) * 0.6 - dd)]
        bm.faces.new(v)
    sn = from_bm('DeckSnake', bm, mat('SnakeLeaf', '#2f5a34', 0.45))
    sn.modifiers.new('solid', 'SOLIDIFY').thickness = 0.004
    # black cage wall lanterns with a bare bulb, beside each door
    for y in (0.95, 4.55, 7.3):
        lantern(M, X1 + 0.03 + 0.17, y, 1.93)


def deck_chair(M, x, y, rz, dz=0.0):
    """Black steel sled-frame lounge chair: rope-wrapped back and sides, teak arm caps, grey cushions. Back at local -y."""
    piv = empty('Chair', (x, y, dz))
    piv.rotation_euler = (0, 0, rz)
    blk = M['black']; t = 0.025
    teak = mat('Teak', '#b07c45', 0.5)
    cush = mat('ChairCush', '#55585c', 0.9)
    rope = mat('Rope', '#26282a', 0.8)
    W, Dp, ah = 0.66, 0.7, 0.6            # width, depth, arm height
    yb, yf = -Dp / 2, Dp / 2
    parts = []
    for sx in (-1, 1):
        xs = sx * (W / 2 - t / 2)
        # sled loop: floor runner, front post, arm rail, back post (raked)
        parts.append(box('ChFloor', (t, Dp, t), (xs, 0, t / 2), blk))
        parts.append(box('ChFront', (t, t, ah), (xs, yf - t / 2, ah / 2), blk))
        parts.append(box('ChArmRail', (t, Dp, t), (xs, 0, ah - t / 2), blk))
        parts.append(box('ChBackPost', (t, t, 0.82), (xs, yb + 0.02, 0.41), blk, rot=(math.radians(-8), 0, 0)))
        parts.append(box('ChArmCap', (0.055, Dp - 0.06, 0.022), (xs, 0.04, ah + 0.011), teak, 0.005))
        parts.append(box('ChSeatRail', (t * 0.8, Dp - 0.05, t * 0.8), (xs, 0, 0.27), blk))
        # rope strands down each side, arm rail to seat rail
        for k in range(22):
            yy = yb + 0.06 + k * (Dp - 0.12) / 21
            parts.append(cyl('ChRope', 0.0045, ah - 0.3, (xs, yy, 0.27 + (ah - 0.3) / 2), rope, 6))
    parts.append(box('ChBackTop', (W, t, t), (0, yb - 0.035, 0.81), blk))
    parts.append(box('ChFrontBar', (W, t, t), (0, yf - t / 2, 0.27), blk))
    parts.append(box('ChBackBar', (W, t, t), (0, yb + 0.03, 0.27), blk))
    for k in range(30):
        xx = -W / 2 + 0.03 + k * (W - 0.06) / 29
        parts.append(cyl('ChRopeB', 0.0045, 0.55, (xx, yb - 0.0, 0.54), rope, 6, rot=(math.radians(-8), 0, 0)))
    parts.append(cushion('ChairSeat', (W - 0.08, Dp - 0.12, 0.11), (0, 0.03, 0.335), cush, puff=0.25))
    parts.append(cushion('ChairBack', (W - 0.1, 0.42, 0.1), (0, yb + 0.12, 0.56), cush, rot=(math.radians(76), 0, 0), puff=0.3))
    parent(parts, piv)


def shell(M, X1, Y1, H):
    # lower storey (garage) exterior
    for (sz, loc) in [((X1 + 0.34, 0.17, -G), (X1 / 2, -0.085, G / 2)), ((X1 + 0.34, 0.17, -G), (X1 / 2, Y1 + 0.085, G / 2)),
                      ((0.17, Y1, -G), (-0.085, Y1 / 2, G / 2)), ((0.17, Y1, -G), (X1 + 0.115, Y1 / 2, G / 2))]:
        box('LowerWall', sz, loc, M['siding'])
    box('FloorBand', (X1 + 0.4, Y1 + 0.4, 0.25), (X1 / 2, Y1 / 2, -0.15), M['soffit'])
    box('GarageDoor', (0.05, 2.6, 2.2), (X1 + 0.21, 2.2, G + 1.1), mat('GarageDoorM', '#e9e9e6', 0.5), 0.01)
    # gable roof, ridge along y
    ov = 0.55
    ridge_z = H + 1.9
    eave_z = H + 0.3
    for side in (-1, 1):
        xe = -ov if side < 0 else X1 + ov
        xr = X1 / 2
        L = math.hypot(xr - xe, ridge_z - eave_z)
        ang = math.atan2(ridge_z - eave_z, abs(xr - xe))
        cx, cz = (xr + xe) / 2, (ridge_z + eave_z) / 2
        box('Roof', (L + 0.05, Y1 + 2 * ov, 0.16), (cx, Y1 / 2, cz), M['roof'], rot=(0, side * ang, 0))
        box('Fascia', (0.04, Y1 + 2 * ov, 0.22), (xe, Y1 / 2, eave_z - 0.04), M['soffit'])
    box('Soffit', (ov, Y1 + 2 * ov, 0.02), (X1 + ov / 2, Y1 / 2, eave_z - 0.1), M['soffit'])
    # deep porch eave over the deck doors, like the listing
    box('PorchSoffit', (1.3, Y1 + 0.9, 0.05), (X1 + 0.2 + 0.65, Y1 / 2, 2.5), M['soffit'])
    for k in range(13):
        box('SoffitRib', (0.012, Y1 + 0.9, 0.012), (X1 + 0.25 + k * 0.1, Y1 / 2, 2.47), M['soffit'])
    box('PorchFascia', (0.04, Y1 + 0.9, 0.2), (X1 + 1.52, Y1 / 2, 2.56), mat('FasciaM', '#8a8478', 0.5))
    box('PorchGutter', (0.1, Y1 + 0.9, 0.09), (X1 + 1.58, Y1 / 2, 2.6), mat('FasciaM', '#8a8478', 0.5), 0.01)
    box('Soffit', (ov, Y1 + 2 * ov, 0.02), (-ov / 2, Y1 / 2, eave_z - 0.1), M['soffit'])
    # gable end walls (triangles) with siding
    for yy in (-0.085, Y1 + 0.085):
        bm = bmesh.new()
        v = [bm.verts.new((-0.17, yy, H + 0.35)), bm.verts.new((X1 + 0.17, yy, H + 0.35)), bm.verts.new((X1 / 2, yy, ridge_z))]
        bm.faces.new(v)
        g = from_bm('Gable', bm, M['siding'])
        g.modifiers.new('sol', 'SOLIDIFY').thickness = 0.17
    # gutter/downspout
    cyl('Downspout', 0.04, -G + H, (X1 + 0.3, Y1 + 0.2, (G + H) / 2), mat('Gutter', '#1e1f20', 0.4), 12)


def yard(M):
    gm = bpy.data.materials.new('GrassVar'); nt, b = lib._bsdf(gm)
    n = node(nt, 'ShaderNodeTexNoise', Scale=0.4, Detail=8)
    cr = node(nt, 'ShaderNodeValToRGB')
    cr.color_ramp.elements[0].color = srgb('#3f6a22'); cr.color_ramp.elements[1].color = srgb('#7a9a3c')
    nt.links.new(n.outputs['Fac'], cr.inputs[0]); nt.links.new(cr.outputs[0], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.95
    fine = node(nt, 'ShaderNodeTexNoise', Scale=300.0)
    bump(nt, b, fine.outputs['Fac'], 0.6, 0.02)
    box('Ground', (160, 160, 0.1), (5, 4, G - 0.05), gm)
    box('Pavers', (9, 7, 0.04), (13.5, 2.5, G + 0.01), M['paver'])
    box('Mulch', (1.5, 8.6, 0.05), (-0.9, 4.3, G + 0.02), M['soil'])
    # wood privacy fence on a loop
    for (a, b_, fixed, axis) in [(-12, 22, -10, 'x'), (-12, 22, 20, 'x'), (-10, 20, -12, 'y'), (-10, 20, 24, 'y')]:
        L = b_ - a
        if axis == 'x':
            box('Fence', (L, 0.04, 1.85), ((a + b_) / 2, fixed, G + 0.92), M['fence'])
        else:
            box('Fence', (0.04, L, 1.85), (fixed, (a + b_) / 2, G + 0.92), M['fence'])
    # white vinyl privacy fence along the side yard, as seen past the railing
    box('VinylFence', (0.05, 26, 1.85), (16.5, 4, G + 0.92), mat('Vinyl', '#dcdcd8', 0.5))
    # neighbour houses (simple, distant)
    nb = mat('Neighbour', '#857f73', 0.85)
    for (x, y, w, d, h) in [(30, -4, 10, 9, 5.5), (32, 14, 11, 9, 6), (-22, 10, 10, 12, 6), (8, -24, 12, 9, 6)]:
        box('Neighbour', (w, d, h), (x, y, G + h / 2), nb)
        box('NeighbourRoof', (w + 1, d + 1, 0.3), (x, y, G + h + 0.15), M['roof'])


def live_oak(M, name, base, height, spread, n_clusters=26, leaves_per=1300, seed=0):
    rnd = random.Random(seed)
    bx, by = base
    trunk_h = height * 0.38
    cyl(name + '_trunk', 0.32 * spread / 7, trunk_h, (bx, by, G + trunk_h / 2), M['bark'], 16, r2=0.22 * spread / 7)
    clusters = []
    for k in range(n_clusters):
        a = rnd.uniform(0, 2 * math.pi) if k else 0
        r = rnd.uniform(0.25, 1.0) * spread * (0 if k == 0 else 1)
        cz = G + trunk_h + rnd.uniform(0.5, 1.0) * (height - trunk_h) * (0.85 if r > spread * 0.6 else 1.0)
        c = (bx + r * math.cos(a), by + r * math.sin(a), cz)
        clusters.append(c)
        # branch from trunk top to cluster
        top = Vector((bx, by, G + trunk_h))
        d = Vector(c) - top
        L = d.length
        if L > 0.3 and k < 6:
            br = cyl(name + '_br', 0.1 * spread / 7, L, (top + d / 2), M['bark'], 10, r2=0.03)
            br.rotation_euler = d.to_track_quat('Z', 'Y').to_euler()
        import furniture
        furniture.plant_leaves(name + f'_canopy{k}', c, leaves_per, 0.24, (spread * rnd.uniform(0.2, 0.36), spread * rnd.uniform(0.2, 0.36), height * rnd.uniform(0.08, 0.15)), M['oakleaf'], rand=rnd)


def trees(M):
    spots = [((17.0, 15.0), 13, 7, 11), ((15.5, 11.0), 14, 7, 12), ((12.0, -11.5), 12, 7, 13), ((3.0, -9.0), 11, 7, 14),
             ((-7.0, 3.0), 12, 7, 15), ((5.0, 16.5), 13, 8, 16), ((26, -16), 15, 9, 17), ((19, 20), 14, 8, 18), ((-6, 15), 12, 7, 19),
             ((30, 12), 16, 10, 20), ((16.5, 3.5), 12, 5.5, 21)]
    for i, (b, h, s, sd) in enumerate(spots):
        live_oak(M, f'Oak{i}', b, h, s, seed=sd, leaves_per=(300 if sd == 21 else 1300))
    # distant tree line all round (big leaves, cheap) so no bare horizon shows
    import furniture
    rnd = random.Random(99)
    for k in range(46):
        a = k / 46 * 2 * math.pi + rnd.uniform(-0.05, 0.05)
        r = rnd.uniform(34, 48)
        c = (5 + r * math.cos(a), 4 + r * math.sin(a), G + rnd.uniform(6, 10))
        furniture.plant_leaves(f'TreeLine{k}', c, 900, 1.1, (7, 7, 5), M['oakleaf'], rand=rnd)
        cyl(f'TreeLineTrunk{k}', 0.4, 7, (c[0], c[1], G + 3.5), M['bark'], 8)


def sky_and_sun(elev_deg=24, az_deg=-18, strength=4.0):
    scn = bpy.context.scene
    w = bpy.data.worlds.new('Sky'); scn.world = w; w.use_nodes = True
    nt = w.node_tree
    bg = nt.nodes['Background']
    sky = nt.nodes.new('ShaderNodeTexSky')
    types = [e.identifier for e in sky.bl_rna.properties['sky_type'].enum_items]
    for t in ('NISHITA', 'MULTIPLE_SCATTERING', 'SINGLE_SCATTERING', 'HOSEK_WILKIE'):
        if t in types:
            sky.sky_type = t; break
    try:
        sky.sun_disc = False
        sky.sun_elevation = math.radians(elev_deg)
        sky.sun_rotation = math.radians(90 + az_deg)
        sky.air_density = 1.0; sky.dust_density = 2.0
    except Exception:
        pass
    nt.links.new(sky.outputs[0], bg.inputs['Color'])
    bg.inputs['Strength'].default_value = 0.22
    sd = bpy.data.lights.new('Sun', 'SUN')
    sd.energy = strength; sd.angle = math.radians(1.2); sd.color = srgb('#fff0d8')[:3]
    so = bpy.data.objects.new('Sun', sd); link(so, 'Lights')
    e, a = math.radians(elev_deg), math.radians(az_deg)
    src = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
    so.rotation_euler = (-src).to_track_quat('-Z', 'Y').to_euler()
    return so


def lantern(M, xw, y, z):
    """Open rectangular black-frame lantern hanging from a wall arm. xw = wall face x; z = top of the cage."""
    blk = mat('Lantern', '#121212', 0.4)
    w, d, h = 0.15, 0.15, 0.3; t = 0.012
    cx = xw + 0.05 + d / 2
    box('LanternPlate', (0.012, 0.11, 0.26), (xw + 0.006, y, z - 0.02), blk, 0.003)
    box('LanternArm', (0.07 + d / 2, 0.014, 0.014), (xw + (0.07 + d / 2) / 2, y, z + 0.035), blk)
    box('LanternStem', (0.014, 0.014, 0.04), (cx, y, z + 0.02), blk)
    box('LanternCap', (d + 0.012, w + 0.012, 0.012), (cx, y, z), blk)
    box('LanternBase', (d, w, t), (cx, y, z - h), blk)
    for sx in (-1, 1):
        for sy in (-1, 1):
            box('LanternBar', (t, t, h), (cx + sx * (d / 2 - t / 2), y + sy * (w / 2 - t / 2), z - h / 2), blk)
    cyl('LanternSocket', 0.016, 0.05, (cx, y, z - 0.03), blk, 12)
    sphere('LanternBulb', 0.032, (cx, y, z - 0.105), mat('BulbOff', '#f2efe8', 0.25, 0.0, **{'Transmission Weight': 0.3}), scale=(1, 1, 1.25))


def build(M, X1, Y1, H):
    deck(M, X1, Y1); shell(M, X1, Y1, H); yard(M); trees(M)
