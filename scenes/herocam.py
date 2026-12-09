# blender -b hero.blend -P scenes/herocam.py -- <shots> <still|film> [width] [samples]
import bpy, sys, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
names = a[0].split(','); MODE = a[1]; Wd = int(a[2]) if len(a) > 2 else 540; SPP = int(a[3]) if len(a) > 3 else 64
ROOT = os.environ.get('PROJECT_ROOT', os.getcwd()); scn = bpy.context.scene
prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'METAL'; prefs.get_devices()
for d in prefs.devices: d.use = True
scn.cycles.device = 'GPU'; scn.cycles.samples = SPP
scn.render.resolution_x = Wd; scn.render.resolution_y = Wd * 16 // 9; scn.render.fps = 24
scn.render.image_settings.file_format = 'PNG'; scn.render.use_overwrite = False
X1 = 7.54
# name: (start pos, end pos, look-at target, lens mm, f-stop, exposure)
SHOTS = {
 'ext':  ((X1 + 6.6, 2.5, 1.25), (X1 + 5.2, 2.45, 1.3), (X1, 2.36, 1.15), 32, 5.6, 0.6),
 'deck': ((X1 + 1.25, 7.3, 1.05), (X1 + 1.2, 6.2, 1.05), (X1 + 0.5, 2.5, 0.8), 24, 4.0, 1.3),
 'liv':  ((3.1, 3.45, 1.25), (3.55, 3.2, 1.22), (6.6, 1.5, 0.85), 22, 4.0, 1.9),
 'bed':  ((3.95, 4.75, 1.2), (4.25, 5.0, 1.15), (6.0, 6.7, 0.65), 22, 4.0, 1.9),
 'kit':  ((4.75, 3.3, 1.2), (4.55, 2.75, 1.2), (1.3, 1.25, 1.05), 30, 4.0, 2.2),
 'sofa': ((5.95, 2.35, 0.95), (5.7, 2.2, 0.92), (5.0, 0.85, 0.55), 50, 2.2, 1.9),
}
N = 72
for n in names:
    p0, p1, tg, lens, fs, ex = SHOTS[n]
    cd = bpy.data.cameras.new(n); cam = bpy.data.objects.new('hc_' + n, cd); scn.collection.objects.link(cam); scn.camera = cam
    cd.sensor_fit = 'AUTO'; cd.sensor_width = 36; cd.lens = lens; cd.clip_start = 0.05; cd.clip_end = 600
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fs
    scn.view_settings.exposure = ex + float(os.environ.get('EXP', '0'))
    frames = [N // 2] if MODE == 'still' else range(1, N + 1)
    for fr in frames:
        out = f'{ROOT}/renders/hero/{n}_{fr:04d}.png' if MODE == 'film' else f'{ROOT}/renders/hero/still_{n}.png'
        if MODE == 'film' and os.path.exists(out): continue
        t = (fr - 1) / (N - 1); t = t * t * (3 - 2 * t) * 0.4 + t * 0.6
        pos = Vector(p0).lerp(Vector(p1), t); cam.location = pos
        d = Vector(tg) - pos; cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
        cd.dof.focus_distance = d.length
        scn.render.filepath = out; scn.render.use_overwrite = True if MODE == 'still' else False
        bpy.ops.render.render(write_still=True)
print('HEROCAM_DONE')
