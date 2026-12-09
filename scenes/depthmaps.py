# blender -b house.blend -P scenes/depthmaps.py -- cams.json p01,p02   -> renders/depth/<n>.exr (planar depth, metres, 1280x853)
import bpy, sys, json, math, os
from mathutils import Matrix
a = sys.argv[sys.argv.index('--') + 1:]
ROOT = os.environ.get('PROJECT_ROOT', os.getcwd()); cams = json.load(open(ROOT + '/' + a[0])); names = a[1].split(',')
scn = bpy.context.scene
prefs = bpy.context.preferences.addons['cycles'].preferences; prefs.compute_device_type = 'METAL'; prefs.get_devices()
for d in prefs.devices: d.use = True
cy = scn.cycles; cy.device = 'GPU'; cy.samples = 1; cy.use_denoising = False; cy.max_bounces = 0
scn.view_settings.view_transform = 'Raw'; scn.view_settings.look = 'None'; scn.view_settings.exposure = 0
scn.render.filter_size = 0.01
scn.render.resolution_x = 1280; scn.render.resolution_y = 853
scn.render.image_settings.file_format = 'PNG'; scn.render.image_settings.color_depth = '16'; scn.render.image_settings.color_mode = 'BW'
scn.render.dither_intensity = 0
if scn.world and scn.world.node_tree: scn.world.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.0
exec(open(ROOT + '/scenes/proj_common.py').read())
hide_standins()
W, H = 2560, 1707
for n in names:
    c = cams[n]
    cw, ch = c.get('W', W), c.get('H', H)
    scn.render.resolution_x = round(1280 * cw / max(cw, ch) * (max(cw, ch) / cw if cw >= ch else 1)) if False else (1280 if cw >= ch else 853)
    scn.render.resolution_y = 853 if cw >= ch else 1280
    cam = make_camera(n, c, cw, ch)
    m = bpy.data.materials.new('D_' + n); m.use_nodes = True; nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); em = nt.nodes.new('ShaderNodeEmission')
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.object = cam
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    mul = nt.nodes.new('ShaderNodeMath'); mul.operation = 'MULTIPLY'; mul.inputs[1].default_value = -0.01
    nt.links.new(sep.outputs['Z'], mul.inputs[0]); nt.links.new(mul.outputs[0], em.inputs['Color'])
    nt.links.new(em.outputs[0], out.inputs['Surface'])
    for o in vis_meshes(): o.data.materials.clear(); o.data.materials.append(m)
    scn.camera = cam; scn.render.filepath = f'{ROOT}/renders/depth/{n}.png'
    bpy.ops.render.render(write_still=True)
print('DEPTH_DONE')
