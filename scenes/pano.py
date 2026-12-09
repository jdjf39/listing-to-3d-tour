# blender -b course2.blend -P scenes/pano.py -- <spots> <width> <samples> [suffix]
# 360 tour (iMeshh method): one equirectangular panoramic camera per standing spot, eye height, level, 2:1.
import bpy, sys, math, os
a = sys.argv[sys.argv.index('--') + 1:]
names = a[0].split(','); W = int(a[1]); SPP = int(a[2]); SUF = a[3] if len(a) > 3 else ''
ROOT = os.environ.get('PROJECT_ROOT', os.getcwd()); scn = bpy.context.scene
prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'METAL'; prefs.get_devices()
for d in prefs.devices: d.use = True
scn.cycles.device = 'GPU'; scn.cycles.samples = SPP
scn.render.resolution_x = W; scn.render.resolution_y = W // 2; scn.render.resolution_percentage = 100
scn.render.image_settings.file_format = 'JPEG'; scn.render.image_settings.quality = 92
X1 = 7.54
# name: (x, y, z eye, yaw the tour opens facing (deg, 0 = +x), exposure, outside)
SPOTS = {
 'liv':  (4.3, 2.7, 1.55, -30, 1.5, False),
 'kit':  (2.0, 2.5, 1.55, 200, 1.6, False),
 'bed':  (4.3, 5.1, 1.55, 45, 1.5, False),
 'deck': (X1 + 1.2, 4.1, 1.36, -90, -0.3, True),
 'front':(X1 + 5.6, 2.45, -1.3, 180, -0.9, True),
}
for n in names:
    x, y, z, yaw, ex, outside = SPOTS[n]
    cd = bpy.data.cameras.new('pano_' + n); cd.type = 'PANO'; cd.panorama_type = 'EQUIRECTANGULAR'
    cd.latitude_min = -math.pi / 2; cd.latitude_max = math.pi / 2
    cd.longitude_min = -math.pi; cd.longitude_max = math.pi; cd.clip_start = 0.05; cd.clip_end = 600
    cam = bpy.data.objects.new('pano_' + n, cd); scn.collection.objects.link(cam); scn.camera = cam
    cam.location = (x, y, z)
    # equirect centre column looks along camera -Z; rotate X 90 so it is level, Z picks the heading
    cam.rotation_euler = (math.pi / 2, 0, math.radians(yaw) - math.pi / 2)
    scn.view_settings.exposure = ex + float(os.environ.get('EXP', '0'))
    for o in bpy.data.objects:
        if o.name.startswith('CourseWin'): o.hide_render = outside
    scn.render.filepath = f'{ROOT}/renders/pano/{n}{SUF}.jpg'
    bpy.ops.render.render(write_still=True)
print('PANO_DONE')
