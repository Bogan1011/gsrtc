"""
build_bus_body.py (v2, detailed) - GSRTC Ashok Leyland 11 m (Viking 5639 wb) body.

Run inside Blender (Scripting tab -> Open -> Run Script) or headless:
  blender -b -P build_bus_body.py -- --tex ../textures --blend bus_body.blend
  blender -b -P build_bus_body.py -- --tex ../textures --render front.png --view front34
  options: --weathered   use the dusty livery      --samples 64   render quality
           --device auto|optix|cuda|cpu   (auto picks OptiX on an RTX card)
  Tested headless on Blender 4.5 LTS (recommended with SCS Blender Tools) and 5.3.
           --view front34 | side | rear34 | low

Detail in v2
  body   : hollow shell (you can see inside), crowned roof, tumblehome sides,
           real window openings with rubber reveals, wheel-arch flares, skirt rubber,
           drip rails, mud flaps, door step, roof hatches, roof marker lamps
  windows: tinted glass + aluminium sliding-window frames, split windscreen,
           destination-board cover glass, Gujarati route board behind the screen
  front  : twin round headlamps with chrome bezels + reflectors, indicators,
           chrome grille slats, fog lamps, shaped bumper, number-plate holder,
           wipers, rabbit-ear mirrors on curved tubes
  rear   : 3-colour tail-lamp clusters, bumper, emergency exit
  inside : floor, 55 seats (3+2) with white headrest covers, driver seat,
           steering wheel, dashboard, engine hood (visible through the glass)
  preview: detailed wheels (tread grooves, steel discs, hand holes, lug nuts,
           duals), dusty ground, sky + sun lighting

Collections
  bus_export   -> everything that goes to ETS2 (body, glass, chrome, lamps, interior)
  PREVIEW_ONLY -> wheels, ground, lights. Never export (ETS2 supplies wheels).
Orientation: front points to -Y, origin = ground under the rear axle.
"""
import argparse
import math
import sys
from pathlib import Path

import bpy
import bmesh
from mathutils import Matrix, Vector

# ------------------------------------------------------------------ dimensions (m)
# Ashok Leyland Viking 5639 wb (55-seater, as supplied to GSRTC): overall 11187 mm,
# front overhang 2265 mm, rear overhang 3283 mm. The shell is 0.28 m shorter than overall
# because the bumpers stick out 0.14 m at each end.
BODY_LEN, BODY_W = 10.90, 2.55
HW = BODY_W / 2
Z0, Z1 = 0.35, 3.35
WHEELBASE, FRONT_OVERHANG = 5.639, 2.125
Y_FRONT = -(WHEELBASE + FRONT_OVERHANG)
Y_REAR = Y_FRONT + BODY_LEN
WIN_Z0, WIN_Z1 = 2.05, 3.05
SILL = WIN_Z0 - 0.14
RAKE = 0.15
CROWN = 0.10
TUMBLE = 0.015
FLOOR_Z = 1.20
WHEEL_R, ARCH_R = 0.52, 0.64
AXLES_Y = [Y_FRONT + FRONT_OVERHANG, 0.0]
WIN_Y0, WIN_Y1, N_PANES, PILLAR = 1.35, BODY_LEN - 0.35, 9, 0.12
PANE = (WIN_Y1 - WIN_Y0 - PILLAR * (N_PANES - 1)) / N_PANES
SIDE_MARKERS = (3.88, 5.95, 9.06, 10.20)   # metres from front; same list in tools/make_livery.py

A = 4096.0
def px(x0, y0, x1, y1):
    return (x0 / A, 1 - y1 / A, x1 / A, 1 - y0 / A)
R_LEFT, R_RIGHT = px(0, 0, 4096, 1024), px(0, 1024, 4096, 2048)
R_FRONT, R_REAR = px(0, 2048, 1365, 3584), px(1365, 2048, 2730, 3584)
R_ROOF, R_ROUTE = px(2730, 2048, 4096, 4096), px(0, 3584, 1024, 3840)
R_UNDER = px(1024, 3584, 2730, 4096)


def xs(z):
    """Half-width of the body side at height z (tumblehome above the sill)."""
    t = max(0.0, (z - SILL) / (Z1 - SILL))
    return HW * (1 - TUMBLE * t)


def front_y(z):
    return Y_FRONT + RAKE * (z - Z0) / (Z1 - Z0)


def get_args():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser()
    p.add_argument("--tex", default=str(Path(__file__).resolve().parent.parent / "textures")
                   if "__file__" in globals() else "//../textures")
    p.add_argument("--weathered", action="store_true")
    p.add_argument("--blend", default="")
    p.add_argument("--render", default="")
    p.add_argument("--view", default="front34")
    p.add_argument("--samples", type=int, default=64)
    p.add_argument("--res", default="1600x900")
    p.add_argument("--device", default="auto", choices=("auto", "optix", "cuda", "hip", "metal", "cpu"),
                   help="Cycles device; auto tries OptiX, CUDA, HIP, Metal, then CPU")
    return p.parse_args(argv)


# ================================================================== helpers
def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


