"""Furniture for the Den on Daniels rebuild. build(M) after architecture."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, Euler
from lib import *

R = random.Random(11)


def framed_art(name, w, h, loc, rot_z, material, depth=0.035, frame=None):
    """loc = centre of the front face position on the wall; rot_z: 0 faces -y... we pass explicit."""
    piv = empty(name, loc)
    piv.rotation_euler = (0, 0, rot_z)
    parts = [box(name + '_body', (w, depth, h), (0, depth / 2, 0), frame or M_['black'], 0.003)]
    parts.append(plane(name + '_img', w - (0.0 if frame is None else 0.0), h, (0, -0.0015, 0), (math.pi / 2, 0, 0), material))
    parent(parts, piv)
    return piv


def plant_leaves(name, centre, n, size, spread, material, up_bias=0.6, droop=0.0, rand=None):
    """Scatter n leaf quads in an ellipsoid; returns one mesh object."""
    rnd = rand or R
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new()
    rl = bm.faces.layers.float.new('rnd')
    for i in range(n):
        # point in ellipsoid
        while True:
            p = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)))
            if p.length <= 1:
                break
        p = Vector((p.x * spread[0], p.y * spread[1], p.z * spread[2]))
        s = size * rnd.uniform(0.7, 1.3)
        rot = Euler((rnd.uniform(-0.9, 0.9) + droop, rnd.uniform(-math.pi, math.pi), rnd.uniform(-math.pi, math.pi)))
        m = rot.to_matrix()
        corners = [Vector((-0.5 * s * 0.6, 0, 0)), Vector((0.5 * s * 0.6, 0, 0)), Vector((0.5 * s * 0.6, 0, s)), Vector((-0.5 * s * 0.6, 0, s))]
        vs = [bm.verts.new(Vector(centre) + p + m @ c) for c in corners]
        f = bm.faces.new(vs)
        r = rnd.random()
        f[rl] = r
        for l, uv in zip(f.loops, [(0, 0), (1, 0), (1, 1), (0, 1)]):
            l[uvl].uv = uv
    ob = from_bm(name, bm, material)
    # face attribute 'rnd' -> material colour variation
    return ob


def pot_plant(name, x, y, pot_r, pot_h, leaf_n, leaf_size, spread, h_off, material=None, trunk=0.0, pot_mat=None):
    cyl(name + '_pot', pot_r, pot_h, (x, y, pot_h / 2), pot_mat or M_['pot'], 40, bevel=0.005)
    cyl(name + '_soil', pot_r * 0.92, 0.01, (x, y, pot_h - 0.02), M_['soil'], 32)
    if trunk:
        cyl(name + '_trunk', 0.012, trunk, (x, y, pot_h + trunk / 2), M_['bark'], 8)
    plant_leaves(name + '_leaves', (x, y, pot_h + h_off), leaf_n, leaf_size, spread, material or M_['leaf_plant'])


def snake_plant(name, x, y, pot_r=0.08, pot_h=0.14, base_z=0.0):
    cyl(name + '_pot', pot_r, pot_h, (x, y, base_z + pot_h / 2), M_['terracotta'], 32, bevel=0.004)
    bm = bmesh.new()
    for i in range(9):
        a = R.uniform(0, 2 * math.pi); r = R.uniform(0, pot_r * 0.6)
        h = R.uniform(0.3, 0.55); w = 0.035
        tilt = R.uniform(-0.25, 0.25)
        base = Vector((x + r * math.cos(a), y + r * math.sin(a), base_z + pot_h - 0.02))
        d = Vector((math.cos(a + 1.3), math.sin(a + 1.3), 0)) * w / 2
        top = base + Vector((tilt * h * math.cos(a), tilt * h * math.sin(a), h))
        v = [bm.verts.new(base - d), bm.verts.new(base + d), bm.verts.new(base + (top - base) * 0.7 + d * 0.8), bm.verts.new(top), bm.verts.new(base + (top - base) * 0.7 - d * 0.8)]
        bm.faces.new(v)
    ob = from_bm(name + '_leaves', bm, M_['leaf_plant'])
    ob.modifiers.new('solid', 'SOLIDIFY').thickness = 0.003


# =================================================================== BEDROOM
def bedroom():
    from mathutils import noise as mnoise
    bx, by = 5.75, Y1_  # headboard centre on north wall (measured)
    bw, bl = 1.98, 2.2
    foot = by - 0.12 - bl
    cy = foot + bl / 2
    # low upholstered platform + legs
    box('BedFrame', (bw + 0.1, bl + 0.06, 0.24), (bx, cy, 0.22), M_['headboard'], 0.025, 3)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl('BedLeg', 0.028, 0.11, (bx + sx * (bw / 2 - 0.1), cy + sy * (bl / 2 - 0.1), 0.055), M_['oak'], 16, r2=0.02)
    # mattress
    cushion('Mattress', (bw, bl, 0.28), (bx, cy, 0.455), M_['pillowwhite'], puff=0.12)
    top = 0.6
    # waffle coverlet: one draped, wrinkled sheet hanging loosely off both sides and the foot
    rect = (bx - bw / 2 - 0.01, bx + bw / 2 + 0.01, foot - 0.01, by)
    hang = 0.3; res = 0.032
    xa, xb = rect[0] - hang, rect[1] + hang
    ya, yb_ = rect[2] - hang, by - 0.5
    nx_, ny_ = int((xb - xa) / res), int((yb_ - ya) / res)
    bm = bmesh.new(); rows = []
    for j in range(ny_ + 1):
        row = []
        for i in range(nx_ + 1):
            px = xa + (xb - xa) * i / nx_; py = ya + (yb_ - ya) * j / ny_
            # uneven hem: pull the hanging part up/down a little along the perimeter
            hem = 0.02 * mnoise.noise(Vector((px * 0.8, py * 0.8, 4.2)))
            sx_ = 1.0
            if px < rect[0]: px = rect[0] - (rect[0] - px) * (1 + hem / hang)
            if px > rect[1]: px = rect[1] + (px - rect[1]) * (1 + hem / hang)
            if py < rect[2]: py = rect[2] - (rect[2] - py) * (1 - 0.25 + hem / hang)
            p, n = bed_drape(px, py, rect, top, r=0.07, flare=0.1, minz=0.3)
            if n is None:
                # slept-on wrinkles + soft body sag on the top
                w = 0.016 * mnoise.noise(Vector((px * 3.1, py * 4.3, 1.0))) + 0.008 * mnoise.noise(Vector((px * 9.0, py * 7.0, 2.0)))
                w += 0.012 * math.sin(px * 5.3 + py * 2.1) * math.sin(py * 3.7)
                p.z += w
            else:
                # vertical folds in the hanging cloth
                s = p.x * n.y - p.y * n.x
                f = 0.007 * math.sin(s * 9) + 0.004 * math.sin(s * 23 + 1.3)
                depth = min(1.0, (top - p.z) / 0.25)
                p.x += n.x * f * depth; p.y += n.y * f * depth
            row.append(bm.verts.new(p))
        rows.append(row)
    for j in range(ny_):
        for i in range(nx_):
            bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    dv = from_bm('Duvet', bm, M_['duvet'], smooth=True)
    sd = dv.modifiers.new('solid', 'SOLIDIFY'); sd.thickness = 0.014; sd.offset = 1
    subsurf(dv, 1)
    # folded-back top edge of the coverlet (a soft roll just below the pillows)
    roll = cyl('DuvetRoll', 0.035, bw + 0.02, (bx, by - 0.5, top + 0.02), M_['duvet'], 16, rot=(0, math.pi / 2, 0))
    roll.scale = (0.7, 1.6, 1)
    # wingback tufted headboard
    hb_z0, hb_h = 0.1, 1.13
    box('Headboard', (bw + 0.1, 0.1, hb_h), (bx, by - 0.09, hb_z0 + hb_h / 2), M_['headboard'], 0.035, 4)
    for sx in (-1, 1):
        box('HeadWing', (0.22, 0.1, hb_h), (bx + sx * (bw / 2 + 0.13), by - 0.16, hb_z0 + hb_h / 2), M_['headboard'], 0.035, 4,
            rot=(0, 0, sx * math.radians(-28)))
    tuft = mat('Tuft', '#a9a091', 0.9)
    for i in range(9):
        for j in range(3):
            sphere('Tuft', 0.012, (bx - 0.945 + (i + 0.0) * 0.21 + 0.0, by - 0.14, 0.67 + j * 0.14), tuft, scale=(1, 0.5, 1), subdiv=2)
    seamm = mat('TuftSeam', '#8f8676', 0.9)
    for i in range(10):
        box('TuftSeamV', (0.004, 0.004, 0.5), (bx - 0.945 + i * 0.21, by - 0.142, 0.9), seamm)
    for j in range(4):
        box('TuftSeamH', (bw, 0.004, 0.004), (bx, by - 0.142, 0.67 + j * 0.14), seamm)
    # pillows, a little slouched and uneven like a made-but-used bed
    j_ = lambda a: R.uniform(-a, a)
    for sx in (-1, 1):
        cushion('PillowW', (0.84, 0.52, 0.22), (bx + sx * 0.5 + j_(0.03), by - 0.4, 0.75), M_['pillowwhite'],
                rot=(math.radians(52 + j_(5)), j_(0.05), sx * 0.05 + j_(0.05)), puff=0.75)
        cushion('PillowG', (0.6, 0.58, 0.2), (bx + sx * 0.3 + j_(0.03), by - 0.56, 0.81), M_['green_boucle'],
                rot=(math.radians(66 + j_(5)), j_(0.08), sx * 0.12 + j_(0.06)), puff=0.8)
    cushion('PillowAccent', (0.52, 0.5, 0.15), (bx + 0.03, by - 0.72, 0.79), M_['accentpillow'], rot=(math.radians(60), 0.06, -0.1), puff=0.8)
    for (dx_, dz_) in ((-0.27, 0.2), (0.3, 0.2), (-0.25, -0.2), (0.29, -0.22)):
        sphere('Tassel', 0.018, (bx + 0.03 + dx_, by - 0.76 + (0.1 if dz_ > 0 else -0.04), 0.79 + dz_ * 0.9), M_['cream'], scale=(0.7, 0.7, 2.0))
    # chunky knit throw tossed diagonally across the bed, falling off the foot corner
    knit_throw(bx, foot, bw, rect, top)
    # nightstands
    for sx in (-1, 1):
        nx = bx + sx * (bw / 2 + 0.43)
        nightstand('NS', nx, by - 0.3)
        lamp('Lamp', nx + sx * 0.12, by - 0.28, 0.6)
    ls = bx - (bw / 2 + 0.43)
    cyl('Vase', 0.045, 0.14, (ls - 0.1, by - 0.32, 0.67), M_['glass'], 24)
    plant_leaves('Eucalyptus', (ls - 0.1, by - 0.32, 0.86), 70, 0.05, (0.13, 0.08, 0.15), M_['leaf_plant'])
    cyl('Clock', 0.06, 0.04, (ls + 0.06, by - 0.36, 0.66), M_['brass'], 32, rot=(math.pi / 2, 0, 0))
    chandelier(5.74, 5.92)
    framed_art('ArtMetro', 0.47, 0.58, (bx - 0.5, by - 0.035, 1.89), 0, M_['art_metro'])
    framed_art('ArtArch', 0.47, 0.58, (bx + 0.6, by - 0.035, 1.89), 0, M_['art_arch'])
    framed_art('ArtSwirl', 1.08, 1.05, (5.74, 4.28 + 0.035, 1.83), math.pi, M_['art_swirl'], depth=0.04, frame=M_['white'])
    floor_mirror(X1_ - 0.22, 4.62, yaw_deg=22)
    plant_stand(6.78, 4.52)
    snake_plant('Snake2', 3.75, 5.45, base_z=0.3)
    box('PlantStand2', (0.3, 0.3, 0.3), (3.75, 5.45, 0.15), M_['oak'])


def knit_throw(bx, foot, bw, rect, top):
    """Chunky ribbed knit throw lying diagonally: from the far (east) side of the bed across to the near
    foot corner, where it spills over the corner and hangs. Ribs run across its width."""
    from mathutils import noise as mnoise
    L = 2.75; Wd = 0.9
    c0 = Vector((rect[0] - 0.42, foot + 0.86))           # starts hanging off the near (left) side of the bed
    c1 = Vector((rect[1] + 0.05, foot + 0.52))           # runs across the bed, just over the right edge near the foot
    d = (c1 - c0).normalized(); pp = Vector((-d.y, d.x))
    lay = top + 0.022
    def S(u, v):
        s = u * L
        wob = 0.05 * math.sin(u * 7.0) + 0.03 * math.sin(u * 17 + 1.0)
        wid = Wd * (1 + 0.06 * math.sin(u * 5 + 2) - 0.15 * max(0.0, u - 0.6))   # gathers as it falls
        q = c0 + d * s + pp * ((v - 0.5) * wid + wob)
        p, n = bed_drape(q.x, q.y, rect, lay, r=0.08, flare=0.22, minz=0.035)
        if n is None:
            p.z += 0.014 * math.sin(u * 31 + v * 2) + 0.02 * mnoise.noise(Vector((q.x * 4, q.y * 4, 7.0)))
        else:
            sdepth = min(1.0, (lay - p.z) / 0.2)
            f = 0.04 * math.sin(v * 15 + u * 3) * sdepth
            p.x += n.x * f; p.y += n.y * f
        return p, n
    nu, nv = 120, 18
    bm = bmesh.new()
    rows = [[bm.verts.new(S(i / nu, j / nv)[0]) for i in range(nu + 1)] for j in range(nv + 1)]
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    sheet = from_bm('ThrowSheet', bm, M_['knit'], smooth=True)
    sd = sheet.modifiers.new('solid', 'SOLIDIFY'); sd.thickness = 0.012; sd.offset = 1
    # ribs of fat puffs
    bm = bmesh.new()
    du, dv = 0.032 / L, 0.04 / Wd
    u = du / 2
    while u < 1:
        v = dv / 2
        while v < 1:
            p, n0 = S(u, v)
            tu = (S(min(u + 0.004, 1), v)[0] - S(max(u - 0.004, 0), v)[0])
            tv = (S(u, min(v + 0.01, 1))[0] - S(u, max(v - 0.01, 0))[0])
            if tu.length < 1e-6 or tv.length < 1e-6:
                v += dv; continue
            tu.normalize(); tv.normalize()
            n = tu.cross(tv)
            if n.length < 1e-4:
                v += dv; continue
            n.normalize()
            ref = Vector((0, 0, 1)) if n0 is None else (n0 + Vector((0, 0, 0.2)))
            if n.dot(ref) < 0: n = -n
            tv2 = n.cross(tu).normalized()
            m = Matrix((tu, tv2, n)).transposed().to_4x4()
            sc = Matrix.Diagonal((0.014 * R.uniform(0.9, 1.1), 0.024 * R.uniform(0.9, 1.1), 0.011 * R.uniform(0.85, 1.2), 1))
            bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0, matrix=Matrix.Translation(p + n * 0.014) @ m @ sc)
            v += dv
        u += du
    puffs = from_bm('ThrowKnit', bm, M_['knit'], smooth=True)
    for ue in (0.0, 1.0):
        for k in range(18):
            p, n = S(ue, (k + 0.5) / 18)
            cyl('ThrowFringe', 0.011, 0.08, (p.x, p.y, max(p.z - 0.03, 0.04)), M_['knit'], 8, rot=(R.uniform(-0.3, 0.3), R.uniform(-0.3, 0.3), 0))
    return puffs


def nightstand(name, x, y):
    w, d, h = 0.56, 0.42, 0.52
    box(name, (w, d, h - 0.08), (x, y, 0.08 + (h - 0.08) / 2), M_['cab'], 0.006)
    # flutes on front
    for i in range(18):
        box(name + '_flute', (0.022, 0.01, h - 0.14), (x - w / 2 + 0.03 + i * (w - 0.06) / 17, y - d / 2 - 0.003, 0.08 + (h - 0.08) / 2), M_['cab'], 0.008)
    box(name + '_top', (w + 0.01, d + 0.01, 0.02), (x, y, h + 0.01), M_['cab'], 0.004)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl(name + '_leg', 0.012, 0.09, (x + sx * (w / 2 - 0.04), y + sy * (d / 2 - 0.04), 0.045), M_['chrome'], 12)


def lamp(name, x, y, z0):
    cyl(name + '_base', 0.07, 0.015, (x, y, z0 + 0.0075), M_['brass'], 32, bevel=0.003)
    cyl(name + '_rod', 0.006, 0.4, (x, y, z0 + 0.2), M_['brass'], 12)
    # arc top
    cyl(name + '_arm', 0.006, 0.09, (x, y - 0.045, z0 + 0.4), M_['brass'], 12, rot=(math.pi / 2, 0, 0))
    cyl(name + '_cap', 0.015, 0.03, (x, y - 0.09, z0 + 0.385), M_['brass'], 16)
    sphere(name + '_bulb', 0.04, (x, y - 0.09, z0 + 0.33), M_['bulb'], scale=(1, 1, 1.15))
    point_light(name + '_L', (x, y - 0.09, z0 + 0.33), 6, '#ffb870', 0.03)


def chandelier(x, y):
    zc = H_ - 0.3
    cyl('ChanTop', 0.3, 0.025, (x, y, H_ - 0.01), M_['gold'], 64, bevel=0.004)
    cyl('ChanRod', 0.012, 0.2, (x, y, H_ - 0.11), M_['gold'], 12)
    cyl('ChanPlate', 0.3, 0.02, (x, y, zc + 0.04), M_['gold'], 64)
    cyl('ChanRing', 0.29, 0.018, (x, y, zc - 0.11), M_['gold'], 64)
    crystal = mat('Crystal', '#ffffff', 0.0, 0.0, **{'Transmission Weight': 1.0, 'IOR': 1.7})
    n = 46
    for i in range(n):
        a = 2 * math.pi * i / n
        for rr, hh in ((0.27, 0.24), (0.2, 0.2)):
            cyl('ChanCrystal', 0.011, hh, (x + rr * math.cos(a + (0.05 if rr < 0.25 else 0)), y + rr * math.sin(a), zc - hh / 2 + 0.02), crystal, 8)
    for i in range(6):
        a = 2 * math.pi * i / 6
        sphere('ChanBulb', 0.022, (x + 0.11 * math.cos(a), y + 0.11 * math.sin(a), zc - 0.05), M_['bulb'])
    point_light('ChanL', (x, y, zc - 0.06), 45, '#ffc98a', 0.08)


def floor_mirror(x, y, yaw_deg=0):
    """Tall arched gilt floor mirror leaning back against the wall behind it (+x), facing the room."""
    w, h = 0.62, 1.62
    piv = empty('Mirror', (x, y, 0))
    piv.rotation_euler = (0, math.radians(-7.5), math.radians(yaw_deg))
    def outline(inset, n=48):
        hw = w / 2 - inset; top = h - inset - hw
        pts = [(-hw, inset), (hw, inset)]
        for k in range(n + 1):
            a = k / n * math.pi
            pts.append((hw * math.cos(a), top + hw * math.sin(a)))
        return pts
    def ring(name, i0, i1, depth, x0, material):
        o, ii = outline(i0), outline(i1)
        bm = bmesh.new()
        vo = [bm.verts.new((x0, p[0], p[1])) for p in o]; vi = [bm.verts.new((x0, p[0], p[1])) for p in ii]
        N = len(vo)
        for k in range(N):
            bm.faces.new((vo[k], vo[(k + 1) % N], vi[(k + 1) % N], vi[k]))
        ob = from_bm(name, bm, material)
        sd = ob.modifiers.new('solid', 'SOLIDIFY'); sd.thickness = depth; sd.offset = -1
        bv = ob.modifiers.new('bev', 'BEVEL'); bv.width = min(depth, i1 - i0) * 0.4; bv.segments = 4; bv.limit_method = 'ANGLE'
        for p_ in ob.data.polygons: p_.use_smooth = True
        return ob
    parts = [ring('MirrorFrame', 0.0, 0.038, 0.034, 0.0, M_['gold']),
             ring('MirrorBead', 0.038, 0.05, 0.02, 0.0, M_['gold']),
             ring('MirrorBack', 0.0, 0.3, 0.008, 0.012, M_['black'])]
    bm2 = bmesh.new(); bm2.faces.new([bm2.verts.new((-0.012, p[0], p[1])) for p in outline(0.048)])
    parts.append(from_bm('MirrorGlass', bm2, M_['mirror']))
    # baroque crest: shell + mirrored acanthus scrolls
    cz = h + 0.01
    parts.append(sphere('CrestShell', 0.045, (-0.02, 0, cz + 0.02), M_['gold'], scale=(0.35, 1.0, 1.0)))
    for k in range(7):
        a = math.radians(-60 + k * 20)
        parts.append(sphere('CrestRay', 0.009, (-0.03, 0.04 * math.sin(a), cz + 0.02 + 0.04 * math.cos(a)), M_['gold'], scale=(0.6, 0.6, 1.6), subdiv=2))
    for sy in (-1, 1):
        for k, (dy, dz, r) in enumerate([(0.065, 0.0, 0.028), (0.11, -0.012, 0.022), (0.15, -0.03, 0.017), (0.185, -0.055, 0.012), (0.085, 0.03, 0.013)]):
            parts.append(sphere('CrestScroll', r, (-0.02, sy * dy, cz + dz), M_['gold'], scale=(0.45, 1.25, 0.8)))
    # little foot blocks
    for sy in (-1, 1):
        parts.append(box('MirrorFoot', (0.05, 0.06, 0.03), (0.0, sy * (w / 2 - 0.04), 0.012), M_['gold'], 0.006))
    parent(parts, piv)


def plant_stand(x, y):
    """Black metal X-frame side table with a wood top: snake plant in a white pot + trailing pothos."""
    top = 0.5
    box('StandTop', (0.4, 0.4, 0.025), (x, y, top), M_['shelfwood'], 0.004)
    for sx in (-1, 1):
        for sg in (-1, 1):
            box('StandX', (0.014, 0.014, 0.62), (x + sx * 0.18, y, top / 2), M_['black'], rot=(math.radians(sg * 36), 0, 0))
        box('StandFoot', (0.014, 0.38, 0.014), (x + sx * 0.18, y, 0.007), M_['black'])
        box('StandRail', (0.014, 0.38, 0.014), (x + sx * 0.18, y, top - 0.02), M_['black'])
    box('StandCross', (0.36, 0.014, 0.014), (x, y, top / 2), M_['black'])
    snake_plant('Snake', x - 0.07, y + 0.06, pot_r=0.075, pot_h=0.15, base_z=top + 0.012)
    cyl('PothosPot', 0.065, 0.11, (x + 0.1, y - 0.08, top + 0.067), M_['terracotta'], 28, bevel=0.004)
    plant_leaves('Pothos', (x + 0.12, y - 0.1, top + 0.14), 70, 0.075, (0.15, 0.15, 0.07), M_['leaf_plant'], droop=0.6)
    plant_leaves('PothosTrail', (x + 0.2, y - 0.16, top - 0.08), 45, 0.07, (0.07, 0.07, 0.2), M_['leaf_plant'], droop=1.2)


# =================================================================== LIVING
def living():
    sofa(5.03, 0.77)
    framed_art('ArtGold1', 0.96, 0.95, (5.51, 0.035, 1.625), math.pi, M_['art_gold1'], depth=0.035, frame=M_['white'])
    framed_art('ArtGold2', 0.96, 0.94, (4.29, 0.035, 1.62), math.pi, M_['art_gold2'], depth=0.035, frame=M_['white'])
    plane('Rug', 2.74, 1.83, (5.2, 1.3, 0.006), (0, 0, 0), M_['rug'])
    box('RugPile', (2.74, 1.83, 0.005), (5.2, 1.3, 0.0025), mat('RugEdge', '#262e42', 0.95))
    ox, oy, oh = 5.3, 1.86, 0.4
    cyl('Ottoman', 0.4, oh, (ox, oy, oh / 2), M_['boucle'], 96, bevel=0.02)
    cyl('OttomanSeam', 0.402, 0.006, (ox, oy, oh - 0.03), M_['boucle'], 96)
    # tray sits toward the back of the ottoman (kitchen side), turned on the diagonal
    tray(ox - 0.12, oy + 0.03, oh, math.radians(128))
    cyl('SideTable', 0.22, 0.55, (6.42, 0.42, 0.275), M_['hammered'], 48, bevel=0.01)
    box('Letterboard', (0.26, 0.03, 0.2), (6.48, 0.42, 0.66), M_['black'], 0.004, rot=(math.radians(-10), 0, math.radians(-25)))
    box('LetterFrame', (0.29, 0.02, 0.23), (6.484, 0.424, 0.66), M_['oak'], 0.004, rot=(math.radians(-10), 0, math.radians(-25)))
    plant_leaves('SidePlant', (6.3, 0.36, 0.76), 55, 0.1, (0.16, 0.14, 0.1), M_['leaf_plant'])
    cyl('SidePot', 0.07, 0.12, (6.3, 0.36, 0.61), M_['terracotta'], 24)
    tv_console(5.35, 4.16 - 0.22)
    pot_plant('Olive', 7.18, 3.8, 0.15, 0.3, 420, 0.075, (0.3, 0.3, 0.6), 1.25, M_['leaf_plant'], trunk=1.2)
    sphere('Globe', 0.08, (3.6, 0.3, 0.83), mat('GlobeM', '#9a8a6a', 0.4))
    cyl('GlobeStand', 0.16, 0.7, (3.6, 0.3, 0.35), M_['gold'], 24, r2=0.14)


def sofa(cx, cy):
    """Slim tan-leather mid-century 3-seater with grid tufting. Back toward -y (the wall)."""
    L, D = 1.98, 0.88
    yb, yf = cy - D / 2, cy + D / 2
    seam = mat('Seam', '#4e3526', 0.6)
    arm_w = 0.1
    box('SofaRail', (L - 0.02, D - 0.04, 0.1), (cx, cy, 0.23), M_['leather'], 0.02, 3)
    for sx in (-1, 1):
        box('SofaArm', (arm_w, D, 0.42), (cx + sx * (L / 2 - arm_w / 2), cy, 0.39), M_['leather'], 0.035, 4)
    box('SofaBackFrame', (L - 2 * arm_w + 0.02, 0.1, 0.5), (cx, yb + 0.05, 0.5), M_['leather'], 0.03, 4)
    inner = L - 2 * arm_w
    sw = inner / 2
    lean = math.radians(78)
    for k in (-1, 1):
        cushion('SeatCush', (sw - 0.008, D - 0.2, 0.17), (cx + k * sw / 2, cy + 0.08, 0.36), M_['leather'], puff=0.22)
        cushion('BackCush', (sw - 0.008, 0.44, 0.16), (cx + k * sw / 2, yb + 0.19, 0.64), M_['leather'], rot=(lean, 0, 0), puff=0.3)
        # grid tufting seams: seat (2 rows x 3) and back (2 rows x 3)
        x0 = cx + k * sw / 2
        box('SeatSeamX', (sw - 0.06, 0.005, 0.004), (x0, cy + 0.08, 0.444), seam)
        for i in (-1, 1):
            box('SeatSeamY', (0.005, D - 0.3, 0.004), (x0 + i * sw / 6, cy + 0.08, 0.444), seam)
            box('BackSeamV', (0.005, 0.004, 0.36), (x0 + i * sw / 6, yb + 0.275, 0.645), seam, rot=(lean - math.pi / 2, 0, 0))
        box('BackSeamH', (sw - 0.06, 0.004, 0.005), (x0, yb + 0.277, 0.645), seam)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cyl('SofaLeg', 0.013, 0.2, (cx + sx * (L / 2 - 0.09), cy + sy * (D / 2 - 0.09), 0.1), mat('LegDark', '#231a15', 0.5), 16, r2=0.024,
                rot=(sy * 0.1, -sx * 0.1, 0))
    # two big pale-grey pillows standing on their corners at each end
    for sx in (-1, 1):
        pl = cushion('SofaPillow', (0.43, 0.43, 0.15), (cx + sx * (inner / 2 - 0.25), yb + 0.34, 0.66), M_['greypillow'], puff=0.9)
        pl.rotation_mode = 'ZYX'
        pl.rotation_euler = (math.radians(66), math.radians(sx * 5), math.radians(14 + sx * 8))
        pl.rotation_euler.z += 0.0
    # cream waffle throw: hangs over the TOP of the back, falls down the back cushion and
    # pools on the seat, stopping at the front of the seat (it does not run down the front)
    from mathutils import noise as mnoise
    prof = [(yb - 0.012, 0.52), (yb - 0.012, 0.74), (yb + 0.03, 0.80), (yb + 0.12, 0.815), (yb + 0.2, 0.80), (yb + 0.275, 0.72),
            (yb + 0.33, 0.50), (yb + 0.4, 0.462), (yf - 0.12, 0.458), (yf - 0.01, 0.452), (yf + 0.03, 0.40)]
    import bisect
    cum = [0.0]
    for a, b in zip(prof, prof[1:]):
        cum.append(cum[-1] + math.dist(a, b))
    def P(t):
        s = t * cum[-1]; i = min(bisect.bisect_right(cum, s) - 1, len(prof) - 2)
        f = (s - cum[i]) / (cum[i + 1] - cum[i]); a, b = prof[i], prof[i + 1]
        return a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f
    nu, nv = 90, 34; Wt = 0.74
    t_seat = cum[7] / cum[-1]
    bm = bmesh.new(); rows = []
    for j in range(nv + 1):
        v = j / nv; row = []
        for i in range(nu + 1):
            t = i / nu; y, z = P(t)
            on_seat = max(0.0, (t - t_seat) / (1 - t_seat))
            spread = 1 + 0.55 * on_seat                       # fans out on the seat
            x = cx - 0.02 + (v - 0.5) * Wt * spread - 0.28 * on_seat + 0.03 * math.sin(t * 11 + v * 4)
            # gathered lengthwise folds, bunchier where it lands on the seat
            fold = 0.02 * math.sin(v * 30 + 2.0 * math.sin(t * 6)) + 0.016 * mnoise.noise(Vector((x * 9, t * 14, 3.0)))
            fold *= (0.7 + 1.3 * on_seat)
            if t < 2 * cum[1] / cum[-1]: fold *= 0.3
            z += abs(fold) if on_seat > 0 else fold * 0.6
            y += 0.0 if on_seat > 0 else fold * 0.5
            y -= 0.05 * on_seat * (0.5 + 0.5 * math.sin(v * 2.2 + 1.0))   # uneven front edge on the seat
            row.append(bm.verts.new((x, y, z)))
        rows.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((rows[j][i], rows[j][i + 1], rows[j + 1][i + 1], rows[j + 1][i]))
    ends = [rows[j][nu].co.copy() for j in range(nv + 1)]
    th = from_bm('SofaThrow', bm, M_['cream'], smooth=True)
    sd = th.modifiers.new('solid', 'SOLIDIFY'); sd.thickness = 0.012; sd.offset = 1
    subsurf(th, 1)
    for v in ends:
        cyl('ThrowFringe2', 0.0035, 0.06, (v.x, v.y + 0.012, v.z - 0.02), M_['cream'], 6, rot=(R.uniform(0.5, 1.0), R.uniform(-0.25, 0.25), 0))


def tv_console(cx, cy):
    """Light-oak media console on a black metal frame: open cubbies at both ends, slatted doors in the middle."""
    L, D, Hc = 1.8, 0.4, 0.46
    z0 = 0.2; tk = 0.022
    yf = cy - D / 2
    oak = M_['oak']
    box('ConsTop', (L, D, tk), (cx, cy, z0 + Hc - tk / 2), oak, 0.002)
    box('ConsBottom', (L, D, tk), (cx, cy, z0 + tk / 2), oak, 0.002)
    box('ConsBack', (L - 0.01, 0.008, Hc - 0.01), (cx, cy + D / 2 - 0.01, z0 + Hc / 2), mat('ConsBackM', '#8f6f48', 0.6))
    xs = [-L / 2 + tk / 2, -0.58, -0.36, 0.42, 0.6, L / 2 - tk / 2]
    for x in xs:
        box('ConsDiv', (tk, D - 0.005, Hc - 2 * tk), (cx + x, cy, z0 + Hc / 2), oak)
    for (a, b) in ((-0.58, -0.36), (0.42, 0.6)):
        box('ConsShelf', (b - a - tk, D - 0.03, 0.018), (cx + (a + b) / 2, cy, z0 + Hc / 2), oak)
    # slatted sliding doors across the middle bay
    a, b = -0.36 + tk / 2, 0.42 - tk / 2
    box('SlatBack', (b - a, 0.012, Hc - 2 * tk - 0.006), (cx + (a + b) / 2, yf + 0.03, z0 + Hc / 2), oak)
    n = 17
    for i in range(n):
        box('Slat', ((b - a) / n - 0.007, 0.014, Hc - 2 * tk - 0.006), (cx + a + (i + 0.5) * (b - a) / n, yf + 0.017, z0 + Hc / 2), oak, 0.003)
    box('SlatSplit', (0.006, 0.02, Hc - 2 * tk - 0.006), (cx + (a + b) / 2, yf + 0.016, z0 + Hc / 2), mat('CubbyShadow', '#3a2c1e', 0.8))
    # black steel frame: end loops + centre leg + low stretcher
    blk = M_['black']; lt = 0.025
    for x in (-L / 2 + 0.03, L / 2 - 0.03):
        for sy in (-1, 1):
            box('ConsLeg', (lt, lt, z0), (cx + x, cy + sy * (D / 2 - 0.03), z0 / 2), blk)
        box('ConsFoot', (lt, D - 0.06, lt), (cx + x, cy, z0 - lt / 2), blk)
    for sy in (-1, 1):
        box('ConsLegMid', (lt, lt, z0), (cx + 0.1, cy + sy * (D / 2 - 0.03), z0 / 2), blk)
        box('ConsStretch', (L - 0.06, lt, lt), (cx, cy + sy * (D / 2 - 0.03), z0 - lt / 2), blk)
    # books: two leaning in the left bay, upright set in the right bay, tiny plant
    zb = z0 + tk
    for k, (col, h, lean) in enumerate([('#5f7a3c', 0.3, 0.42), ('#22262a', 0.29, 0.36)]):
        box('BookL', (0.035, 0.22, h), (cx - 0.83 + k * 0.05 + h * 0.5 * math.sin(lean) * 0.6, cy - 0.04, zb + h * 0.5 * math.cos(lean)), mat(f'BookL{k}', col, 0.55), 0.002,
            rot=(0, lean, 0))
    box('BoxDecor', (0.09, 0.09, 0.05), (cx - 0.68, cy - 0.08, zb + 0.025), mat('BoxDecorM', '#c9b48a', 0.5), 0.004)
    for k in range(4):
        hh = R.uniform(0.2, 0.26)
        box('Book', (0.03, 0.2, hh), (cx + 0.78 + k * 0.033, cy - 0.03, zb + hh / 2), mat(f'Book{k}', ['#7d2c2c', '#e8e2d0', '#2e4a6a', '#d8cfb8'][k], 0.6), 0.002)
    cyl('MiniPot', 0.03, 0.05, (cx + 0.68, cy - 0.08, zb + 0.025), M_['terracotta'], 16)
    plant_leaves('MiniPlant', (cx + 0.68, cy - 0.08, zb + 0.09), 25, 0.04, (0.04, 0.04, 0.04), M_['leaf_plant'])
    cyl('Basket', 0.05, 0.11, (cx + 0.51, cy - 0.05, zb + 0.055), mat('BasketM', '#c9a878', 0.8), 20)
    # TV (55 in) on two feet
    tz = z0 + Hc + 0.045
    tw, thh = 1.24, 0.72
    tcx = cx + 0.02
    box('TV', (tw, 0.045, thh), (tcx, cy + 0.03, tz + thh / 2), M_['blackgloss'], 0.004)
    plane('TVScreen', tw - 0.02, thh - 0.03, (tcx, cy + 0.03 - 0.0235, tz + thh / 2 + 0.005), (math.pi / 2, 0, 0), M_['screen'])
    for sx in (-1, 1):
        box('TVFoot', (0.03, 0.24, 0.02), (tcx + sx * 0.5, cy + 0.02, z0 + Hc + 0.01), M_['black'], rot=(0, 0, sx * 0.25))
        box('TVFootPost', (0.03, 0.03, 0.05), (tcx + sx * 0.5, cy + 0.03, z0 + Hc + 0.03), M_['black'])
    box('Remote', (0.05, 0.16, 0.015), (cx + 0.72, cy - 0.06, z0 + Hc + 0.008), M_['black'], 0.004, rot=(0, 0, 0.5))
    # dried bouquet in a gold vase, left end
    cyl('FlowerVase', 0.055, 0.15, (cx - 0.74, cy - 0.02, z0 + Hc + 0.075), M_['gold'], 24, r2=0.04, bevel=0.01)
    plant_leaves('DriedFlowers', (cx - 0.76, cy - 0.02, z0 + Hc + 0.36), 90, 0.07, (0.17, 0.1, 0.2), mat('Dried', '#d8c4a0', 0.8))
    plant_leaves('DriedEuc', (cx - 0.72, cy, z0 + Hc + 0.5), 30, 0.05, (0.08, 0.06, 0.12), mat('DriedG', '#8d977c', 0.8))
    for k in range(9):
        cyl('DriedStem', 0.002, 0.42, (cx - 0.74 + R.uniform(-0.03, 0.03), cy - 0.02, z0 + Hc + 0.34), mat('StemM', '#a08a60', 0.8), 5,
            rot=(R.uniform(-0.3, 0.3), R.uniform(-0.45, 0.25), 0))


# =================================================================== KITCHEN
def kitchen():
    # island: runs along y from the south wall to the waterfall end at y=2.72; living side faces +x
    ix0, ix1 = 2.42, 3.02
    iy0, iy1 = 0.0, 2.68
    hz = 0.93
    box('IslandBody', (ix1 - ix0, iy1 - iy0, hz - 0.04), ((ix0 + ix1) / 2, (iy0 + iy1) / 2, (hz - 0.04) / 2), M_['cab'], 0.004)
    tx0, tx1 = ix0 - 0.03, ix1 + 0.14
    box('IslandTop', (tx1 - tx0, iy1 - iy0 + 0.02, 0.04), ((tx0 + tx1) / 2, (iy0 + iy1) / 2 + 0.01, hz - 0.02), M_['quartz'], 0.003)
    box('Waterfall', (tx1 - tx0, 0.04, hz - 0.04), ((tx0 + tx1) / 2, iy1 + 0.02, (hz - 0.04) / 2), M_['quartz'], 0.003)
    for (a, b) in [(1.25, 1.8), (1.82, 2.37)]:
        shaker(ix0 - 0.005, a, b, 0.12, hz - 0.08, -1)
    box('Micro', (0.02, 0.56, 0.34), (ix0 - 0.01, 2.38 + 0.0, 0.6), M_['steel'], 0.004)
    box('MicroDoor', (0.01, 0.4, 0.27), (ix0 - 0.02, 2.33, 0.6), M_['blackgloss'], 0.002)
    box('Sink', (0.4, 0.66, 0.02), (ix0 + 0.27, 1.5, hz + 0.0005), mat('SinkSteel', '#d9d9d6', 0.25, 0.3))
    faucet(ix0 + 0.07, 1.5, hz)
    for y in (1.24, 1.8, 2.37):
        stool(3.44, y)
    bz = 0.92
    for (a, b) in [(0.0, 0.63), (1.41, 2.0)]:
        box('BaseCab', (0.6, b - a, bz - 0.04), (0.3, (a + b) / 2, (bz - 0.04) / 2), M_['cab'], 0.004)
        shaker(0.6, a + 0.01, b - 0.01, 0.12, bz - 0.08, 1)
        box('Counter', (0.64, b - a, 0.04), (0.32, (a + b) / 2, bz - 0.02), M_['quartz'], 0.003)
    range_oven(0.31, 1.02, bz)
    hood = bmesh.new()
    bmesh.ops.create_cone(hood, cap_ends=True, segments=4, radius1=0.5, radius2=0.17, depth=0.2)
    hob = from_bm('Hood', hood, M_['black'])
    hob.location = (0.25, 1.02, 1.93); hob.rotation_euler = (0, 0, math.pi / 4); hob.scale = (0.72, 1.08, 1)
    box('HoodLip', (0.5, 0.76, 0.05), (0.25, 1.02, 1.82), M_['black'], 0.004)
    box('HoodChimney', (0.22, 0.26, H_ - 2.03), (0.13, 1.02, (H_ + 2.03) / 2), M_['black'], 0.003)
    for (yc, z, L) in [(0.33, 1.45, 0.6), (0.33, 1.72, 0.6), (1.66, 1.45, 0.56), (1.66, 1.72, 0.56)]:
        box('Shelf', (0.26, L, 0.055), (0.14, yc, z), M_['shelfwood'], 0.004)
        for k in range(3):
            if R.random() < 0.5:
                cyl('Bowl', 0.06, 0.06, (0.14, yc - 0.17 + k * 0.17, z + 0.058), M_['terracotta'], 24, r2=0.045)
            else:
                cyl('Glass', 0.033, 0.1, (0.14, yc - 0.17 + k * 0.17, z + 0.078), M_['glass'], 20)
    plant_leaves('ShelfPlant', (0.14, 1.6, 1.86), 35, 0.06, (0.08, 0.1, 0.06), M_['leaf_plant'])
    # fridge in its alcove, right of the hood wall; the white door is on the jog wall just right of it
    fy0, fy1, fd, fh = 2.03, 2.725, 0.74, 1.76
    box('Fridge', (fd, fy1 - fy0, fh), (fd / 2, (fy0 + fy1) / 2, fh / 2), mat('FridgeSide', '#3b3d40', 0.4, 0.6), 0.008)
    box('FridgeDoorTop', (0.03, fy1 - fy0 - 0.004, fh - 0.66), (fd + 0.012, (fy0 + fy1) / 2, 0.65 + (fh - 0.66) / 2), M_['steel'], 0.006)
    box('FridgeDoorBot', (0.03, fy1 - fy0 - 0.004, 0.6), (fd + 0.012, (fy0 + fy1) / 2, 0.035 + 0.3), M_['steel'], 0.006)
    box('FridgeBadge', (0.004, 0.11, 0.022), (fd + 0.028, fy1 - 0.1, fh - 0.07), mat('Badge', '#8b8d90', 0.3, 1.0))
    box('KnifeBlock', (0.12, 0.1, 0.22), (0.28, 1.55, bz + 0.11), M_['black'], 0.01)
    cyl('PaperTowel', 0.06, 0.28, (ix0 + 0.2, 0.2, hz + 0.14), M_['pillowwhite'], 24)
    box('Coffee', (0.22, 0.18, 0.3), (0.28, 1.85, bz + 0.15), M_['black'], 0.02)
    cyl('Canister', 0.07, 0.2, (0.28, 1.62, bz + 0.1), M_['pillowwhite'], 32)
    box('CutBoard', (0.3, 0.4, 0.02), (0.33, 0.3, bz + 0.01), M_['oak'], 0.005)
    cage(ix0 + 0.42, 0.28, hz)
    plant_leaves('IslandPlant', (ix0 + 0.5, 0.42, hz + 0.16), 40, 0.09, (0.12, 0.1, 0.08), M_['leaf_plant'])
    cyl('IslandPot', 0.05, 0.1, (ix0 + 0.5, 0.42, hz + 0.05), M_['terracotta'], 20)


def shaker(fixed, a, b, z0, z1, side, axis='x_face'):
    """Shaker door on a cabinet face. For island (faces -x) or back-wall (faces +x)."""
    w = b - a; c = (a + b) / 2; zc = (z0 + z1) / 2
    fx = fixed + side * 0.008
    box('Door', (0.016, w - 0.01, z1 - z0), (fx, c, zc), M_['cab'], 0.003)
    for (dz, dy) in ((0, 0),):
        box('DoorRailT', (0.012, w - 0.01, 0.06), (fx + side * 0.008, c, z1 - 0.03), M_['cab'], 0.002)
        box('DoorRailB', (0.012, w - 0.01, 0.06), (fx + side * 0.008, c, z0 + 0.03), M_['cab'], 0.002)
        box('DoorStileL', (0.012, 0.06, z1 - z0), (fx + side * 0.008, a + 0.035, zc), M_['cab'], 0.002)
        box('DoorStileR', (0.012, 0.06, z1 - z0), (fx + side * 0.008, b - 0.035, zc), M_['cab'], 0.002)
    box('Pull', (0.025, 0.012, 0.16), (fx + side * 0.03, b - 0.07, z1 - 0.14), M_['gold'], 0.004)


def range_oven(x, y, bz):
    box('Range', (0.62, 0.76, bz - 0.02), (x, y, (bz - 0.02) / 2), M_['steel'], 0.006)
    box('RangeTop', (0.62, 0.76, 0.012), (x, y, bz - 0.01), M_['blackgloss'], 0.003)
    box('OvenDoor', (0.01, 0.68, 0.48), (x + 0.315, y, 0.42), M_['blackgloss'], 0.003)
    box('OvenHandle', (0.03, 0.62, 0.025), (x + 0.345, y, 0.7), M_['steel'], 0.008)
    box('Backguard', (0.08, 0.76, 0.12), (x - 0.27, y, bz + 0.06), M_['steel'], 0.004)
    for dy in (-0.18, 0.18):
        for dx in (-0.1, 0.12):
            cyl('Burner', 0.09, 0.002, (x + dx, y + dy, bz + 0.0), mat('BurnerRing', '#2a2a2a', 0.2), 40)
    # towel on oven handle
    box('Towel', (0.01, 0.2, 0.35), (x + 0.355, y + 0.15, 0.55), mat('TowelM', '#9c968c', 0.95), 0.01)


def faucet(x, y, z):
    cyl('FaucetBase', 0.026, 0.04, (x, y, z + 0.02), M_['black'], 24)
    cyl('FaucetNeck', 0.014, 0.3, (x, y, z + 0.17), M_['black'], 16)
    # spring coil
    bm = bmesh.new()
    prev = None
    for k in range(260):
        t = k / 259
        a = t * 2 * math.pi * 14
        v = bm.verts.new((x + 0.022 * math.cos(a), y + 0.022 * math.sin(a), z + 0.1 + t * 0.2))
        if prev:
            bm.edges.new((prev, v))
        prev = v
    coil = from_bm('FaucetCoil', bm, M_['gold'])
    sk = coil.modifiers.new('skin', 'SKIN')
    for vd in coil.data.skin_vertices[0].data:
        vd.radius = (0.004, 0.004)
    # arc spout
    bm = bmesh.new()
    prev = None
    for k in range(30):
        a = k / 29 * math.pi
        v = bm.verts.new((x + 0.09 - 0.09 * math.cos(a), y, z + 0.31 + 0.08 * math.sin(a)))
        if prev:
            bm.edges.new((prev, v))
        prev = v
    sp = from_bm('FaucetSpout', bm, M_['gold'])
    sp.modifiers.new('skin', 'SKIN')
    for vd in sp.data.skin_vertices[0].data:
        vd.radius = (0.009, 0.009)
    subsurf(sp, 1)
    cyl('Sprayer', 0.017, 0.1, (x + 0.18, y, z + 0.27), M_['blackgloss'], 16)


def stool(x, y):
    """Counter stool: olive velvet low-back bucket shell on a slim black four-leg frame. Shell back faces +x."""
    seat_z = 0.63
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=24, radius=1.0)
    bmesh.ops.scale(bm, vec=Vector((0.195, 0.2, 0.22)), verts=bm.verts)
    bmesh.ops.translate(bm, vec=Vector((0.015, 0, 0.06)), verts=bm.verts)
    for v in bm.verts:
        if v.co.z < -0.085:
            v.co.z = -0.085 - (-0.085 - v.co.z) * 0.1
    slope = 0.5
    nrm = Vector((-slope, 0, 1)).normalized()
    bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=Vector((-0.18, 0, 0.005)), plane_no=nrm, clear_outer=True)
    sh = from_bm('StoolShell', bm, M_['velvet'], smooth=True)
    sh.location = (x, y, seat_z)
    sd = sh.modifiers.new('sol', 'SOLIDIFY'); sd.thickness = 0.03; sd.offset = -1
    subsurf(sh, 2)
    pad = cyl('StoolPad', 0.15, 0.05, (x, y, seat_z - 0.02), M_['velvet'], 40, bevel=0.022)
    blk = M_['black']
    foot = []
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        top = Vector((x + 0.1 * math.cos(a), y + 0.1 * math.sin(a), seat_z - 0.09))
        bot = Vector((x + 0.2 * math.cos(a), y + 0.2 * math.sin(a), 0.0))
        dvec = top - bot
        lg = cyl('StoolLeg', 0.008, dvec.length, (top + bot) / 2, blk, 10)
        lg.rotation_euler = dvec.to_track_quat('Z', 'Y').to_euler()
        foot.append(bot + dvec * (0.26 / (seat_z - 0.09)))
    for k in range(4):
        a_, b_ = foot[k], foot[(k + 1) % 4]
        dvec = b_ - a_
        fr = cyl('StoolRest', 0.007, dvec.length, (a_ + b_) / 2, blk, 8)
        fr.rotation_euler = dvec.to_track_quat('Z', 'Y').to_euler()


def cage(x, y, z):
    cyl('CageBase', 0.09, 0.02, (x, y, z + 0.01), M_['gold'], 32)
    for k in range(20):
        a = k / 20 * 2 * math.pi
        cyl('CageBar', 0.002, 0.24, (x + 0.085 * math.cos(a), y + 0.085 * math.sin(a), z + 0.14), M_['gold'], 6)
    sphere('CageDome', 0.09, (x, y, z + 0.26), M_['gold'], scale=(1, 1, 0.5))
    plant_leaves('CagePlant', (x, y, z + 0.12), 40, 0.06, (0.08, 0.08, 0.06), M_['leaf_plant'])


# =================================================================== BATH (glimpse)
def bath():
    box('Vanity', (0.5, 0.9, 0.04), (0.3, 5.2, 0.85), M_['pillowwhite'], 0.01)
    box('VanityFrame', (0.45, 0.85, 0.82), (0.28, 5.2, 0.42), M_['black'])
    box('BathMirror', (0.02, 0.55, 0.8), (0.04, 5.2, 1.5), M_['mirror'], 0.02)
    cyl('Toilet', 0.2, 0.42, (0.35, 6.1, 0.21), M_['pillowwhite'], 32, bevel=0.02)


def bed_drape(px, py, rect, top, r=0.06, flare=0.12, minz=0.02):
    """Lay a flat point (px,py) onto a bed: on top inside rect, rounding over the edge and hanging outside."""
    x0, x1, y0, y1 = rect
    qx, qy = min(max(px, x0), x1), min(max(py, y0), y1)
    dx, dy = px - qx, py - qy
    d = math.hypot(dx, dy)
    if d < 1e-6:
        return Vector((px, py, top)), None
    nx, ny = dx / d, dy / d
    arc = r * math.pi / 2
    if d < arc:
        a = d / r; out = r * math.sin(a); z = top - r * (1 - math.cos(a))
    else:
        h = d - arc; out = r + flare * h * 0.35; z = top - r - h
    return Vector((qx + nx * out, qy + ny * out, max(z, minz))), Vector((nx, ny, 0))


def tray(x, y, z, rz):
    piv = empty('Tray', (x, y, z)); piv.rotation_euler = (0, 0, rz)
    w, d, h, t = 0.4, 0.26, 0.045, 0.011
    parts = [box('TrayBase', (w, d, t), (0, 0, t / 2), M_['oak'], 0.002)]
    for sy in (-1, 1):
        parts.append(box('TrayLip', (w, t, h), (0, sy * (d / 2 - t / 2), h / 2), M_['oak'], 0.003))
    for sx in (-1, 1):
        parts.append(box('TrayEnd', (t, d, h + 0.02), (sx * (w / 2 - t / 2), 0, (h + 0.02) / 2), M_['oak'], 0.003))
        parts.append(box('TrayGrip', (t + 0.004, 0.09, 0.018), (sx * (w / 2 - t / 2), 0, h - 0.005), M_['black']))
    parts.append(box('TraySand', (w - 0.03, d - 0.03, 0.006), (0, 0, t + 0.003), mat('Sand', '#e6e2d8', 0.9)))
    parts.append(cyl('Diffuser', 0.028, 0.085, (-0.1, 0.03, t + 0.045), mat('DiffuserBottle', '#e9e7e2', 0.25), 20))
    for k in range(6):
        parts.append(cyl('Reed', 0.002, 0.2, (-0.1 + R.uniform(-0.012, 0.012), 0.03 + R.uniform(-0.012, 0.012), t + 0.17), M_['black'], 6,
                         rot=(R.uniform(-0.28, 0.28), R.uniform(-0.28, 0.28), 0)))
    # grey knot sculpture
    bm = bmesh.new(); prev = first = None
    for k in range(60):
        a = k / 60 * 2 * math.pi
        v = bm.verts.new((0.07 + 0.05 * math.cos(a) * (1 + 0.35 * math.cos(3 * a)), -0.02 + 0.04 * math.sin(a) * (1 + 0.35 * math.cos(3 * a)), t + 0.04 + 0.022 * math.sin(3 * a)))
        if prev: bm.edges.new((prev, v))
        else: first = v
        prev = v
    bm.edges.new((prev, first))
    kn = from_bm('Knot', bm, mat('KnotM', '#9aa0a6', 0.5))
    kn.modifiers.new('skin', 'SKIN')
    for vd in kn.data.skin_vertices[0].data: vd.radius = (0.011, 0.011)
    subsurf(kn, 1); parts.append(kn)
    parts.append(cyl('TrayCoaster', 0.035, 0.012, (0.15, 0.07, t + 0.012), M_['gold'], 24))
    parent(parts, piv)


def build(Mats, X1, H, Y1):
    global M_, X1_, H_, Y1_
    M_, X1_, H_, Y1_ = Mats, X1, H, Y1
    bedroom(); living(); kitchen()
