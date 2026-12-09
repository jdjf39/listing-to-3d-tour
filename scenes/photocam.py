# blender -b house.blend -P scenes/photocam.py -- p01,p02 [samples] [width]
# Renders the 3D house from the exact solved camera of each listing photo.
import bpy, sys, json, math, os
a = sys.argv[sys.argv.index('--') + 1:]
names = a[0].split(','); samples = int(a[1]) if len(a) > 1 else 32; Wout = int(a[2]) if len(a) > 2 else 960
ROOT = os.environ.get('PROJECT_ROOT', os.getcwd()); cams = json.load(open(ROOT + '/cams.json'))
scn = bpy.context.scene
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'METAL'; prefs.get_devices()
for d in prefs.devices: d.use = True
scn.cycles.device = 'GPU'; scn.cycles.samples = samples
W, H = 2560, 1707
for n in names:
    c = cams[n]
    cd = bpy.data.cameras.new(n); cam = bpy.data.objects.new(n, cd); scn.collection.objects.link(cam)
    cam.location = c['pos']; cam.rotation_euler = (math.pi / 2, 0, math.radians(c['psi'] - 90))
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = c['f'] / W * 36
    cd.shift_y = (c['yh'] - H / 2) / W; cd.clip_start = 0.05; cd.clip_end = 400
    scn.camera = cam; scn.render.resolution_x = Wout; scn.render.resolution_y = round(Wout * H / W)
    scn.view_settings.exposure = 0.6 + c.get('exp', 0)
    scn.render.filepath = f'{ROOT}/renders/test/m_{n}.png'
    bpy.ops.render.render(write_still=True)
