# shared by proj/depth scripts. Camera dict: either {pos, psi, f, yh} (level camera) or {pos, R (3x3 world-from-cam, Blender cam axes), f, cx, cy}
import bpy, math
from mathutils import Matrix, Vector
PROPS = ('Chair', 'DeckTable', 'DeckPot', 'DeckSnake', 'Tray', 'Diffuser', 'Reed', 'Knot', 'Letterboard', 'LetterFrame', 'SidePlant', 'SidePot')
def hide_standins():
    for ob in bpy.data.objects:
        if ob.type == 'LIGHT': ob.hide_render = True
        if ob.type != 'MESH': continue
        mn = ob.data.materials[0].name if ob.data.materials and ob.data.materials[0] else ''
        if ob.name.startswith(('Oak', 'TreeLine', 'Neighbour') + PROPS) or mn.startswith(('OakLeaf', 'LeafPlant', 'SnakeLeaf')) or (ob.parent and ob.parent.name.startswith(('Chair', 'Tray'))):
            ob.hide_render = True
    if 'ProjDome' not in bpy.data.objects:
        bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=80, location=(4, 4, 0))
        d = bpy.context.active_object; d.name = 'ProjDome'
_vis = None
def vis_meshes():
    global _vis
    if _vis is None: _vis = [o for o in bpy.data.objects if o.type == 'MESH' and not o.hide_render]
    return _vis
def cam_params(c, W, H):
    """returns (rotation matrix world-from-cam, f_px, cx, cy)"""
    if 'R' in c:
        return Matrix(c['R']), c['f'], c['cx'], c['cy']
    R = Matrix.Rotation(math.radians(c['psi'] - 90), 3, 'Z') @ Matrix.Rotation(math.pi / 2, 3, 'X')
    return R, c['f'], W / 2, c['yh']
def make_camera(n, c, W, H, zoom=1.0):
    R, f, cx, cy = cam_params(c, W, H)
    cd = bpy.data.cameras.new('c_' + n); cam = bpy.data.objects.new('cam_' + n, cd); bpy.context.scene.collection.objects.link(cam)
    cam.matrix_world = Matrix.Translation(Vector(c['pos'])) @ R.to_4x4()
    L = max(W, H)
    cd.sensor_fit = 'AUTO'; cd.sensor_width = 36; cd.lens = f / L * 36 * zoom
    cd.shift_x = -(cx - W / 2) / L * zoom; cd.shift_y = (cy - H / 2) / L * zoom
    cd.clip_start = 0.05; cd.clip_end = 500
    return cam
