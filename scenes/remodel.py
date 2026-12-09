# blender -b course.blend -P scenes/remodel.py -> course2.blend
# Cloth-simulated textiles (duvet, chunky knit bed throw, couch throw) + remodelled counter stools.
import bpy, bmesh, math, os
from mathutils import Vector, Matrix
ROOT = os.environ.get('PROJECT_ROOT', os.getcwd()); scn = bpy.context.scene; D = bpy.data
def ctx(o):
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def apply_all(o):
    ctx(o)
    for m in list(o.modifiers): bpy.ops.object.modifier_apply(modifier=m.name)
def collide(names, thick=0.006):
    for o in D.objects:
        if o.type == 'MESH' and o.name.startswith(names):
            if not any(m.type == 'COLLISION' for m in o.modifiers):
                c = o.modifiers.new('col', 'COLLISION'); o.collision.thickness_outer = thick; o.collision.cloth_friction = 8
def uncollide():
    for o in D.objects:
        for m in list(o.modifiers):
            if m.type == 'COLLISION': o.modifiers.remove(m)
def simulate(o, frames, mass=0.3, bend=0.5, tension=15, shrink=0.0, pressure=0.0):
    # strip old modifiers (solidify/subsurf) so the sheet is simulated as a single surface
    ctx(o)
    for m in list(o.modifiers): o.modifiers.remove(m)
    cl = o.modifiers.new('cloth', 'CLOTH'); s = cl.settings
    s.quality = 8; s.mass = mass; s.tension_stiffness = tension; s.compression_stiffness = tension; s.shear_stiffness = 5
    s.bending_stiffness = bend; s.air_damping = 2.0; s.shrink_min = shrink
    cl.collision_settings.distance_min = 0.006; cl.collision_settings.use_self_collision = False; cl.collision_settings.collision_quality = 4
    cl.point_cache.frame_start = 1; cl.point_cache.frame_end = frames
    scn.frame_start = 1; scn.frame_end = frames
    for f in range(1, frames + 1): scn.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get(); ev = o.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev); old = o.data; o.modifiers.clear(); o.data = me
    for mt in old.materials: pass
    scn.frame_set(1)
    print('SIM', o.name, len(me.vertices))
# ---------------------------------------------------------------- 1. duvet: settle with real wrinkles on the mattress
uncollide(); collide(('Mattress', 'BedFrame', 'Headboard', 'PillowW', 'PillowG'))
dv = D.objects['Duvet']; simulate(dv, 22, mass=0.4, bend=0.8, tension=20)
sd = dv.modifiers.new('solid', 'SOLIDIFY'); sd.thickness = 0.012; sd.offset = 1
ss = dv.modifiers.new('sub', 'SUBSURF'); ss.levels = ss.render_levels = 1
for p in dv.data.polygons: p.use_smooth = True
# ---------------------------------------------------------------- 2. bed throw: cloth drape + real chunky knit geometry
for o in list(D.objects):
    if o.name.startswith(('ThrowKnit', 'ThrowFringe')) and not o.name.startswith('ThrowFringe2'): D.objects.remove(o, do_unlink=True)
uncollide(); collide(('Mattress', 'BedFrame', 'Duvet', 'DuvetRoll'), 0.016)
th = D.objects['ThrowSheet']
# give the knit sheet UVs along its own grid (rows run across the throw)
me = th.data
if not me.uv_layers:
    uv = me.uv_layers.new(name='UVMap')
    co = [v.co.copy() for v in me.vertices]
# rebuild as a denser grid with UVs from the original 121 x 19 lattice
nu, nv = 120, 18
bm = bmesh.new(); bm.from_mesh(me)
bm.verts.ensure_lookup_table()
uvl = bm.loops.layers.uv.verify()
for f in bm.faces:
    for l in f.loops:
        i = l.vert.index; j, k = divmod(i, nu + 1)
        l[uvl].uv = (k / nu * 2.85 / 0.13, j / nv * 0.9 / 0.11)   # one knit tile = 17 cm (8 stitches)
bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True)
bm.to_mesh(me); bm.free()
for v in me.vertices: v.co.z += 0.03
simulate(th, 18, mass=0.9, bend=3.0, tension=25)
ss = th.modifiers.new('sub', 'SUBSURF'); ss.levels = ss.render_levels = 2; ss.subdivision_type = 'SIMPLE'
tx = D.textures.new('KnitH', 'IMAGE'); tx.image = D.images.load(ROOT + '/out/unreal/tex/knit_height.png'); tx.image.colorspace_settings.name = 'Non-Color'
dp = th.modifiers.new('knit', 'DISPLACE'); dp.texture = tx; dp.texture_coords = 'UV'; dp.strength = 0.022; dp.mid_level = 0.3
sd = th.modifiers.new('solid', 'SOLIDIFY'); sd.thickness = 0.012; sd.offset = 1
ss2 = th.modifiers.new('sub2', 'SUBSURF'); ss2.levels = ss2.render_levels = 1
for p in th.data.polygons: p.use_smooth = True
km = D.materials.get('Knit')
if km:
    b = next(n for n in km.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (0.024, 0.06, 0.032, 1); b.inputs['Roughness'].default_value = 0.9
    try: b.inputs['Sheen Weight'].default_value = 0.6; b.inputs['Sheen Roughness'].default_value = 0.4
    except Exception: pass
    for l in list(b.inputs['Normal'].links): km.node_tree.links.remove(l)
# ---------------------------------------------------------------- 3. couch throw: drop the stick fringe, cloth-settle the drape
for o in list(D.objects):
    if o.name.startswith('ThrowFringe2'): D.objects.remove(o, do_unlink=True)
uncollide(); collide(('SeatCush', 'BackCush', 'SofaArm', 'SofaBackFrame', 'SofaRail', 'SofaPillow'), 0.008)
st = D.objects['SofaThrow']
bm = bmesh.new(); bm.from_mesh(st.data); bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=1, use_grid_fill=True); bm.to_mesh(st.data); bm.free()
for v in st.data.vertices: v.co.z += 0.006
simulate(st, 10, mass=0.3, bend=0.6, tension=15)
sd = st.modifiers.new('solid', 'SOLIDIFY'); sd.thickness = 0.008; sd.offset = 1
ss = st.modifiers.new('sub', 'SUBSURF'); ss.levels = ss.render_levels = 1
for p in st.data.polygons: p.use_smooth = True
cm = D.materials.get('CreamThrow')
if cm:
    b = next(n for n in cm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    try: b.inputs['Sheen Weight'].default_value = 0.8; b.inputs['Sheen Roughness'].default_value = 0.5
    except Exception: pass
lm = D.materials.get('Leather')
if lm:
    for n in lm.node_tree.nodes:
        if n.type == 'NORMAL_MAP': n.inputs['Strength'].default_value = 0.9
        if n.type == 'MAPPING': n.inputs['Scale'].default_value = (1 / 0.22,) * 3
    b = next(n for n in lm.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
    try: b.inputs['Coat Weight'].default_value = 0.15; b.inputs['Coat Roughness'].default_value = 0.35
    except Exception: pass
uncollide()
# ---------------------------------------------------------------- 4. counter stools: one-piece velvet bucket shell on a slim frame
for o in list(D.objects):
    if o.name.startswith(('StoolShell', 'StoolPad', 'StoolLeg', 'StoolRest', 'StoolSeat', 'StoolBack', 'StoolRing')): D.objects.remove(o, do_unlink=True)
vel = D.materials['Velvet']; blk = D.materials['BlackMatte']
def stool(x, y):
    sz = 0.64
    bm = bmesh.new()
    # shell = lofted ring sections; angle a around the seat (back faces +x), height grows toward the back
    NA, NR = 48, 10
    rows = []
    for j in range(NR + 1):
        t = j / NR                               # 0 seat centre .. 0.6 seat edge .. 1 top of back
        row = []
        for i in range(NA):
            a = 2 * math.pi * i / NA
            back = 0.5 + 0.5 * math.cos(a)       # 1 at back (+x), 0 at front
            if t <= 0.6:
                r = 0.205 * (t / 0.6) ** 0.8; z = 0.012 * math.sin(t / 0.6 * math.pi)
            else:
                u = (t - 0.6) / 0.4
                hb = 0.04 + 0.23 * back ** 1.6       # back rises, front edge stays low
                r = 0.205 + 0.012 * u - 0.01 * u * u * back
                z = hb * u
            row.append(bm.verts.new((x + r * math.cos(a), y + r * math.sin(a) * 1.04, sz + z)))
        rows.append(row)
    for j in range(NR):
        for i in range(NA):
            bm.faces.new((rows[j][i], rows[j][(i + 1) % NA], rows[j + 1][(i + 1) % NA], rows[j + 1][i]))
    me = D.meshes.new('StoolShell'); bm.to_mesh(me); bm.free()
    o = D.objects.new('StoolShell', me); scn.collection.objects.link(o); me.materials.append(vel)
    so = o.modifiers.new('solid', 'SOLIDIFY'); so.thickness = 0.045; so.offset = -1
    sub = o.modifiers.new('sub', 'SUBSURF'); sub.levels = sub.render_levels = 2
    for p in me.polygons: p.use_smooth = True
    # frame: four slim splayed legs, a square footrest ring, a small mount under the seat
    def rod(p0, p1, r=0.008):
        d = Vector(p1) - Vector(p0)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=r, depth=d.length, location=(Vector(p0) + Vector(p1)) / 2)
        c = bpy.context.active_object; c.name = 'StoolLeg'; c.rotation_euler = d.to_track_quat('Z', 'Y').to_euler(); c.data.materials.append(blk)
        for p in c.data.polygons: p.use_smooth = True
        return c
    feet = []
    for k in range(4):
        a = math.pi / 4 + k * math.pi / 2
        top = (x + 0.085 * math.cos(a), y + 0.085 * math.sin(a), sz - 0.01); bot = (x + 0.2 * math.cos(a), y + 0.2 * math.sin(a), 0.0)
        rod(top, bot); feet.append(Vector(bot) + (Vector(top) - Vector(bot)) * (0.27 / sz))
    for k in range(4): rod(feet[k], feet[(k + 1) % 4], 0.007)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.1, depth=0.02, location=(x, y, sz - 0.012)); m_ = bpy.context.active_object; m_.name = 'StoolLeg'; m_.data.materials.append(blk)
for yy in (1.24, 1.8, 2.37): stool(3.44, yy)
bpy.ops.wm.save_as_mainfile(filepath=ROOT + '/course2.blend')
print('REMODEL_SAVED')
