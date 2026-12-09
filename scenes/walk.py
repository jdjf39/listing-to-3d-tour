# blender -b house.blend -P scenes/walk.py -- <area> <p,p,p,...> [mode=film|test]
# Matterport-style walkthrough: camera glides between real listing-photo viewpoints; each frame blends the two
# nearest photos projected onto the 3D rooms, with depth tests so a photo only paints what it actually saw.
import bpy, sys, json, math, os
from mathutils import Vector, Matrix, Quaternion
a = sys.argv[sys.argv.index('--') + 1:]
AREA = a[0]; SEQ = a[1].split(','); MODE = a[2] if len(a) > 2 else 'film'
ROOT = os.environ.get('PROJECT_ROOT', os.getcwd()); cams = json.load(open(ROOT + '/cams_all.json'))
scn = bpy.context.scene
prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'METAL'; prefs.get_devices()
for d in prefs.devices: d.use = True
cy = scn.cycles; cy.device = 'GPU'; cy.samples = 12; cy.use_denoising = False; cy.use_adaptive_sampling = False
cy.max_bounces = 0
scn.view_settings.view_transform = 'Standard'; scn.view_settings.look = 'None'; scn.view_settings.exposure = 0
scn.render.resolution_x = 1920; scn.render.resolution_y = 1080; scn.render.fps = 24
scn.render.image_settings.file_format = 'PNG'; scn.render.use_overwrite = False; scn.render.filter_size = 1.2
if scn.world and scn.world.node_tree: scn.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0
exec(open(ROOT + '/scenes/proj_common.py').read())
hide_standins()
W0, H0 = 2560, 1707
def P(n):
    c = cams[n]; w, h = c.get('W', W0), c.get('H', H0)
    R, f, cx, cyy = cam_params(c, w, h)
    return dict(n=n, pos=Vector(c['pos']), q=R.to_quaternion(), R=R, f=f, cx=cx, cy=cyy, W=w, H=h)
PP = {n: P(n) for n in SEQ}
empties = {}
for n, p in PP.items():
    e = bpy.data.objects.new('pe_' + n, None); scn.collection.objects.link(e)
    e.matrix_world = Matrix.Translation(p['pos']) @ p['R'].to_4x4(); empties[n] = e
