# blender -b hero.blend -P scenes/course.py  -> course.blend
# Applies the Chocofur archviz course: photographer lighting rig, light-passing glass, course material values, course Cycles settings.
import bpy, math, os
from mathutils import Vector
ROOT = os.environ.get('PROJECT_ROOT', os.getcwd()); scn = bpy.context.scene; D = bpy.data
X1, Y1, H = 7.54, 7.652, 2.93
LIV_DOOR = (1.44, 3.29); BED_DOOR = (5.02, 6.85); KIT_WIN = (1.02, 1.60)
def P(m): return next((n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'), None) if m and m.use_nodes else None
def coll(name):
    c = D.collections.get(name)
    if not c: c = D.collections.new(name); scn.collection.children.link(c)
    return c
def light(name, kind, loc, energy, kelvin, **kw):
    ld = D.lights.new(name, kind); ld.energy = energy
    ld.use_temperature = True; ld.temperature = kelvin
    for k, v in kw.items(): setattr(ld, k, v)
    o = D.objects.new(name, ld); o.location = loc; coll('CourseLights').objects.link(o); return o
def aim(o, target):
    d = Vector(target) - o.location; o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
# ---------- 1. clear the old non-photographic lights (ceiling fills, neon glow panel, portals)
for o in list(D.objects):
    if o.type == 'LIGHT' and o.name.startswith(('Fill', 'NeonGlow', 'Portal', 'Sun')): D.objects.remove(o, do_unlink=True)
# practicals: real colour temperatures (lesson 27: 2700-3000 K for lamps), recessed cans subtle
for o in D.objects:
    if o.type != 'LIGHT': continue
    ld = o.data; ld.use_temperature = True
    if o.name.startswith('CanL'): ld.temperature = 3000; ld.energy = 6
    elif o.name.startswith('Lamp'): ld.temperature = 2700; ld.energy = 8
    elif o.name.startswith('ChanL'): ld.temperature = 2700; ld.energy = 60
# ---------- 2. world: sky gradient for ambient (lamp rig: weak neutral world), camera-ray split so the visible sky can glow
w = scn.world; nt = w.node_tree; nt.nodes.clear(); L = nt.links.new
out = nt.nodes.new('ShaderNodeOutputWorld')
sky = nt.nodes.new('ShaderNodeTexSky'); sky.sky_type = 'MULTIPLE_SCATTERING'
SUN_EL, SUN_AZ = float(os.environ.get('SUN_EL', '11')), float(os.environ.get('SUN_AZ', '-18'))  # azimuth from +x (east), negative = toward south
for k, v in dict(sun_disc=False, sun_elevation=math.radians(SUN_EL), sun_rotation=math.radians(90 - SUN_AZ), air_density=2.0, aerosol_density=2.6, dust_density=2.6, ozone_density=2.0, sun_intensity=0.4).items():
    try: setattr(sky, k, v)
    except Exception: pass
print('SKYPROPS', [p.identifier for p in sky.bl_rna.properties if 'dens' in p.identifier or 'sun' in p.identifier])
bg_light = nt.nodes.new('ShaderNodeBackground'); bg_light.inputs['Strength'].default_value = float(os.environ.get('WORLD', '0.35'))
bg_cam = nt.nodes.new('ShaderNodeBackground'); bg_cam.inputs['Strength'].default_value = float(os.environ.get('WORLD_CAM', '1.0'))
bg_gl = nt.nodes.new('ShaderNodeBackground'); bg_gl.inputs['Strength'].default_value = float(os.environ.get('WORLD_GLOSS', '0.9'))
for b in (bg_light, bg_cam, bg_gl): L(sky.outputs['Color'], b.inputs['Color'])
lp = nt.nodes.new('ShaderNodeLightPath')
m1 = nt.nodes.new('ShaderNodeMixShader'); L(lp.outputs['Is Glossy Ray'], m1.inputs[0]); L(bg_light.outputs[0], m1.inputs[1]); L(bg_gl.outputs[0], m1.inputs[2])
m2 = nt.nodes.new('ShaderNodeMixShader'); L(lp.outputs['Is Camera Ray'], m2.inputs[0]); L(m1.outputs[0], m2.inputs[1]); L(bg_cam.outputs[0], m2.inputs[2])
L(m2.outputs[0], out.inputs[0])
# ---------- 3. sun lamp purely for shadows: small angle so shadows stay crisp, low golden-hour angle raking into the rooms
sun = light('CourseSun', 'SUN', (10, 4, 10), float(os.environ.get('SUN', '4.5')), float(os.environ.get('SUN_K', '3600')), angle=math.radians(0.6))
e, a = math.radians(SUN_EL), math.radians(SUN_AZ)
src = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
sun.rotation_euler = (-src).to_track_quat('-Z', 'Y').to_euler()
# the tree straight east of the living doors sat right in the low sun's path and put the whole facade in shade: move it south
MOVE = {'A_island_tree_02': (21.5, 13.5), 'A_island_tree_02.001': (30.0, -21.0)}
for nm, (x, y) in MOVE.items():
    o = D.objects.get(nm)
    if o: o.matrix_world.translation.x = x; o.matrix_world.translation.y = y; print('MOVED', nm)
# ---------- 4. area lamps outside each opening, angled into the room (the photographer's window light); never seen through glass
AREA = float(os.environ.get('AREA', '140'))
for nm, (y0, y1) in (('WinLiv', LIV_DOOR), ('WinBed', BED_DOOR)):
    yc = (y0 + y1) / 2
    o = light('Course' + nm, 'AREA', (X1 + 1.1, yc, 1.55), AREA, 6500, shape='RECTANGLE', size=(y1 - y0) + 0.6, size_y=2.4)
    aim(o, (X1 - 2.5, yc, 0.7))
    o.visible_camera = False; o.visible_transmission = False; o.visible_glossy = False
o = light('CourseWinKit', 'AREA', ((KIT_WIN[0] + KIT_WIN[1]) / 2, -0.6, 1.63), AREA * 0.25, 6500, shape='RECTANGLE', size=0.9, size_y=1.1)
aim(o, ((KIT_WIN[0] + KIT_WIN[1]) / 2, 2.0, 1.0)); o.visible_camera = False; o.visible_transmission = False; o.visible_glossy = False
# ---------- 5. glass the course way: seen by camera and reflections only, light and shadows pass straight through
g = D.materials['DoorGlass']; nt = g.node_tree; nt.nodes.clear(); L = nt.links.new
o_ = nt.nodes.new('ShaderNodeOutputMaterial')
gb = nt.nodes.new('ShaderNodeBsdfGlass'); gb.distribution = 'BECKMANN'; gb.inputs['Roughness'].default_value = 0.0; gb.inputs['IOR'].default_value = 1.0
gb.inputs['Color'].default_value = (0.95, 0.95, 0.95, 1)
gs = nt.nodes.new('ShaderNodeBsdfGlossy'); gs.inputs['Roughness'].default_value = 0.002
lw = nt.nodes.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.5
pw = nt.nodes.new('ShaderNodeMath'); pw.operation = 'POWER'; pw.inputs[1].default_value = 2.2; L(lw.outputs['Facing'], pw.inputs[0])
mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 0.15; mr.inputs['To Max'].default_value = 0.9; L(pw.outputs[0], mr.inputs['Value'])
mx = nt.nodes.new('ShaderNodeMixShader'); L(mr.outputs[0], mx.inputs[0]); L(gb.outputs[0], mx.inputs[1]); L(gs.outputs[0], mx.inputs[2]); L(mx.outputs[0], o_.inputs[0])
for o in D.objects:
    if o.type == 'MESH' and o.data.materials and o.data.materials[0] and o.data.materials[0].name in ('DoorGlass', 'Glass', 'Frosted'):
        o.visible_diffuse = False; o.visible_transmission = False; o.visible_volume_scatter = False; o.visible_shadow = False
# ---------- 6. material values from the course (never pure, roughness by part, metals by roughness, tiny bump)
def setv(name, **kw):
    m = D.materials.get(name); b = P(m)
    if not b: print('NOMAT', name); return
    for k, v in kw.items():
        sock = b.inputs.get(k)
        if sock is None or sock.is_linked: continue
        sock.default_value = v
setv('WhitePaint', **{'Base Color': (0.86, 0.86, 0.84, 1), 'Roughness': 0.25, 'Specular IOR Level': 0.6})
setv('Ceiling', **{'Base Color': (0.86, 0.86, 0.85, 1), 'Roughness': 0.85})
setv('Quartz', Roughness=0.03, **{'Specular IOR Level': 0.6})
setv('Cabinet', Roughness=0.45); setv('BlackMatte', Roughness=0.45, **{'Base Color': (0.075, 0.075, 0.075, 1)})
setv('BlackGloss', Roughness=0.08, **{'Base Color': (0.06, 0.06, 0.06, 1)})
setv('Chrome', Roughness=0.1, **{'Base Color': (0.8, 0.8, 0.8, 1), 'Specular IOR Level': 1.0})
setv('Steel', Roughness=0.15, **{'Base Color': (0.75, 0.75, 0.75, 1)})
setv('Trim', Roughness=0.3)
for mn in ('Floor', 'Oak', 'ShelfWood', 'Leather', 'Wall', 'Deck'):
    m = D.materials.get(mn)
    if m and P(m) and not P(m).inputs['Specular IOR Level'].is_linked: P(m).inputs['Specular IOR Level'].default_value = 0.6
# fridge: faint noise bump so its reflections wobble like real stainless (lesson 36)
m = D.materials.get('Steel'); nt = m.node_tree; b = P(m)
if not b.inputs['Normal'].is_linked:
    tc = nt.nodes.new('ShaderNodeTexCoord'); nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.5; nz.inputs['Detail'].default_value = 2
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.5; bp.inputs['Distance'].default_value = 0.02
    nt.links.new(tc.outputs['Generated'], nz.inputs['Vector']); nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
# low-poly round objects: shadow terminator offset (lesson 37)
for o in D.objects:
    if o.type == 'MESH':
        try: o.data.shadow_terminator_offset = 0.15 if False else 0.0
        except Exception: pass
        try: o.cycles.shadow_terminator_offset = 0.15
        except Exception: pass
# ---------- 7. Cycles settings from lessons 38-40
cy = scn.cycles
cy.samples = 512; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.01; cy.use_denoising = True
try: cy.denoiser = 'OPENIMAGEDENOISE'
except Exception: pass
cy.max_bounces = 12; cy.diffuse_bounces = 6; cy.glossy_bounces = 6; cy.transparent_max_bounces = 8; cy.transmission_bounces = 12; cy.volume_bounces = 0
cy.sample_clamp_direct = 9; cy.sample_clamp_indirect = 9; cy.blur_glossy = 1.0
cy.caustics_reflective = False; cy.caustics_refractive = False
vs = scn.view_settings
try: vs.view_transform = 'Filmic'; vs.look = 'Filmic - Medium High Contrast'; print('TONEMAP Filmic')
except Exception:
    vs.view_transform = 'AgX'; vs.look = 'AgX - Medium High Contrast'; print('TONEMAP AgX')
vs.exposure = 0.0; vs.gamma = 1.0
bpy.ops.wm.save_as_mainfile(filepath=ROOT + '/course.blend')
print('COURSE_SAVED')
