# blender -b house.blend -P scenes/film.py -- <shot,shot,...>   (resumable: skips frames already on disk)
import bpy, sys, json, math, os
from mathutils import Vector
names = sys.argv[sys.argv.index('--') + 1].split(',')
ROOT = os.environ.get('PROJECT_ROOT', os.getcwd()); cams = json.load(open(ROOT + '/cams.json'))
scn = bpy.context.scene
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'METAL'; prefs.get_devices()
for d in prefs.devices: d.use = True
scn.cycles.device = 'GPU'; scn.cycles.samples = 48
scn.render.resolution_x = 1280; scn.render.resolution_y = 720; scn.render.fps = 24
scn.render.image_settings.file_format = 'PNG'; scn.render.use_overwrite = False
W, H = 2560, 1707; N = 84
# move per shot: (forward metres, right metres, up metres), split around the photo pose
MOVES = {'p14': (0.7, 0.0, 0.0), 'p05': (0.4, 0.0, 0.0), 'p02': (0.0, 0.45, 0.0), 'p11': (0.35, 0.0, 0.0),
         'p01': (0.32, 0.0, 0.0), 'p06': (0.25, 0.0, 0.02)}
for n in names:
    c = cams[n]
    cd = bpy.data.cameras.new(n); cam = bpy.data.objects.new('film_' + n, cd); scn.collection.objects.link(cam)
    psi = math.radians(c['psi']); fwd = Vector((math.cos(psi), math.sin(psi), 0)); rgt = Vector((fwd.y, -fwd.x, 0))
    f, r, u = MOVES[n]; delta = fwd * f + rgt * r + Vector((0, 0, u))
    p0 = Vector(c['pos']) - delta * 0.15; p1 = Vector(c['pos']) + delta * 0.85
    cam.rotation_euler = (math.pi / 2, 0, psi - math.pi / 2)
    cd.sensor_fit = 'HORIZONTAL'; cd.sensor_width = 36; cd.lens = c['f'] / W * 36
    cd.shift_y = (c['yh'] - H / 2) / W * 0.6; cd.clip_start = 0.05; cd.clip_end = 400
    scn.camera = cam; scn.view_settings.exposure = 0.6 + c.get('exp', 0)
    for fr in range(1, N + 1):
        out = f'{ROOT}/renders/film/{n}_{fr:04d}.png'
        if os.path.exists(out): continue
        t = (fr - 1) / (N - 1); t = t * t * (3 - 2 * t) * 0.5 + t * 0.5   # gentle ease
        cam.location = p0.lerp(p1, t)
        scn.render.filepath = out
        bpy.ops.render.render(write_still=True)
print('FILM_DONE', names)
