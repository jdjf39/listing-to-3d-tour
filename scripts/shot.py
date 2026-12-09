# blender -b -P shot.py -- <shot_json> <out_prefix> [still]
# Builds a depth-displaced mesh from one listing photo, flies a camera through it.
import bpy, sys, json, math, numpy as np, os
from mathutils import Vector, Euler

argv = sys.argv[sys.argv.index('--') + 1:]
S = json.loads(argv[0]); OUT = argv[1]; STILL = len(argv) > 2 and argv[2] == 'still'
ROOT = os.environ.get('PROJECT_ROOT', os.getcwd())
name = S['photo']; hfov = math.radians(S.get('hfov', 85))

bpy.ops.wm.read_factory_settings(use_empty=True)
scn = bpy.context.scene
img = bpy.data.images.load(f'{ROOT}/photos/{name}.jpg')
W, H = img.size
tx = math.tan(hfov / 2); ty = tx * H / W

# ---- mesh from depth -------------------------------------------------------
d = np.load(f'{ROOT}/depth/{name}.npy')
d = np.clip(d, None, S.get('far', 40.0))
GX = S.get('grid', 420); GY = int(round(GX * H / W))
M = S.get('margin', 0.1)
u = np.linspace(-M, 1 + M, GX); v = np.linspace(-M, 1 + M, GY)
ys = np.clip((v * (H - 1)).round().astype(int), 0, H - 1); xs = np.clip((u * (W - 1)).round().astype(int), 0, W - 1)
# light blur of depth to soften stair-steps
from numpy.lib.stride_tricks import sliding_window_view as swv
pad = np.pad(d, 2, mode='edge'); d = swv(pad, (5, 5)).mean(axis=(2, 3))
D = d[np.ix_(ys, xs)]
U, V = np.meshgrid(u, v)
X = (U - 0.5) * 2 * tx * D; Y = (0.5 - V) * 2 * ty * D; Z = -D
verts = np.stack([X, Y, Z], -1).reshape(-1, 3)
idx = np.arange(GX * GY).reshape(GY, GX)
a = idx[:-1, :-1].ravel(); b = idx[:-1, 1:].ravel(); c = idx[1:, 1:].ravel(); e = idx[1:, :-1].ravel()
faces = np.stack([a, e, c, b], -1)
me = bpy.data.meshes.new('photo'); me.from_pydata(verts.tolist(), [], faces.tolist()); me.update()
uvl = me.uv_layers.new()
uvs = np.stack([U.ravel(), 1 - V.ravel()], -1)
loop_uv = uvs[np.array([l.vertex_index for l in me.loops])]
uvl.data.foreach_set('uv', loop_uv.ravel())
ob = bpy.data.objects.new('photo', me); scn.collection.objects.link(ob)
for p in me.polygons: p.use_smooth = True

# ---- material: emission of the photo + animated glow on the brightest parts ----
mat = bpy.data.materials.new('m'); mat.use_nodes = True
nt = mat.node_tree; nt.nodes.clear()
o = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
it = nt.nodes.new('ShaderNodeTexImage'); it.image = img; it.interpolation = 'Cubic'; it.extension = 'EXTEND'
bw = nt.nodes.new('ShaderNodeRGBToBW'); mr = nt.nodes.new('ShaderNodeMapRange')
mr.inputs['From Min'].default_value = S.get('glow_lo', 0.86); mr.inputs['From Max'].default_value = 1.0
mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'
add = nt.nodes.new('ShaderNodeMath'); add.operation = 'ADD'; add.inputs[1].default_value = 1.0
glow = nt.nodes.new('ShaderNodeValue'); glow.name = 'glow'
L = nt.links.new
L(it.outputs['Color'], em.inputs['Color']); L(it.outputs['Color'], bw.inputs[0])
L(bw.outputs[0], mr.inputs['Value']); L(mr.outputs[0], mul.inputs[0]); L(glow.outputs[0], mul.inputs[1])
L(mul.outputs[0], add.inputs[0]); L(add.outputs[0], em.inputs['Strength']); L(em.outputs[0], o.inputs['Surface'])
me.materials.append(mat)
gk = S.get('glow', [[0, 0.0]])
for f, val in gk:
    glow.outputs[0].default_value = val; glow.outputs[0].keyframe_insert('default_value', frame=f)

# ---- camera ------------------------------------------------------------------
N = S['frames']
scn.frame_start = 1; scn.frame_end = N; scn.render.fps = 30
cam_d = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cam_d); scn.collection.objects.link(cam)
scn.camera = cam
cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_height = 24; cam_d.clip_start = 0.05; cam_d.clip_end = 500

def ang(frac_x, frac_y):
    # yaw/pitch that point the camera at a given fraction of the photo
    yaw = math.atan((frac_x - 0.5) * 2 * tx); pitch = math.atan((0.5 - frac_y) * 2 * ty)
    return pitch, -yaw

def depth_at(fx, fy):
    yy = int(min(H - 1, max(0, fy * H))); xx = int(min(W - 1, max(0, fx * W)))
    return float(d[yy, xx])

vfov_photo = 2 * math.atan(ty)
keys = S['keys']  # list of {f, loc:[x,y,z], look:[fx,fy], zoom, roll, focus:[fx,fy]}
for k in keys:
    f = k['f']
    cam.location = Vector(k.get('loc', [0, 0, 0]))
    p, yw = ang(*k.get('look', [0.5, 0.5]))
    cam.rotation_euler = Euler((p, yw, math.radians(k.get('roll', 0))), 'XYZ')
    vf = vfov_photo * k.get('zoom', 0.8)
    cam_d.lens = 12 / math.tan(vf / 2)
    cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_euler', frame=f)
    cam_d.keyframe_insert('lens', frame=f)
    if 'focus' in k:
        fd = depth_at(*k['focus'])
        dz = math.dist(k.get('loc', [0, 0, 0]), (0, 0, 0))
        cam_d.dof.focus_distance = max(0.2, fd - (-k.get('loc', [0, 0, 0])[2]))
        cam_d.dof.keyframe_insert('focus_distance', frame=f)
cam_d.dof.use_dof = S.get('dof', True); cam_d.dof.aperture_fstop = S.get('fstop', 2.0)
for fc in (cam.animation_data.action.fcurves if hasattr(cam.animation_data.action, 'fcurves') else []):
    for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'; kp.easing = 'AUTO'

# ---- render ------------------------------------------------------------------
scn.render.engine = 'BLENDER_EEVEE' if 'BLENDER_EEVEE' in [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items] else 'BLENDER_EEVEE_NEXT'
scn.render.resolution_x = 1080; scn.render.resolution_y = 1920; scn.render.resolution_percentage = 100
scn.view_settings.view_transform = 'Standard'; scn.view_settings.look = 'None'
scn.render.use_motion_blur = True; scn.render.motion_blur_shutter = 0.5
try: scn.eevee.taa_render_samples = 32
except Exception: pass
world = bpy.data.worlds.new('w'); scn.world = world; world.use_nodes = True
world.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
scn.render.image_settings.file_format = 'PNG'
if STILL:
    for fr in S.get('still_frames', [1, N // 2, N]):
        scn.frame_set(fr); scn.render.filepath = f'{OUT}_{fr:03d}.png'
        bpy.ops.render.render(write_still=True)
else:
    scn.render.filepath = OUT + '_'
    bpy.ops.render.render(animation=True)