mats = {}
def pair_mat(A, B):
    key = (A, B)
    if key in mats: return mats[key]
    m = bpy.data.materials.new(f'W_{A}_{B}'); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    def N_(t, **kw):
        nd = nt.nodes.new(t)
        for k, v in kw.items():
            if k in nd.inputs: nd.inputs[k].default_value = v
            else: setattr(nd, k, v)
        return nd
    def M_(op, x, y=None):
        nd = N_('ShaderNodeMath', operation=op)
        for i, v in enumerate((x, y)):
            if v is None: continue
            if isinstance(v, (int, float)): nd.inputs[i].default_value = v
            else: L(v, nd.inputs[i])
        return nd.outputs[0]
    def branch(n):
        p = PP[n]
        tc = N_('ShaderNodeTexCoord'); tc.object = empties[n]
        sp = N_('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sp.inputs[0])
        zf = M_('MAXIMUM', M_('MULTIPLY', sp.outputs['Z'], -1.0), 0.001)
        u = M_('DIVIDE', M_('ADD', M_('MULTIPLY', M_('DIVIDE', sp.outputs['X'], zf), p['f']), p['cx']), p['W'])
        v = M_('SUBTRACT', 1.0, M_('DIVIDE', M_('SUBTRACT', p['cy'], M_('MULTIPLY', M_('DIVIDE', sp.outputs['Y'], zf), p['f'])), p['H']))
        uv = N_('ShaderNodeCombineXYZ'); L(u, uv.inputs['X']); L(v, uv.inputs['Y'])
        ti = N_('ShaderNodeTexImage'); ti.image = bpy.data.images.load(f'{ROOT}/photos/{n}.jpg', check_existing=True); ti.interpolation = 'Cubic'; ti.extension = 'EXTEND'
        L(uv.outputs[0], ti.inputs['Vector'])
        td = N_('ShaderNodeTexImage'); td.image = bpy.data.images.load(f'{ROOT}/renders/depth/{n}.png', check_existing=True)
        td.image.colorspace_settings.name = 'Non-Color'; td.interpolation = 'Closest'; td.extension = 'EXTEND'
        L(uv.outputs[0], td.inputs['Vector'])
        dm = M_('MULTIPLY', td.outputs['Color'], 100.0)
        vis = M_('LESS_THAN', zf, M_('ADD', M_('MULTIPLY', dm, 1.025), 0.05))
        inside = M_('MULTIPLY', M_('MULTIPLY', M_('GREATER_THAN', u, 0.0), M_('LESS_THAN', u, 1.0)), M_('MULTIPLY', M_('GREATER_THAN', v, 0.0), M_('LESS_THAN', v, 1.0)))
        front = M_('LESS_THAN', sp.outputs['Z'], 0.0)
        return ti.outputs['Color'], M_('MULTIPLY', M_('MULTIPLY', vis, inside), front), M_('MULTIPLY', inside, front)
    ca, va, ia = branch(A); cb, vb, ib = branch(B)
    s = N_('ShaderNodeValue'); s.name = 'S'; s.outputs[0].default_value = 0.0
    wa = M_('MULTIPLY', va, M_('SUBTRACT', 1.0, s.outputs[0])); wb = M_('MULTIPLY', vb, s.outputs[0])
    den = M_('ADD', wa, wb)
    fac = M_('DIVIDE', wb, M_('ADD', den, 1e-6))
    # fallback when neither photo saw the point: whichever photo frames it, by schedule
    fia = M_('MULTIPLY', ia, M_('SUBTRACT', 1.0, s.outputs[0])); fib = M_('MULTIPLY', ib, s.outputs[0])
    ffac = M_('DIVIDE', M_('ADD', fib, 1e-6), M_('ADD', M_('ADD', fia, fib), 2e-6))
    blend = N_('ShaderNodeMix', data_type='RGBA'); L(fac, blend.inputs['Factor']); L(ca, blend.inputs['A']); L(cb, blend.inputs['B'])
    fb = N_('ShaderNodeMix', data_type='RGBA'); L(ffac, fb.inputs['Factor']); L(ca, fb.inputs['A']); L(cb, fb.inputs['B'])
    fin = N_('ShaderNodeMix', data_type='RGBA'); L(M_('GREATER_THAN', den, 0.001), fin.inputs['Factor'])
    L(fb.outputs['Result'], fin.inputs['A']); L(blend.outputs['Result'], fin.inputs['B'])
    em = N_('ShaderNodeEmission'); out = N_('ShaderNodeOutputMaterial')
    L(fin.outputs['Result'], em.inputs['Color']); L(em.outputs[0], out.inputs['Surface'])
    mats[key] = m; return m
meshes = vis_meshes()
cur = [None]
def use(m):
    if cur[0] is m: return
    for o in meshes:
        o.data.materials.clear(); o.data.materials.append(m)
    cur[0] = m
cd = bpy.data.cameras.new('walk'); cam = bpy.data.objects.new('walkcam', cd); scn.collection.objects.link(cam); scn.camera = cam
cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.clip_start = 0.05; cd.clip_end = 500
ZOOM = 1.05
def set_cam(pos, q, f_over_w, shy):
    cam.matrix_world = Matrix.Translation(pos) @ q.to_matrix().to_4x4()
    cd.lens = f_over_w * 36 * ZOOM; cd.shift_y = shy * ZOOM
def intr(p): return p['f'] / p['W'], (p['cy'] - p['H'] / 2) / p['W']
def ss(t): t = min(max(t, 0.0), 1.0); return t * t * (3 - 2 * t)
FPS = 24; HOLD = int(float(os.environ.get('HOLD', '1.3')) * FPS); GLIDE = int(float(os.environ.get('GLIDE', '2.6')) * FPS)
DRIFT = float(os.environ.get('DRIFT', '0.05'))
plan = []   # (A, B, t_pose, s_blend)
for i, n in enumerate(SEQ):
    for k in range(HOLD): plan.append((n, SEQ[i + 1] if i + 1 < len(SEQ) else n, 0.0, 0.0, k / HOLD))
    if i + 1 < len(SEQ):
        for k in range(GLIDE):
            t = (k + 1) / (GLIDE + 1); plan.append((n, SEQ[i + 1], ss(t), ss((t - 0.4) / 0.2), None))
frames = range(len(plan)) if MODE == 'film' else [int(x) for x in a[3].split(',')]
print('PLAN', AREA, len(plan), 'frames')
for fi in frames:
    A, B, t, s, hk = plan[fi]
    out = f'{ROOT}/renders/walk/{AREA}_{fi:04d}.png'
    if os.path.exists(out) and MODE == 'film': continue
    pa, pb = PP[A], PP[B]
    pos = pa['pos'].lerp(pb['pos'], t); q = pa['q'].slerp(pb['q'], t)
    fa, sa = intr(pa); fb_, sb = intr(pb)
    if hk is not None:   # tiny drift forward while holding on a photo
        fwd = q.to_matrix() @ Vector((0, 0, -1)); pos = pos + fwd * DRIFT * ss(hk)
    set_cam(pos, q, fa + (fb_ - fa) * t, sa + (sb - sa) * t)
    m = pair_mat(A, B); use(m); m.node_tree.nodes['S'].outputs[0].default_value = s
    scn.render.filepath = out
    bpy.ops.render.render(write_still=True)
print('WALK_DONE', AREA)
