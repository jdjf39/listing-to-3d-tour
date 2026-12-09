# blender -b house.blend -P scenes/cam.py -- '<json>'   json: {out, loc, tgt, lens, w, h, samples, frame}
import bpy, sys, json, math
from mathutils import Vector
a = json.loads(sys.argv[sys.argv.index('--') + 1])
scn = bpy.context.scene
cd = bpy.data.cameras.new('cam'); cam = bpy.data.objects.new('cam', cd); scn.collection.objects.link(cam)
cam.location = a['loc']
cam.rotation_euler = (Vector(a['tgt']) - Vector(a['loc'])).to_track_quat('-Z', 'Y').to_euler()
cd.lens = a.get('lens', 16); cd.sensor_width = 36; cd.clip_start = 0.05; cd.clip_end = 400
if a.get('fstop'):
    cd.dof.use_dof = True; cd.dof.aperture_fstop = a['fstop']; cd.dof.focus_distance = a.get('focus', 3)
scn.camera = cam
scn.render.resolution_x = a.get('w', 960); scn.render.resolution_y = a.get('h', 640)
scn.cycles.samples = a.get('samples', 32)
scn.view_settings.exposure = a.get('exp', 0.0)
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'METAL'; prefs.get_devices()
for d in prefs.devices: d.use = True
scn.cycles.device = 'GPU'
scn.render.filepath = a['out']
bpy.ops.render.render(write_still=True)
