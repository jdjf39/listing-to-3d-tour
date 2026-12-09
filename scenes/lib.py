"""Shared helpers for the Den on Daniels rebuild (Blender 5.x, Cycles)."""
import bpy, bmesh, math, os
from mathutils import Vector, Matrix

ROOT = os.environ.get('PROJECT_ROOT', os.getcwd())
TEX = ROOT + '/tex'


def srgb(h):
    """hex -> linear rgba"""
    h = h.lstrip('#')
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*lin, 1.0)


def col(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
    return c


def link(ob, coll='House'):
    col(coll).objects.link(ob)
    return ob


# ---------------------------------------------------------------- materials
def _bsdf(m):
    m.use_nodes = True
    nt = m.node_tree
    return nt, nt.nodes['Principled BSDF']


def mat(name, color='#ffffff', rough=0.5, metal=0.0, **kw):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    nt, b = _bsdf(m)
    b.inputs['Base Color'].default_value = srgb(color) if isinstance(color, str) else color
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    for k, v in kw.items():
        b.inputs[k].default_value = v
    m.diffuse_color = b.inputs['Base Color'].default_value
    return m


def node(nt, t, loc=(0, 0), **inputs):
    n = nt.nodes.new(t)
    n.location = loc
    for k, v in inputs.items():
        if k in n.inputs:
            n.inputs[k].default_value = v
        else:
            setattr(n, k, v)
    return n


def bump(nt, b, height_socket, strength=0.2, dist=0.01):
    bn = node(nt, 'ShaderNodeBump', Strength=strength, Distance=dist)
    nt.links.new(height_socket, bn.inputs['Height'])
    nt.links.new(bn.outputs['Normal'], b.inputs['Normal'])
    return bn


def mat_image(name, path, rough=0.5, emission=0.0, coat=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    nt, b = _bsdf(m)
    it = node(nt, 'ShaderNodeTexImage', (-400, 0))
    it.image = bpy.data.images.load(path)
    nt.links.new(it.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    b.inputs['Coat Weight'].default_value = coat
    if emission:
        nt.links.new(it.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emission
    return m


def mat_emit(name, color='#ffffff', strength=10):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    o = node(nt, 'ShaderNodeOutputMaterial')
    e = node(nt, 'ShaderNodeEmission', Strength=strength)
    e.inputs['Color'].default_value = srgb(color)
    nt.links.new(e.outputs[0], o.inputs[0])
    return m


def mat_glass(name='Glass', tint='#f4f8f8', rough=0.0):
    return mat(name, tint, rough, 0.0, **{'Transmission Weight': 1.0, 'IOR': 1.5})


# ---------------------------------------------------------------- geometry
def box(name, size, loc, material=None, bevel=0.0, segs=2, coll='House', rot=(0, 0, 0)):
    """size = full dims (x,y,z); loc = centre."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=Vector(size), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = rot
    if material:
        me.materials.append(material)
    if bevel > 0:
        md = ob.modifiers.new('bev', 'BEVEL')
        md.width = bevel
        md.segments = segs
        md.limit_method = 'ANGLE'
        md.harden_normals = False
        for p in me.polygons:
            p.use_smooth = True
    return link(ob, coll)


def cyl(name, r, h, loc, material=None, verts=48, rot=(0, 0, 0), bevel=0.0, coll='House', r2=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=h)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = rot
    if material:
        me.materials.append(material)
    for p in me.polygons:
        p.use_smooth = len(p.vertices) == 4
    if bevel > 0:
        md = ob.modifiers.new('bev', 'BEVEL')
        md.width = bevel
        md.segments = 3
        md.limit_method = 'ANGLE'
    return link(ob, coll)


def sphere(name, r, loc, material=None, scale=(1, 1, 1), coll='House', subdiv=3):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=r)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.scale = scale
    if material:
        me.materials.append(material)
    return link(ob, coll)


def plane(name, w, h, loc, rot=(0, 0, 0), material=None, coll='House'):
    me = bpy.data.meshes.new(name)
    hw, hh = w / 2, h / 2
    me.from_pydata([(-hw, -hh, 0), (hw, -hh, 0), (hw, hh, 0), (-hw, hh, 0)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, l in enumerate(me.loops):
        uv.data[i].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][l.vertex_index]
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = rot
    if material:
        me.materials.append(material)
    return link(ob, coll)


def subsurf(ob, lv=2):
    md = ob.modifiers.new('sub', 'SUBSURF')
    md.levels = lv
    md.render_levels = lv
    for p in ob.data.polygons:
        p.use_smooth = True
    return md


def cushion(name, size, loc, material, rot=(0, 0, 0), puff=0.35, coll='House'):
    """Soft box: subdivided cube with puffed faces (pillows, cushions, mattress)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges, cuts=6, use_grid_fill=True)
    sx, sy, sz = size
    for v in bm.verts:
        x, y, z = v.co.x * 2, v.co.y * 2, v.co.z * 2  # -1..1
        # puff: thicken middle, thin the edges
        f = (1 - x * x) * (1 - y * y)
        v.co.z = z * (0.5 * (1 - puff) + 0.5 * puff * (0.25 + 1.5 * f))
        v.co.x = x * 0.5
        v.co.y = y * 0.5
    bmesh.ops.scale(bm, vec=Vector((sx, sy, sz)), verts=bm.verts)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.location = loc
    ob.rotation_euler = rot
    me.materials.append(material)
    subsurf(ob, 2)
    return link(ob, coll)


def from_bm(name, bm, material=None, coll='House', smooth=False):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    if material:
        me.materials.append(material)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return link(ob, coll)


def parent(children, par):
    for c in children:
        c.parent = par


def empty(name, loc=(0, 0, 0), coll='House'):
    e = bpy.data.objects.new(name, None)
    e.location = loc
    return link(e, coll)


def area_light(name, size, loc, rot, energy, color='#fff4e6', shape='RECTANGLE', size_y=None, portal=False, coll='Lights'):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.shape = shape
    ld.size = size
    if size_y is not None:
        ld.size_y = size_y
    ld.energy = energy
    ld.color = srgb(color)[:3]
    if portal:
        try:
            ld.cycles.is_portal = True
        except Exception:
            pass
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    ob.rotation_euler = rot
    return link(ob, coll)


def point_light(name, loc, energy, color='#ffd9a8', radius=0.03, coll='Lights'):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy = energy
    ld.color = srgb(color)[:3]
    ld.shadow_soft_size = radius
    ob = bpy.data.objects.new(name, ld)
    ob.location = loc
    return link(ob, coll)
