# blender -b course.blend -P scenes/coursecam.py -- <shots> <still|film> [width] [samples]
# Level cameras (course lesson 10: never tilt an interior camera; raise it and use lens shift instead).
import bpy, sys, math, os
from mathutils import Vector, Euler
a = sys.argv[sys.argv.index('--') + 1:]
names = a[0].split(','); MODE = a[1]; Wd = int(a[2]) if len(a) > 2 else 540; SPP = int(a[3]) if len(a) > 3 else 128
ROOT = os.environ.get('PROJECT_ROOT', os.getcwd()); scn = bpy.context.scene
prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'METAL'; prefs.get_devices()
for d in prefs.devices: d.use = True
scn.cycles.device = 'GPU'; scn.cycles.samples = SPP
scn.render.resolution_x = Wd; scn.render.resolution_y = Wd * 16 // 9; scn.render.fps = 24
scn.render.image_settings.file_format = 'PNG'; scn.render.image_settings.color_depth = '16'
X1 = 7.54
# name: (start, end, look-at target, lens mm, f-stop, exposure)
SHOTS = {
 'ext':  ((X1 + 6.6, 2.5, 1.35), (X1 + 5.4, 2.45, 1.35), (X1, 2.36, 1.2), 30, 8.0, -0.9),
 'deck': ((X1 + 1.3, 7.3, 1.25), (X1 + 1.25, 6.3, 1.25), (X1 + 0.5, 2.5, 0.9), 22, 5.6, -0.3),
 'liv':  ((3.1, 3.45, 1.3), (3.5, 3.22, 1.3), (6.6, 1.5, 1.0), 20, 5.6, 1.5),
 'bed':  ((3.95, 4.75, 1.3), (4.25, 5.0, 1.3), (6.0, 6.7, 0.9), 20, 5.6, 1.5),
 'kit':  ((4.75, 3.3, 1.3), (4.55, 2.8, 1.3), (1.3, 1.25, 1.1), 26, 5.6, 1.6),
 'sofa': ((5.95, 2.35, 0.95), (5.7, 2.2, 0.92), (5.0, 0.85, 0.55), 50, 2.2, 1.4),
}
N = 60
for n in names:
    p0, p1, tg, lens, fs, ex = SHOTS[n]
    cd = bpy.data.cameras.new(n); cam = bpy.data.objects.new('cc_' + n, cd); scn.collection.objects.link(cam); scn.camera = cam
    cd.sensor_fit = 'AUTO'; cd.sensor_width = 36; cd.lens = lens; cd.clip_start = 0.05; cd.clip_end = 600
    cd.dof.use_dof = fs < 4; cd.dof.aperture_fstop = fs
    scn.view_settings.exposure = ex + float(os.environ.get('EXP', '0'))
    outside = n in ('ext', 'deck')
    for o in bpy.data.objects:   # window lamps light the room only; on exterior shots they would flatten the facade
        if o.name.startswith('CourseWin'): o.hide_render = outside
    frames = [N // 2] if MODE == 'still' else range(1, N + 1)
    for fr in frames:
        out = f'{ROOT}/renders/course/{n}_{fr:04d}.png' if MODE == 'film' else f'{ROOT}/renders/course/still_{n}.png'
        if MODE == 'film' and os.path.exists(out): continue
        t = (fr - 1) / (N - 1); t = t * t * (3 - 2 * t) * 0.4 + t * 0.6
        pos = Vector(p0).lerp(Vector(p1), t); cam.location = pos
        d = Vector(tg) - pos; dh = math.hypot(d.x, d.y)
        cam.rotation_euler = Euler((math.pi / 2, 0, math.atan2(d.y, d.x) - math.pi / 2))
        cd.shift_y = max(-0.3, min(0.3, (d.z / dh) * lens / 36))
        cd.dof.focus_distance = d.length
        scn.render.filepath = out; scn.render.use_overwrite = MODE == 'still'
        bpy.ops.render.render(write_still=True)
print('COURSECAM_DONE')