def to_obj(name, bm, collection, mats=(), smooth_angle=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    collection.objects.link(ob)
    for m in mats:
        ob.data.materials.append(m)
    if smooth_angle is not None:
        smooth_by_angle(ob, smooth_angle)
    return ob


def smooth_by_angle(ob, deg):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    lim = math.radians(deg)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = e.is_manifold and e.calc_face_angle(math.pi) < lim
    bm.to_mesh(ob.data)
    bm.free()


def box(bm, c0, c1, mat=0, bevel=0.0, seg=2):
    (x0, y0, z0), (x1, y1, z1) = c0, c1
    vs = [bm.verts.new(v) for v in [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
                                     (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]]
    fs = [bm.faces.new([vs[i] for i in f]) for f in
          [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]]
    for f in fs:
        f.material_index = mat
    if bevel > 0:
        es = list({e for f in fs for e in f.edges})
        res = bmesh.ops.bevel(bm, geom=es + vs, offset=bevel, segments=seg, profile=0.5, affect="EDGES")
        for f in res["faces"]:
            f.material_index = mat
        return [f for f in fs if f.is_valid] + list(res["faces"])
    return fs


def cyl(bm, center, axis, r, depth, segs=24, mat=0, r2=None, cap=True):
    """Cylinder/cone along axis ('x','y','z'), centered at center."""
    r2 = r if r2 is None else r2
    rot = {"x": Matrix.Rotation(math.pi / 2, 4, "Y"), "y": Matrix.Rotation(math.pi / 2, 4, "X"),
           "z": Matrix.Identity(4)}[axis]
    m = Matrix.Translation(Vector(center)) @ rot
    res = bmesh.ops.create_cone(bm, cap_ends=cap, cap_tris=False, segments=segs,
                                radius1=r, radius2=r2, depth=depth, matrix=m)
    for f in {f for v in res["verts"] for f in v.link_faces}:
        f.material_index = mat
    return res


def torus(bm, center, R, r, mat=0, tilt=0.0, segs=40, rsegs=10):
    """Ring in the XZ plane (axis = Y), tilted around X."""
    M_ = Matrix.Translation(Vector(center)) @ Matrix.Rotation(tilt, 4, "X")
    rings = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        ring = []
        for j in range(rsegs):
            b = 2 * math.pi * j / rsegs
            rr = R + r * math.cos(b)
            ring.append(bm.verts.new(M_ @ Vector((rr * math.cos(a), r * math.sin(b), rr * math.sin(a)))))
        rings.append(ring)
    for i in range(segs):
        for j in range(rsegs):
            f = bm.faces.new((rings[i][j], rings[(i + 1) % segs][j], rings[(i + 1) % segs][(j + 1) % rsegs],
                              rings[i][(j + 1) % rsegs]))
            f.material_index = mat


def quad(bm, pts, mat=0):
    f = bm.faces.new([bm.verts.new(p) for p in pts])
    f.material_index = mat
    return f


ALIASES = {  # Blender 4.x name -> Blender 3.x name (for SCS Tools 2.4.1 on Blender 3.6)
    "Coat Weight": "Clearcoat", "Coat Roughness": "Clearcoat Roughness",
    "Transmission Weight": "Transmission", "Sheen Weight": "Sheen", "Emission Color": "Emission",
}


def setin(node, name, val):
    for n in (name, ALIASES.get(name)):
        if n and n in node.inputs:
            node.inputs[n].default_value = val
            return


def material(name, color=(0.8, 0.8, 0.8), rough=0.5, metal=0.0, coat=0.0, trans=0.0,
             emission=None, sheen=0.0, ior=1.45, image=None, normal=None, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    setin(b, "Base Color", (*color, 1))
    setin(b, "Roughness", rough)
    setin(b, "Metallic", metal)
    setin(b, "Coat Weight", coat)
    setin(b, "Coat Roughness", 0.03)
    setin(b, "Transmission Weight", trans)
    setin(b, "IOR", ior)
    setin(b, "Sheen Weight", sheen)
    if alpha < 1:
        setin(b, "Alpha", alpha)
    if emission:
        setin(b, "Emission Color", (*emission[0], 1))
        setin(b, "Emission Strength", emission[1])
    if image is not None:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = image
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if normal is not None:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = normal
        normal.colorspace_settings.name = "Non-Color"
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.inputs["Strength"].default_value = 0.8
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


def thin_glass(name, tint=(0.62, 0.72, 0.70), ior=1.52, rough=0.02):
    """Single-sheet window glass: tinted see-through + Fresnel reflection, no refraction.
    (Refractive glass on a one-sided plane makes Cycles treat it as a solid block and
    smears a white haze over everything behind the window.) Preview only: in ETS2 the
    SCS glass shader you assign in step 4 is what counts."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (*tint, 1)
    gl = nt.nodes.new("ShaderNodeBsdfGlossy")
    gl.inputs["Color"].default_value = (1, 1, 1, 1)
    gl.inputs["Roughness"].default_value = rough
    fr = nt.nodes.new("ShaderNodeFresnel")
    fr.inputs["IOR"].default_value = ior
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    front = nt.nodes.new("ShaderNodeMath")
    front.operation = "SUBTRACT"
    front.inputs[0].default_value = 1.0
    nt.links.new(geo.outputs["Backfacing"], front.inputs[1])
    fac = nt.nodes.new("ShaderNodeMath")
    fac.operation = "MULTIPLY"                 # no reflection seen from inside the glass
    nt.links.new(fr.outputs["Fac"], fac.inputs[0])
    nt.links.new(front.outputs["Value"], fac.inputs[1])
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac.outputs["Value"], mix.inputs["Fac"])
    nt.links.new(tr.outputs["BSDF"], mix.inputs[1])
    nt.links.new(gl.outputs["BSDF"], mix.inputs[2])
    nt.links.new(mix.outputs["Shader"], out.inputs["Surface"])
    if hasattr(m, "blend_method"):
        m.blend_method = "BLEND"          # EEVEE / viewport
    return m


def boolean(target, cutter, op="DIFFERENCE"):
    mod = target.modifiers.new("bool", "BOOLEAN")
    mod.operation = op
    mod.object = cutter
    mod.solver = "EXACT"
    if hasattr(mod, "material_mode"):
        mod.material_mode = "TRANSFER"
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)


# ================================================================== body shell
def build_body(c, M):
    bm = bmesh.new()
    v = [bm.verts.new(p) for p in [(-HW, Y_FRONT, Z0), (HW, Y_FRONT, Z0), (HW, Y_REAR, Z0), (-HW, Y_REAR, Z0),
                                    (-HW, Y_FRONT + RAKE, Z1), (HW, Y_FRONT + RAKE, Z1),
                                    (HW, Y_REAR, Z1), (-HW, Y_REAR, Z1)]]
    for f in [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]:
        bm.faces.new([v[i] for i in f])
    edges = [e for e in bm.edges if not all(abs(p.co.z - Z0) < 1e-4 for p in e.verts)]
    bmesh.ops.bevel(bm, geom=edges, offset=0.13, segments=5, profile=0.5, affect="EDGES")
    # extra cuts so the crown/tumblehome can bend the surfaces
    for x in (-0.9, -0.45, 0.0, 0.45, 0.9):
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=g, plane_co=(x, 0, 0), plane_no=(1, 0, 0))
    y = Y_FRONT + 0.6
    while y < Y_REAR - 0.3:
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, y, 0), plane_no=(0, 1, 0))
        y += 0.7
    for z in (SILL, 2.6, 3.0):
        g = bm.verts[:] + bm.edges[:] + bm.faces[:]
        bmesh.ops.bisect_plane(bm, geom=g, plane_co=(0, 0, z), plane_no=(0, 0, 1))
    for p in bm.verts:
        if p.co.z > SILL:
            p.co.x *= 1 - TUMBLE * (p.co.z - SILL) / (Z1 - SILL)
        if p.co.z > Z1 - 1e-3:
            p.co.z += CROWN * max(0.0, 1 - (p.co.x / (HW - 0.13)) ** 2)
    for f in bm.faces:
        f.material_index = 0
    body = to_obj("bus_body", bm, c, [M["paint"], M["interior"], M["rubber"]])

    # hollow it out (interior visible through windows)
    bm = bmesh.new()
    box(bm, (-HW + 0.06, Y_FRONT + RAKE + 0.10, FLOOR_Z), (HW - 0.06, Y_REAR - 0.08, Z1 - 0.10), mat=0)
    cut = to_obj("hollow", bm, c, [M["interior"]])
    boolean(body, cut)

    # window / door / windscreen openings (rubber reveals)
    bm = bmesh.new()
    for side in (-1, 1):
        xa, xb = (HW - 0.25, HW + 0.1) if side > 0 else (-HW - 0.1, -HW + 0.25)
        for i in range(N_PANES):
            a = Y_FRONT + WIN_Y0 + i * (PANE + PILLAR)
            box(bm, (xa, a, WIN_Z0), (xb, a + PANE, WIN_Z1))
    box(bm, (-HW - 0.1, Y_FRONT + 0.30, WIN_Z0 - 0.25), (-HW + 0.25, Y_FRONT + 1.15, WIN_Z1))    # driver window
    for a, b in ((0.32, 0.70), (0.76, 1.13)):                                                     # door glass
        box(bm, (HW - 0.25, Y_FRONT + a, 1.28), (HW + 0.1, Y_FRONT + b, WIN_Z1 - 0.1))
    xm = HW - 0.17
    for xa, xb in ((-xm, -0.035), (0.035, xm)):                                                    # windscreen
        box(bm, (xa, Y_FRONT - 0.3, 1.62), (xb, Y_FRONT + 0.6, 3.04))
    box(bm, (-HW + 0.36, Y_REAR - 0.3, 2.20), (HW - 0.36, Y_REAR + 0.2, 3.00))                     # rear window
    cut = to_obj("windows", bm, c, [M["rubber"]])
    boolean(body, cut)

    # wheel arches
    bm = bmesh.new()
    for y in AXLES_Y:
        cyl(bm, (0, y, WHEEL_R), "x", ARCH_R, BODY_W + 1, segs=48)
    cut = to_obj("arches", bm, c, [M["rubber"]])
    boolean(body, cut)

    uv_body(body)
    smooth_by_angle(body, 32)
    return body


def uv_body(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    uv = bm.loops.layers.uv.verify()

    def put(r, s, t):
        s, t = min(max(s, 0), 1), min(max(t, 0), 1)
        return (r[0] + s * (r[2] - r[0]), r[1] + t * (r[3] - r[1]))
    for f in bm.faces:
        n, c = f.normal, f.calc_center_median()
        for lp in f.loops:
            p = lp.vert.co
            t = (p.z - Z0) / (Z1 - Z0)
            ff = (p.y - Y_FRONT) / BODY_LEN
            if f.material_index != 0:
                lp[uv].uv = put(R_UNDER, 0.5, 0.5)
            elif abs(n.x) >= 0.55 and c.z > Z0 + 0.02:
                lp[uv].uv = put(R_LEFT, ff, t) if n.x > 0 else put(R_RIGHT, 1 - ff, t)
            elif n.z > 0.55:
                lp[uv].uv = put(R_ROOF, (p.x + HW) / BODY_W, 1 - ff)
            elif n.y < -0.4 and c.y < Y_FRONT + 0.6:
                lp[uv].uv = put(R_FRONT, (p.x + HW) / BODY_W, t)
            elif n.y > 0.4 and c.y > Y_REAR - 0.6:
                lp[uv].uv = put(R_REAR, (HW - p.x) / BODY_W, t)
            else:
                lp[uv].uv = put(R_UNDER, (p.x + HW) / BODY_W, ff)
    bm.to_mesh(ob.data)
    bm.free()


# ================================================================== glass & frames
def build_glazing(c, M):
    g = bmesh.new()      # glass
    f = bmesh.new()      # aluminium frames
    for side in (-1, 1):
        for i in range(N_PANES):
            a = Y_FRONT + WIN_Y0 + i * (PANE + PILLAR)
            b = a + PANE
            x0, x1 = side * (xs(WIN_Z0) - 0.03), side * (xs(WIN_Z1) - 0.03)
            pts = [(x0, a, WIN_Z0), (x0, b, WIN_Z0), (x1, b, WIN_Z1), (x1, a, WIN_Z1)]
            quad(g, pts if side > 0 else pts[::-1])
            # sliding-window aluminium: outer ring + centre stile + top fixed louvre bar
            xo0, xo1 = side * xs(WIN_Z0), side * xs(WIN_Z1)
            def bar(ya, yb, za, zb):
                xa = side * (xs(za) - 0.035)
                xb = side * (xs(zb) + 0.004)
                box(f, (min(xa, xb), ya, za), (max(xa, xb), yb, zb))
            t = 0.028
            bar(a, b, WIN_Z0, WIN_Z0 + t)
            bar(a, b, WIN_Z1 - t, WIN_Z1)
            bar(a, a + t, WIN_Z0, WIN_Z1)
            bar(b - t, b, WIN_Z0, WIN_Z1)
            m = (a + b) / 2
            bar(m - 0.012, m + 0.012, WIN_Z0, WIN_Z1)
            bar(a, b, WIN_Z1 - 0.26, WIN_Z1 - 0.24)
    # driver window
    x0 = -(xs(WIN_Z0) - 0.03)
    quad(g, [(x0, Y_FRONT + 1.15, WIN_Z0 - 0.25), (x0, Y_FRONT + 0.30, WIN_Z0 - 0.25),
             (-(xs(WIN_Z1) - 0.03), Y_FRONT + 0.30, WIN_Z1), (-(xs(WIN_Z1) - 0.03), Y_FRONT + 1.15, WIN_Z1)])
    # door leaves glass + grab rails
    for a, b in ((0.32, 0.70), (0.76, 1.13)):
        xg = xs(2.0) - 0.03
        quad(g, [(xg, Y_FRONT + a, 1.28), (xg, Y_FRONT + b, 1.28), (xg, Y_FRONT + b, WIN_Z1 - 0.1),
                 (xg, Y_FRONT + a, WIN_Z1 - 0.1)])
    # split windscreen (raked)
    xm = HW - 0.17
    for xa, xb in ((-xm, -0.035), (0.035, xm)):
        quad(g, [(xa, front_y(1.62) + 0.03, 1.62), (xb, front_y(1.62) + 0.03, 1.62),
                 (xb, front_y(3.04) + 0.03, 3.04), (xa, front_y(3.04) + 0.03, 3.04)])
    # destination board cover glass (slightly proud of the board)
    quad(g, [(-HW + 0.12, front_y(3.08) - 0.012, 3.08), (HW - 0.12, front_y(3.08) - 0.012, 3.08),
             (HW - 0.12, front_y(3.30) - 0.012, 3.30), (-HW + 0.12, front_y(3.30) - 0.012, 3.30)])
    # rear window
    quad(g, [(HW - 0.36, Y_REAR - 0.03, 2.20), (HW - 0.36, Y_REAR - 0.03, 3.0),
             (-HW + 0.36, Y_REAR - 0.03, 3.0), (-HW + 0.36, Y_REAR - 0.03, 2.20)])
    # every pane must face OUTWARD (the SCS glass shader and the preview both depend on it)
    mid = Vector((0.0, (Y_FRONT + Y_REAR) / 2, 0.0))
    for fc in g.faces:
        cen = fc.calc_center_median()
        ref = Vector((mid.x, mid.y, cen.z))
        if fc.normal.dot(cen - ref) < 0:
            fc.normal_flip()
    glass = to_obj("bus_glass", g, c, [M["glass"]])
    frames = to_obj("bus_window_frames", f, c, [M["alu"]], smooth_angle=30)

    # Gujarati route board standing behind the windscreen (door side)
    r = bmesh.new()
    uvl = r.loops.layers.uv.verify()
    yb = front_y(1.80) + 0.12
    fce = quad(r, [(0.30, yb, 1.66), (1.02, yb, 1.66), (1.02, yb + 0.02, 1.84), (0.30, yb + 0.02, 1.84)])
    u0, v0, u1, v1 = R_ROUTE
    for lp, uvp in zip(fce.loops, [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]):
        lp[uvl].uv = uvp   # viewer in front sees +X on the right -> text reads correctly
    to_obj("bus_route_board", r, c, [M["paint"]])
    return glass, frames


# ================================================================== exterior detail
def build_front(c, M):
    ch = bmesh.new()   # chrome
    lm = bmesh.new()   # lamp lenses (0 clear, 1 amber, 2 red)
    rb = bmesh.new()   # rubber/black plastic
    zl = 1.03
    for side in (-1, 1):
        for xc in (0.76, 1.02):
            x = side * xc
            y = front_y(zl)
            cyl(ch, (x, y - 0.01, zl), "y", 0.125, 0.04, segs=32)            # bezel
            cyl(ch, (x, y - 0.025, zl), "y", 0.10, 0.02, segs=32, r2=0.06)    # reflector
            cyl(lm, (x, y - 0.045, zl), "y", 0.104, 0.03, segs=32, r2=0.096)  # lens
        # indicator wrapping the corner
        box(lm, (side * 1.14 - 0.06, front_y(zl) - 0.03, zl - 0.07), (side * 1.14 + 0.06, front_y(zl) + 0.02, zl + 0.07),
            mat=1, bevel=0.015)
        # fog lamp in bumper
        cyl(ch, (side * 0.92, Y_FRONT - 0.115, 0.54), "y", 0.07, 0.03, segs=24)
        cyl(lm, (side * 0.92, Y_FRONT - 0.13, 0.54), "y", 0.058, 0.02, segs=24)
    # grille: chrome surround + slats
    yg = front_y(1.05) - 0.01
    for z in (0.88, 1.22):
        box(ch, (-0.30, yg - 0.03, z - 0.018), (0.30, yg + 0.01, z + 0.018), bevel=0.008)
    for x in (-0.30, 0.30):
        box(ch, (x - 0.018, yg - 0.03, 0.88), (x + 0.018, yg + 0.01, 1.22), bevel=0.008)
    for i in range(5):
        z = 0.93 + i * 0.065
        box(ch, (-0.27, yg - 0.02, z - 0.012), (0.27, yg + 0.01, z + 0.012), bevel=0.005)
    # badge bar (leave the real emblem to the modder)
    box(ch, (-0.20, front_y(1.30) - 0.02, 1.28), (0.20, front_y(1.30) + 0.005, 1.31), bevel=0.006)
    # bumper with wrap-around ends + plate holder + tow hooks
    box(rb, (-HW - 0.02, Y_FRONT - 0.14, 0.34), (HW + 0.02, Y_FRONT + 0.16, 0.74), bevel=0.05, seg=3)
    box(rb, (-HW - 0.02, Y_FRONT - 0.155, 0.43), (HW + 0.02, Y_FRONT - 0.13, 0.47))
    box(rb, (-0.27, Y_FRONT - 0.17, 0.55), (0.27, Y_FRONT - 0.14, 0.69), bevel=0.01)
    for side in (-1, 1):
        box(ch, (side * 0.55 - 0.04, Y_FRONT - 0.24, 0.36), (side * 0.55 + 0.04, Y_FRONT - 0.12, 0.40))
    # wipers parked at the screen base
    for xp in (-0.95, 0.10):
        ang = math.radians(8)
        L = 0.85
        y0 = front_y(1.66) + 0.0
        x1, z1 = xp + L * math.cos(ang), 1.66 + L * math.sin(ang)
        box(rb, (xp, y0 - 0.025, 1.645), (x1, y0 - 0.01, 1.665))
        box(rb, (xp + 0.05, y0 - 0.035, 1.67), (x1, y0 - 0.02, 1.69))
        cyl(rb, (xp, y0 - 0.02, 1.655), "y", 0.025, 0.04, segs=12)
    chrome = to_obj("bus_front_chrome", ch, c, [M["chrome"]], smooth_angle=40)
    lamps = to_obj("bus_lamps_front", lm, c, [M["lens"], M["amber"], M["red"]], smooth_angle=40)
    black = to_obj("bus_front_trim", rb, c, [M["plastic"]], smooth_angle=35)
    return chrome, lamps, black


def build_rear(c, M):
    ch, lm, rb = bmesh.new(), bmesh.new(), bmesh.new()
    for side in (-1, 1):
        x0 = side * (HW - 0.205)
        xa, xb = sorted((x0 - side * 0.085, x0 + side * 0.085))
        box(ch, (xa - 0.01, Y_REAR - 0.02, 0.80), (xb + 0.01, Y_REAR + 0.04, 1.42), bevel=0.02)
        for k, (mat, za, zb) in enumerate(((2, 1.22, 1.39), (1, 1.03, 1.20), (0, 0.84, 1.01))):
            box(lm, (xa + 0.01, Y_REAR + 0.03, za), (xb - 0.01, Y_REAR + 0.06, zb), mat=mat, bevel=0.012)
        # rear roof markers
        box(lm, (side * 0.9 - 0.06, Y_REAR - 0.02, Z1 - 0.06), (side * 0.9 + 0.06, Y_REAR + 0.03, Z1 - 0.01), mat=2,
            bevel=0.01)
    box(rb, (-HW - 0.02, Y_REAR - 0.16, 0.34), (HW + 0.02, Y_REAR + 0.14, 0.70), bevel=0.05, seg=3)
    box(rb, (-0.27, Y_REAR + 0.13, 0.48), (0.27, Y_REAR + 0.16, 0.62), bevel=0.01)
    to_obj("bus_rear_chrome", ch, c, [M["chrome"]], smooth_angle=40)
    to_obj("bus_lamps_rear", lm, c, [M["lens"], M["amber"], M["red"]], smooth_angle=40)
    to_obj("bus_rear_trim", rb, c, [M["plastic"]], smooth_angle=35)


def build_body_trim(c, M):
    rb, ch, lm = bmesh.new(), bmesh.new(), bmesh.new()
    for side in (-1, 1):
        # skirt rubber strip
        xa, xb = sorted((side * (HW - 0.01), side * (HW + 0.018)))
        box(rb, (xa, Y_FRONT + 0.15, 0.35), (xb, Y_REAR - 0.15, 0.44), bevel=0.006)
        # drip rail (rain gutter) along the roof edge
        xa, xb = sorted((side * (xs(3.24) - 0.01), side * (xs(3.24) + 0.025)))
        box(ch, (xa, Y_FRONT + 0.35, 3.225), (xb, Y_REAR - 0.1, 3.25), bevel=0.006)
        # wheel arch flares (rubber, upper arc)
        for ya in AXLES_Y:
            segs = 28
            a0, a1 = -0.25, math.pi + 0.25
            outer, inner = [], []
            for i in range(segs + 1):
                a = a0 + (a1 - a0) * i / segs
                for rr, lst in ((ARCH_R + 0.06, outer), (ARCH_R - 0.005, inner)):
                    yv, zv = ya + rr * math.cos(a), WHEEL_R + rr * math.sin(a)
                    zv = max(zv, Z0)
                    lst.append((yv, zv))
            xo, xi = side * (HW + 0.03), side * (HW - 0.02)
            V = lambda x, p: rb.verts.new((x, p[0], p[1]))
            vo = [(V(xo, o), V(xo, i_), V(xi, o), V(xi, i_)) for o, i_ in zip(outer, inner)]
            for k in range(segs):
                a, b = vo[k], vo[k + 1]
                for f in ((a[0], b[0], b[1], a[1]), (a[0], a[2], b[2], b[0]), (a[1], b[1], b[3], a[3])):
                    rb.faces.new(f if side > 0 else f[::-1])
        # mud flaps behind each axle
        for ya in AXLES_Y:
            xa, xb = sorted((side * 0.85, side * 1.22))
            box(rb, (xa, ya + 0.78, 0.10), (xb, ya + 0.80, 0.52))
        # amber side marker lamps on the skirt
        for m in SIDE_MARKERS:
            xa, xb = sorted((side * (HW - 0.005), side * (HW + 0.02)))
            box(lm, (xa, Y_FRONT + m - 0.06, 0.57), (xb, Y_FRONT + m + 0.06, 0.62), mat=1, bevel=0.006)
    # door step under the door (left side)
    box(rb, (HW - 0.45, Y_FRONT + 0.30, 0.27), (HW + 0.01, Y_FRONT + 1.15, 0.35), bevel=0.01)
    # door grab rails visible through the glass
    for yy in (0.36, 1.09):
        cyl(ch, (HW - 0.12, Y_FRONT + yy, 2.0), "z", 0.016, 1.3, segs=12)
    # roof hatches + front roof marker lamps
    for yy in (Y_FRONT + 3.3, Y_REAR - 3.3):
        box(rb, (-0.38, yy - 0.38, Z1 + CROWN - 0.02), (0.38, yy + 0.38, Z1 + CROWN + 0.07), bevel=0.03, seg=3)
        box(rb, (-0.30, yy - 0.30, Z1 + CROWN + 0.07), (0.30, yy + 0.30, Z1 + CROWN + 0.13), bevel=0.03, seg=3)
    for x in (-0.9, -0.3, 0.3, 0.9):
        box(lm, (x - 0.06, front_y(Z1) - 0.01, Z1 - 0.06), (x + 0.06, front_y(Z1) + 0.06, Z1 - 0.01), mat=1, bevel=0.01)
    to_obj("bus_body_trim", rb, c, [M["rubber"]], smooth_angle=35)
    to_obj("bus_body_chrome", ch, c, [M["chrome"]], smooth_angle=40)
    to_obj("bus_marker_lamps", lm, c, [M["lens"], M["amber"], M["red"]], smooth_angle=40)


def build_mirrors(c, M):
    curves = []
    for side in (-1, 1):
        cu = bpy.data.curves.new(f"mirror_arm_{side}", "CURVE")
        cu.dimensions = "3D"
        cu.bevel_depth = 0.018
        cu.bevel_resolution = 3
        sp = cu.splines.new("BEZIER")
        pts = [(side * (HW - 0.10), Y_FRONT + 0.35, 3.18), (side * (HW + 0.06), Y_FRONT - 0.10, 3.20),
               (side * (HW + 0.20), Y_FRONT - 0.42, 3.02)]
        sp.bezier_points.add(len(pts) - 1)
        for bp, p in zip(sp.bezier_points, pts):
            bp.co = p
            bp.handle_left_type = bp.handle_right_type = "AUTO"
        ob = bpy.data.objects.new(f"mirror_arm_{side}", cu)
        c.objects.link(ob)
        curves.append(ob)
    bm = bmesh.new()
    for side in (-1, 1):
        x = side * (HW + 0.20)
        box(bm, (x - 0.045, Y_FRONT - 0.52, 2.40), (x + 0.045, Y_FRONT - 0.34, 3.04), mat=0, bevel=0.03, seg=3)
        box(bm, (x - 0.04, Y_FRONT - 0.335, 2.43), (x + 0.04, Y_FRONT - 0.33, 3.01), mat=1)  # glass faces rear
        box(bm, (x - 0.04, Y_FRONT - 0.50, 2.18), (x + 0.04, Y_FRONT - 0.36, 2.36), mat=0, bevel=0.025, seg=3)
        box(bm, (x - 0.035, Y_FRONT - 0.355, 2.20), (x + 0.035, Y_FRONT - 0.35, 2.34), mat=1)
    heads = to_obj("bus_mirrors", bm, c, [M["plastic"], M["mirror"]], smooth_angle=40)
    for ob in curves:
        ob.data.materials.append(M["plastic"])
        bpy.context.view_layer.objects.active = ob
        for o in bpy.context.view_layer.objects:
            o.select_set(False)
        ob.select_set(True)
        bpy.ops.object.convert(target="MESH")
    return heads


# ================================================================== interior
def build_interior(c, M):
    bm = bmesh.new()   # mats: 0 seat fabric, 1 headrest cloth, 2 floor, 3 dark plastic, 4 chrome
    box(bm, (-HW + 0.06, Y_FRONT + RAKE + 0.10, FLOOR_Z - 0.02), (HW - 0.06, Y_REAR - 0.08, FLOOR_Z), mat=2)
    inner = HW - 0.10

    def seat(xc, yc, w=0.44):
        hw_ = w / 2 - 0.005
        box(bm, (xc - hw_, yc - 0.22, FLOOR_Z + 0.40), (xc + hw_, yc + 0.22, FLOOR_Z + 0.52), mat=0, bevel=0.03)
        # reclined back: built upright then sheared backwards
        fs = box(bm, (xc - hw_, yc + 0.18, FLOOR_Z + 0.50), (xc + hw_, yc + 0.28, FLOOR_Z + 1.20), mat=0, bevel=0.03)
        hv = box(bm, (xc - hw_ + 0.03, yc + 0.165, FLOOR_Z + 0.98), (xc + hw_ - 0.03, yc + 0.295, FLOOR_Z + 1.21),
                 mat=1, bevel=0.02)
        for v in {v for f in fs + hv for v in f.verts}:
            v.co.y += (v.co.z - (FLOOR_Z + 0.5)) * 0.18
        box(bm, (xc - 0.03, yc - 0.05, FLOOR_Z), (xc + 0.03, yc + 0.05, FLOOR_Z + 0.40), mat=3)

    # 55 seats = 10 rows of 3+2 + a back row of 5 (GSRTC 55-seater layout).
    # 3-seat benches on the right (driver side, -X), 2-seat on the door side (+X), aisle between.
    SW = 0.39
    right = [-inner + SW / 2 + k * SW for k in range(3)]
    left = [inner - SW / 2 - k * SW for k in range(2)]
    y_first, y_last, n_rows = Y_FRONT + 2.0, Y_REAR - 1.35, 10
    pitch = (y_last - y_first) / (n_rows - 1)
    seats = 0
    for r in range(n_rows):
        y = y_first + r * pitch
        for x in right + left:
            seat(x, y, SW)
            seats += 1
    back_w = 2 * inner / 5
    for k in range(5):
        seat(-inner + back_w / 2 + k * back_w, Y_REAR - 0.55, back_w)
        seats += 1
    rows = f"{n_rows} x (3+2) + 5 = {seats} seats, pitch {pitch:.2f} m"
    # driver (right-hand drive) + steering + dashboard + engine hood
    seat(-HW + 0.62, Y_FRONT + 1.05)
    torus(bm, (-HW + 0.62, Y_FRONT + 0.62, FLOOR_Z + 0.85), 0.21, 0.018, mat=3, tilt=math.radians(-35))
    box(bm, (-HW + 0.61, Y_FRONT + 0.60, FLOOR_Z + 0.42), (-HW + 0.63, Y_FRONT + 0.70, FLOOR_Z + 0.85), mat=3)
    box(bm, (-HW + 0.12, Y_FRONT + RAKE + 0.12, FLOOR_Z), (HW - 0.12, Y_FRONT + 0.55, FLOOR_Z + 0.42), mat=3,
        bevel=0.04)
    box(bm, (-0.25, Y_FRONT + 0.5, FLOOR_Z), (0.25, Y_FRONT + 1.6, FLOOR_Z + 0.45), mat=3, bevel=0.08, seg=3)
    # stanchion poles and luggage rack rails
    for side in (-1, 1):
        box(bm, (side * (inner - 0.05) - 0.06, Y_FRONT + 1.5, Z1 - 0.40), (side * (inner - 0.05) + 0.06,
            Y_REAR - 0.3, Z1 - 0.37), mat=4)
    to_obj("bus_interior", bm, c, [M["seat"], M["cloth"], M["floor"], M["plastic"], M["chrome"]],
           smooth_angle=40)
    return rows


# ================================================================== preview wheels & scene
def spin_profile(bm, prof, cx, outward, steps=64, mat=0):
    """Revolve (x_offset, radius) profile around the X axis at centre cx."""
    vs = [bm.verts.new((cx[0] + outward * px_, cx[1], cx[2] + r)) for px_, r in prof]
    es = [bm.edges.new((vs[i], vs[i + 1])) for i in range(len(vs) - 1)]
    res = bmesh.ops.spin(bm, geom=vs + es, cent=cx, axis=(1, 0, 0), angle=2 * math.pi, steps=steps,
                         use_merge=True, use_duplicate=False)
    for f in {f for v in bm.verts for f in v.link_faces}:
        if f.material_index == 0:
            f.material_index = mat
    return res


def build_wheels(c, M):
    tread = [(-0.14, 0.31), (-0.148, 0.38), (-0.146, 0.45), (-0.135, 0.495), (-0.11, 0.515), (-0.085, 0.52),
             (-0.075, 0.507), (-0.065, 0.507), (-0.055, 0.52), (-0.02, 0.52), (-0.012, 0.507), (0.012, 0.507),
             (0.02, 0.52), (0.055, 0.52), (0.065, 0.507), (0.075, 0.507), (0.085, 0.52), (0.11, 0.515),
             (0.135, 0.495), (0.146, 0.45), (0.148, 0.38), (0.14, 0.31)]
    rim = [(0.135, 0.312), (0.12, 0.30), (0.10, 0.29), (0.075, 0.24), (0.06, 0.17), (0.055, 0.10),
           (0.07, 0.075), (0.085, 0.07), (0.10, 0.05), (0.11, 0.0)]
    for ya in AXLES_Y:
        rear = ya == 0.0
        for side in (-1, 1):
            # published tracks: front 1963 mm, rear 1816 mm (dual centre); duals 0.33 m apart
            placements = [(0.908 - 0.165, False), (0.908 + 0.165, True)] if rear else [(0.9815, True)]
            for xo, is_outer in placements:
                cx = (side * xo, ya, WHEEL_R)
                out = side if is_outer else -side
                t = bmesh.new()
                spin_profile(t, tread, cx, out, steps=72)
                to_obj("wheel_tyre", t, c, [M["tyre"]], smooth_angle=50)
                r = bmesh.new()
                spin_profile(r, rim, cx, out, steps=48)
                for k in range(8):                                   # hand holes
                    a = k * math.pi / 4 + 0.2
                    cyl(r, (cx[0] + out * 0.071, ya + 0.20 * math.cos(a), WHEEL_R + 0.20 * math.sin(a)), "x",
                        0.04, 0.012, segs=16, mat=1)
                if is_outer:
                    for k in range(10):                              # lug nuts
                        a = k * math.pi / 5
                        cyl(r, (cx[0] + out * 0.11, ya + 0.115 * math.cos(a), WHEEL_R + 0.115 * math.sin(a)),
                            "x", 0.017, 0.03, segs=6, mat=2)
                    cyl(r, (cx[0] + out * 0.12, ya, WHEEL_R), "x", 0.075, 0.05, segs=24, mat=2, r2=0.05)
                to_obj("wheel_rim", r, c, [M["steel"], M["plastic"], M["chrome"]], smooth_angle=40)


def build_ground(c, M):
    bpy.ops.mesh.primitive_plane_add(size=120, location=(0, -3, 0))
    g = bpy.context.active_object
    g.name = "ground"
    g.data.materials.append(M["ground"])
    for cc in g.users_collection:
        cc.objects.unlink(g)
    c.objects.link(g)


def ground_material():
    m = bpy.data.materials.new("ground_concrete")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    setin(b, "Roughness", 0.92)
    noise = nt.nodes.new("ShaderNodeTexNoise")
    setin(noise, "Scale", 1.6)
    setin(noise, "Detail", 12.0)
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.30, 0.27, 0.22, 1)
    ramp.color_ramp.elements[1].color = (0.56, 0.51, 0.43, 1)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], b.inputs["Base Color"])
    fine = nt.nodes.new("ShaderNodeTexNoise")
    setin(fine, "Scale", 180.0)
    bump = nt.nodes.new("ShaderNodeBump")
    setin(bump, "Strength", 0.25)
    nt.links.new(fine.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def use_gpu(choice):
    """Turn on Cycles GPU rendering. Returns the backend used, or 'CPU'."""
    if choice == "cpu":
        return "CPU"
    try:
        prefs = bpy.context.preferences.addons["cycles"].preferences
    except KeyError:
        return "CPU"
    order = ["OPTIX", "CUDA", "HIP", "METAL"] if choice == "auto" else [choice.upper()]
    for backend in order:
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
        except (TypeError, ValueError):
            continue
        gpus = [d for d in prefs.devices if d.type == backend]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == backend
            bpy.context.scene.cycles.device = "GPU"
            return f"{backend}: " + ", ".join(d.name for d in gpus)
    return "CPU"


def setup_world_and_render(c, samples, res, device="auto"):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    print("[bus] render device:", use_gpu(device))
    sc.cycles.samples = samples
    try:
        sc.cycles.use_denoising = True
    except Exception:
        pass
    w, h = (int(v) for v in res.split("x"))
    sc.render.resolution_x, sc.render.resolution_y = w, h
    try:
        sc.view_settings.view_transform = "AgX"
        sc.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    # Sky: horizon-to-zenith gradient (predictable in every Blender version)
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    nt = world.node_tree
    bg = nt.nodes["Background"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.80, 0.78, 0.74, 1)   # hazy horizon
    ramp.color_ramp.elements[1].position = 0.55
    ramp.color_ramp.elements[1].color = (0.22, 0.42, 0.78, 1)   # blue zenith
    nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
    nt.links.new(sep.outputs["Z"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.85
    sc.world = world
    sun = bpy.data.lights.new("sun", "SUN")
    sun.energy = 3.2
    sun.angle = math.radians(1.5)
    sun.color = (1.0, 0.96, 0.9)
    so = bpy.data.objects.new("sun", sun)
    so.rotation_euler = (math.radians(52), math.radians(8), math.radians(-38))
    c.objects.link(so)
    # interior fill so the seats read through the glass
    il = bpy.data.lights.new("cabin_fill", "AREA")
    il.energy = 45
    il.size = 9
    il.color = (1.0, 0.95, 0.88)
    io = bpy.data.objects.new("cabin_fill", il)
    io.location = (0, Y_FRONT + BODY_LEN / 2, Z1 - 0.25)
    io.scale = (0.2, 1.0, 1.0)
    if hasattr(io, "visible_camera"):
        io.visible_camera = False      # light the seats, but don't show the lamp itself
    c.objects.link(io)


VIEWS = {
    "front34": ((8.6, -18.8, 2.3), (0.2, -5.2, 1.65), 42),
    "low":     ((5.2, -14.6, 0.9), (0.0, -6.0, 1.9), 30),
    "side":    ((-17.5, -2.8, 1.9), (0, -2.8, 1.75), 42),
    "rear34":  ((-8.0, 12.5, 2.6), (0, -1.5, 1.6), 40),
}


def camera(view):
    loc, tgt, lens = VIEWS[view]
    cam = bpy.data.cameras.new("cam")
    cam.lens = lens
    cam.dof.use_dof = True
    cam.dof.aperture_fstop = 8.0
    co = bpy.data.objects.new("cam", cam)
    bpy.context.scene.collection.objects.link(co)
    co.location = loc
    co.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    cam.dof.focus_distance = (Vector(tgt) - Vector(loc)).length
    bpy.context.scene.camera = co


# ================================================================== main
def main():
    a = get_args()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    tex = Path(bpy.path.abspath(a.tex))
    col = bpy.data.images.load(str(tex / ("gsrtc_livery_weathered.png" if a.weathered else "gsrtc_livery.png")))
    wn = tex / "gsrtc_livery_weathered_nmap.png"
    nrm = bpy.data.images.load(str(wn if a.weathered and wn.exists() else tex / "gsrtc_livery_nmap.png"))

    M = {
        "paint": material("gsrtc_body", rough=0.32, coat=0.8, image=col, normal=nrm),
        "interior": material("interior_panel", (0.16, 0.16, 0.155), rough=0.85),
        "rubber": material("rubber_seal", (0.012, 0.012, 0.013), rough=0.65),
        "glass": thin_glass("bus_glass"),
        "alu": material("aluminium", (0.78, 0.79, 0.80), rough=0.28, metal=1.0),
        "chrome": material("chrome", (0.92, 0.92, 0.93), rough=0.06, metal=1.0),
        "lens": material("lamp_lens", (0.95, 0.95, 0.95), rough=0.02, trans=1.0, ior=1.49),
        "amber": material("lamp_amber", (1.0, 0.45, 0.02), rough=0.05, trans=0.85, ior=1.49),
        "red": material("lamp_red", (0.75, 0.02, 0.02), rough=0.05, trans=0.85, ior=1.49),
        "plastic": material("black_plastic", (0.025, 0.025, 0.028), rough=0.45),
        "mirror": material("mirror_glass", (0.9, 0.9, 0.9), rough=0.0, metal=1.0),
        "seat": material("seat_fabric", (0.33, 0.06, 0.07), rough=0.9, sheen=0.6),
        "cloth": material("headrest_cloth", (0.92, 0.92, 0.88), rough=0.95, sheen=0.4),
        "floor": material("floor_vinyl", (0.18, 0.17, 0.15), rough=0.8),
        "tyre": material("tyre_rubber", (0.018, 0.018, 0.018), rough=0.82),
        "steel": material("wheel_steel", (0.60, 0.60, 0.58), rough=0.35, metal=0.9),
        "ground": ground_material(),
    }
    exp = coll("bus_export")
    prev = coll("PREVIEW_ONLY")

    build_body(exp, M)
    build_glazing(exp, M)
    build_front(exp, M)
    build_rear(exp, M)
    build_body_trim(exp, M)
    build_mirrors(exp, M)
    rows = build_interior(exp, M)
    build_wheels(prev, M)
    build_ground(prev, M)

    tris = 0
    for ob in exp.objects:
        if ob.type == "MESH":
            tris += sum(len(p.vertices) - 2 for p in ob.data.polygons)
    print(f"[bus] export objects: {len([o for o in exp.objects])}, triangles: {tris:,}, seating: {rows}")

    if a.blend:
        bpy.ops.wm.save_as_mainfile(filepath=bpy.path.abspath(a.blend))
        print("[bus] saved", a.blend)
    if a.render:
        setup_world_and_render(prev, a.samples, a.res, a.device)
        camera(a.view)
        bpy.context.scene.render.filepath = a.render
        bpy.ops.render.render(write_still=True)
        print("[bus] rendered", a.render)


if __name__ == "__main__":
    main()
