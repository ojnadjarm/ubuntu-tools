"""Rounded, smooth-shaded bpy primitives, empties, text and extruded 2D outlines."""
import math

import bpy

FONT = "/usr/share/fonts/truetype/jetbrains-mono/JetBrainsMono-Bold.ttf"


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def finish(o, mat, name, parent, smooth=True):
    o.name = name
    if mat:
        o.data.materials.append(mat)
    if parent:
        o.parent = parent
    if smooth and hasattr(o.data, "polygons"):
        o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    return o


def rounded_box(name, size, bevel, mat=None, loc=(0, 0, 0), parent=None, subsurf=2, segments=4, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)  # the defaults would bake loc/rot too
    b = o.modifiers.new("bevel", "BEVEL")
    b.width, b.segments, b.limit_method = bevel, segments, "NONE"
    if subsurf:
        s = o.modifiers.new("sub", "SUBSURF")
        s.levels = s.render_levels = subsurf
    return finish(o, mat, name, parent)


def sphere(name, r, mat=None, loc=(0, 0, 0), scale=(1, 1, 1), parent=None, seg=64):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=seg, ring_count=seg // 2)
    o = bpy.context.object
    o.scale = scale
    return finish(o, mat, name, parent)


def cylinder(name, r, depth, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, bevel=0.0, verts=64):
    """Cylinder; with bevel, angle-limited bevel + weighted normals keep the caps flat and the rims soft."""
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, 3, "ANGLE"
        o.modifiers.new("wn", "WEIGHTED_NORMAL")
    return finish(o, mat, name, parent)


def torus(name, major, minor, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, location=loc, rotation=rot,
                                     major_segments=96, minor_segments=24)
    return finish(bpy.context.object, mat, name, parent)


def cone(name, r1, r2, depth, mat=None, loc=(0, 0, 0), rot=(0, 0, 0), parent=None, verts=4, bevel=0.0):
    """Cone or frustum; verts=4 with 45 deg z-rotation gives a clean prism roof."""
    bpy.ops.mesh.primitive_cone_add(radius1=r1, radius2=r2, depth=depth, location=loc, rotation=rot, vertices=verts)
    o = bpy.context.object
    if bevel:
        b = o.modifiers.new("bevel", "BEVEL")
        b.width, b.segments, b.limit_method = bevel, 3, "ANGLE"
        o.modifiers.new("wn", "WEIGHTED_NORMAL")
    return finish(o, mat, name, parent, smooth=bool(bevel))


def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.location = loc
    if parent:
        o.parent = parent
    return o


def text(name, body, size, mat=None, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), parent=None, extrude=0.0, font=FONT):
    c = bpy.data.curves.new(name, "FONT")
    c.body, c.size, c.extrude, c.align_x, c.align_y = body, size, extrude, "CENTER", "CENTER"
    c.font = bpy.data.fonts.load(font, check_existing=True)
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    o.location, o.rotation_euler = loc, rot
    if mat:
        c.materials.append(mat)
    if parent:
        o.parent = parent
    return o


def outline(name, rings, depth, mat=None, scale=1.0, bevel=0.0, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), parent=None):
    """Extrude closed 2D polylines (outer rings and holes alike: the fill is even-odd) into a solid with rounded edges."""
    c = bpy.data.curves.new(name, "CURVE")
    c.dimensions, c.fill_mode = "2D", "BOTH"
    c.extrude, c.bevel_depth, c.bevel_resolution = depth, bevel, 3
    for ring in rings:
        sp = c.splines.new("POLY")
        sp.points.add(len(ring) - 1)
        for p, (x, y) in zip(sp.points, ring):
            p.co = (x * scale, y * scale, 0, 1)
        sp.use_cyclic_u = True
    o = bpy.data.objects.new(name, c)
    bpy.context.collection.objects.link(o)
    o.location, o.rotation_euler = loc, rot
    if mat:
        c.materials.append(mat)
    if parent:
        o.parent = parent
    return o
