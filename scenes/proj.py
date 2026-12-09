# blender -b house.blend -P scenes/proj.py -- <shots> <mode: still|film> [frames]
# Projects each real listing photo from its solved camera onto the 3D rooms and renders a gentle camera move.
import bpy, sys, json, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
names = a[0].split(','); MODE = a[1]; N = int(a[2]) if len(a) > 2 else 84
ROOT = os.environ.get('PROJECT_ROOT', os.getcwd()); cams = json.load(open(ROOT + '/cams.json'))
scn = bpy.context.scene
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'METAL'; prefs.get_devices()
for d in prefs.devices: d.use = True
cy = scn.cycles; cy.device = 'GPU'; cy.samples = 16; cy.use_denoising = False; cy.use_adaptive_sampling = False
cy.max_bounces = 0; cy.diffuse_bounces = 0; cy.glossy_bounces = 0; cy.transmission_bounces = 0; cy.transparent_max_bounces = 0
scn.view_settings.view_transform = 'Standard'; scn.view_settings.look = 'None'; scn.view_settings.exposure = 0; scn.view_settings.gamma = 1
scn.render.resolution_x = 1920; scn.render.resolution_y = 1080; scn.render.fps = 24
scn.render.image_settings.file_format = 'PNG'; scn.render.use_overwrite = False
scn.render.filter_size = 1.2
W, H = 2560, 1707
# hide what the photos should show instead of my fake stand-ins: trees, leaf cards, lights' glow objects
for ob in bpy.data.objects:
    if ob.type == 'LIGHT': ob.hide_render = True
    if ob.type != 'MESH': continue
    mn = ob.data.materials[0].name if ob.data.materials and ob.data.materials[0] else ''
    PROPS = ('Chair', 'DeckTable', 'DeckPot', 'DeckSnake', 'Tray', 'Diffuser', 'Reed', 'Knot', 'Letterboard', 'LetterFrame', 'SidePlant', 'SidePot')
    if ob.name.startswith(('Oak', 'TreeLine', 'Neighbour') + PROPS) or mn.startswith(('OakLeaf', 'LeafPlant', 'SnakeLeaf')) or (ob.parent and ob.parent.name.startswith(('Chair', 'Tray'))):
        ob.hide_render = True
# far backdrop sphere so sky / distant trees in the photo have something to land on
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=80, location=(4, 4, 0))
dome = bpy.context.active_object; dome.name = 'ProjDome'
for p in dome.data.polygons: p.use_smooth = True
world = scn.world
if world and world.node_tree:
    world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0

def proj_material(n):
    c = cams[n]
    pc = bpy.data.objects.new('proj_' + n, None); scn.collection.objects.link(pc)
    pc.location = c['pos']; pc.rotation_euler = (math.pi / 2, 0, math.radians(c['psi'] - 90))
    m = bpy.data.materials.new('Proj_' + n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    L = nt.links.new
    def N_(t, **kw):
        nd = nt.nodes.new(t)
        for k, v in kw.items():
            if k in nd.inputs: nd.inputs[k].default_value = v
            else: setattr(nd, k, v)
        return nd
    out = N_('ShaderNodeOutputMaterial'); em = N_('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.0
    tc = N_('ShaderNodeTexCoord'); tc.object = pc
    sep = N_('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], sep.inputs[0])
    def math_(op, x, y):
        nd = N_('ShaderNodeMath', operation=op)
        for i, v in enumerate((x, y)):
            if isinstance(v, (int, float)): nd.inputs[i].default_value = v
            else: L(v, nd.inputs[i])
        return nd.outputs[0]
    negz = math_('MULTIPLY', sep.outputs['Z'], -1.0)
    negz = math_('MAXIMUM', negz, 0.001)
    xr = math_('DIVIDE', sep.outputs['X'], negz); yr = math_('DIVIDE', sep.outputs['Y'], negz)
    f = c['f']
    u = math_('ADD', math_('MULTIPLY', xr, f / W), 0.5)
    # pixel row from top = yh - f*yr ; v (bottom-up) = 1 - row/H
    v = math_('SUBTRACT', 1.0, math_('DIVIDE', math_('SUBTRACT', c['yh'], math_('MULTIPLY', yr, f)), H))
    cmb = N_('ShaderNodeCombineXYZ'); L(u, cmb.inputs['X']); L(v, cmb.inputs['Y'])
    it = N_('ShaderNodeTexImage'); it.image = bpy.data.images.load(f'{ROOT}/photos/{n}.jpg'); it.interpolation = 'Cubic'; it.extension = 'EXTEND'
    L(cmb.outputs[0], it.inputs['Vector']); L(it.outputs['Color'], em.inputs['Color']); L(em.outputs[0], out.inputs['Surface'])
    return m

MOVES = {'p14': (0.24, 0.0, 0.0), 'p05': (0.2, 0.0, 0.0), 'p02': (0.08, 0.14, 0.0), 'p11': (0.3, 0.0, 0.0), 'p01': (0.3, 0.0, 0.0), 'p06': (0.22, 0.0, 0.0)}
meshes = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render]
for n in names:
    m = proj_material(n)
    for o in meshes:
        o.data.materials.clear(); o.data.materials.append(m)
        o.material_slots[0].link = 'DATA'
    c = cams[n]
    cd = bpy.data.cameras.new('c_' + n); cam = bpy.data.objects.new('cam_' + n, cd); scn.collection.objects.link(cam)
    cam.rotation_euler = (math.pi / 2, 0, math.radians(c['psi'] - 90))
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = c['f'] / W * 36 * 1.06
    cd.shift_y = (c['yh'] - H / 2) / W * 1.06; cd.clip_start = 0.05; cd.clip_end = 500
    scn.camera = cam
    psi = math.radians(c['psi']); fwd = Vector((math.cos(psi), math.sin(psi), 0)); rgt = Vector((fwd.y, -fwd.x, 0))
    fm, rm, um = MOVES[n]; delta = fwd * fm + rgt * rm + Vector((0, 0, um))
    p0 = Vector(c['pos']); p1 = p0 + delta
    frames = [1] if MODE == 'still' else ([N] if MODE == 'end' else range(1, N + 1))
    for fr in frames:
        out = f'{ROOT}/renders/proj/{n}_{fr:04d}.png' if MODE == 'film' else f'{ROOT}/renders/proj/{MODE}_{n}.png'
        if MODE == 'film' and os.path.exists(out): continue
        t = (fr - 1) / max(N - 1, 1); t = t * t * (3 - 2 * t) * 0.6 + t * 0.4
        cam.location = p0.lerp(p1, 0.0 if MODE == 'still' else t)
        scn.render.filepath = out
        bpy.ops.render.render(write_still=True)
print('PROJ_DONE', names)
