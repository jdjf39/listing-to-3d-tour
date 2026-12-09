import bpy, sys, json, os
a = sys.argv[sys.argv.index('--') + 1:]
ROOT = os.environ.get('PROJECT_ROOT', os.getcwd()); cams = json.load(open(ROOT + '/' + a[0])); names = a[1].split(',')
exec(open(ROOT + '/scenes/proj_common.py').read())
scn = bpy.context.scene; scn.render.engine = 'BLENDER_WORKBENCH'
sh = scn.display.shading; sh.light = 'STUDIO'; sh.color_type = 'MATERIAL'; sh.show_cavity = True
for n in names:
    c = cams[n]; cw, ch = c.get('W', 2560), c.get('H', 1707)
    scn.render.resolution_x = 960 if cw >= ch else 640; scn.render.resolution_y = 640 if cw >= ch else 960
    scn.camera = make_camera(n, c, cw, ch); scn.render.filepath = f'{ROOT}/renders/check/{n}.png'
    bpy.ops.render.render(write_still=True)
