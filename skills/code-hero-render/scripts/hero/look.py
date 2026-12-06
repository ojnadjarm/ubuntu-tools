"""Render settings (EEVEE, AgX), the DOF camera, and the compositor look (bloom, fog glow, dispersion, vignette)."""
import bpy

from .stage import aim

ASPECTS = {"1:1": (1, 1), "16:9": (16, 9), "9:16": (9, 16), "4:5": (4, 5)}


def resolution(size, aspect="1:1"):
    """size = the short side in px; returns (w, h) rounded to even numbers for H.264."""
    a, b = ASPECTS[aspect]
    k = size / min(a, b)
    return (int(round(a * k / 2)) * 2, int(round(b * k / 2)) * 2)


def render_settings(scene, res, samples, fps=30, frames=(1, 1), shutter=0.5, depth="16", raytrace=False):
    eevee = [e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items]
    scene.render.engine = next(e for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT") if e in eevee)
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.render.fps = fps
    scene.frame_start, scene.frame_end = frames
    e = scene.eevee
    e.taa_render_samples = samples
    e.use_shadows = True
    e.shadow_ray_count, e.shadow_step_count = 2, 6
    e.volumetric_tile_size, e.volumetric_samples, e.volumetric_end = "4", 64, 40
    e.use_volumetric_shadows = True
    e.use_raytracing = raytrace
    if raytrace:
        e.ray_tracing_method = "SCREEN"
        e.ray_tracing_options.resolution_scale = "2"
    scene.render.use_motion_blur = shutter > 0
    scene.render.motion_blur_shutter = shutter
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_depth = depth
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"


def camera(loc, target, lens=70, fstop=0.45, focus=None):
    """Long lens + very wide aperture: background emitters melt into bokeh. focus = the object to keep sharp."""
    d = bpy.data.cameras.new("cam")
    d.lens, d.dof.use_dof, d.dof.aperture_fstop, d.dof.aperture_blades = lens, True, fstop, 7
    d.dof.focus_object = focus or target
    d.clip_start = 0.05
    o = bpy.data.objects.new("cam", d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    aim(o, target)
    bpy.context.scene.camera = o
    return o


def look(scene, res, bloom=0.55, glow=0.3, vignette=0.28, dispersion=0.005):
    """Bloom (thr 0.9) + Fog Glow (thr 1.2), lens dispersion, soft vignette; the T1415 values are the defaults."""
    t = bpy.data.node_groups.new("Compositor", "CompositorNodeTree")
    scene.compositing_node_group = t
    t.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    n, ln = t.nodes, t.links
    img = n.new("CompositorNodeRLayers").outputs["Image"]
    for kind, strength, sz, thr in (("Bloom", bloom, 0.12, 0.9), ("Fog Glow", glow, 0.05, 1.2)):
        if not strength:
            continue
        g = n.new("CompositorNodeGlare")
        g.inputs["Type"].default_value = kind
        g.inputs["Threshold"].default_value = thr
        g.inputs["Strength"].default_value = strength
        g.inputs["Size"].default_value = sz
        ln.new(img, g.inputs["Image"])
        img = g.outputs["Image"]
    if dispersion:
        lens = n.new("CompositorNodeLensdist")
        lens.inputs["Dispersion"].default_value = dispersion
        lens.inputs["Fit"].default_value = True
        ln.new(img, lens.inputs["Image"])
        img = lens.outputs["Image"]
    if vignette:
        e = n.new("CompositorNodeEllipseMask")
        e.inputs["Size"].default_value = (1.05, 1.05)
        bl = n.new("CompositorNodeBlur")
        bl.inputs["Size"].default_value = (0.25 * res[0], 0.25 * res[1])
        bl.inputs["Type"].default_value = "Fast Gaussian"
        ln.new(e.outputs[0], bl.inputs["Image"])
        mr = n.new("ShaderNodeMapRange")
        mr.inputs["To Min"].default_value = 1.0 - vignette
        ln.new(bl.outputs[0], mr.inputs["Value"])
        mul = n.new("ShaderNodeMix")
        mul.data_type, mul.blend_type = "RGBA", "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        ln.new(img, mul.inputs[6])
        ln.new(mr.outputs[0], mul.inputs[7])
        img = mul.outputs[2]
    ln.new(img, n.new("NodeGroupOutput").inputs[0])
    return t
