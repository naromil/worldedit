"""bl_render.py — runs inside Blender. Reads a bundle and a frame plan, writes PNGs.

    blender -b --factory-startup --python bl_render.py -- <bundle_dir> <plan.json>

The plan decides everything about time (which units are visible, what is falling, where the
camera is); this file only builds the scene and executes it. A frame whose file already exists
is skipped, so an interrupted render resumes where it stopped.
"""
import json
import math
import os
import sys
import time

import bpy
import numpy as np

SUN = {  # elevation, azimuth offset from the camera, sun energy, colour, sky strength, lamp, exposure
    "golden": dict(elev=22, az=58, energy=5.5, color=(1.0, 0.78, 0.55), sky=0.13, lamp=7.0, exposure=0.0),
    "noon":   dict(elev=58, az=48, energy=5.5, color=(1.0, 0.97, 0.92), sky=0.16, lamp=5.0, exposure=0.0),
    "dusk":   dict(elev=7, az=70, energy=1.5, color=(1.0, 0.50, 0.28), sky=0.10, lamp=30.0, exposure=0.25),
}


def say(*a):
    print("[qcfilm]", *a, flush=True)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


# ------------------------------------------------------------------ materials
def add(nodes, kind, **inputs):
    n = nodes.new(kind)
    for k, v in inputs.items():
        n.inputs[k].default_value = v
    return n


def make_material(m, tex_dir, images):
    mat = bpy.data.materials.new(f"m{m['id']}_{m['tail']}")
    tree = mat.node_tree if mat.use_nodes else None
    if tree is None:
        mat.use_nodes = True
        tree = mat.node_tree
    nodes, links = tree.nodes, tree.links
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    cls = m["cls"]

    # texture, sampled like the game: nearest, no mip blur
    rgb_out, alpha_out = None, None
    if m.get("file"):
        path = os.path.join(tex_dir, m["file"])
        img = images.get(path)
        if img is None:
            img = bpy.data.images.load(path)
            img.colorspace_settings.name = "sRGB"
            img.alpha_mode = "STRAIGHT"
            images[path] = img
        tex = nodes.new("ShaderNodeTexImage")
        tex.image = img
        tex.interpolation = "Closest"
        tex.extension = "CLIP"
        uv = nodes.new("ShaderNodeUVMap")
        uv.uv_map = "UVMap"
        links.new(uv.outputs["UV"], tex.inputs["Vector"])
        rgb_out, alpha_out = tex.outputs["Color"], tex.outputs["Alpha"]

    tint = nodes.new("ShaderNodeAttribute")
    tint.attribute_type = "GEOMETRY"
    tint.attribute_name = "tint"
    mul = nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs["Factor"].default_value = 1.0
    links.new(tint.outputs["Color"], mul.inputs["B"])
    if rgb_out:
        links.new(rgb_out, mul.inputs["A"])
    else:
        mul.inputs["A"].default_value = (0.5, 0.5, 0.5, 1)
    base = mul.outputs["Result"]

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    links.new(base, bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = m["rough"]
    bsdf.inputs["Metallic"].default_value = m["metal"]

    # pixel relief: dark texels read as mortar and grain under a low sun
    luma = None
    if rgb_out:
        luma = nodes.new("ShaderNodeRGBToBW")
        links.new(rgb_out, luma.inputs["Color"])
        if cls in ("solid", "foliage"):
            bump = add(nodes, "ShaderNodeBump", Strength=0.55 if not m["metal"] else 0.3, Distance=0.035)
            links.new(luma.outputs["Val"], bump.inputs["Height"])
            links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
            # darker texels are rougher, so highlights break up across a face
            rmap = nodes.new("ShaderNodeMapRange")
            rmap.inputs["To Min"].default_value = min(1.0, m["rough"] + 0.14)
            rmap.inputs["To Max"].default_value = max(0.05, m["rough"] - 0.10)
            links.new(luma.outputs["Val"], rmap.inputs["Value"])
            links.new(rmap.outputs["Result"], bsdf.inputs["Roughness"])

    # block light: only the bright texels of a lantern glow, not its iron cage
    if m.get("emit") and luma:
        mask = nodes.new("ShaderNodeMapRange")
        mask.inputs["From Min"].default_value = 0.30
        mask.inputs["From Max"].default_value = 0.72
        mask.inputs["To Min"].default_value = 0.0
        mask.inputs["To Max"].default_value = 1.0
        links.new(luma.outputs["Val"], mask.inputs["Value"])
        val = nodes.new("ShaderNodeMath")
        val.operation = "MULTIPLY"
        val.inputs[1].default_value = LAMP * (m["emit"] / 15.0)
        val.name = "lamp"
        links.new(mask.outputs["Result"], val.inputs[0])
        # squared, so a lamp stays orange instead of clipping to white
        deep = nodes.new("ShaderNodeGamma")
        deep.inputs["Gamma"].default_value = 2.2
        links.new(rgb_out, deep.inputs["Color"])
        links.new(deep.outputs["Color"], bsdf.inputs["Emission Color"])
        links.new(val.outputs["Value"], bsdf.inputs["Emission Strength"])

    surface = bsdf.outputs["BSDF"]
    if cls == "glass":
        # thin architectural glass: frame texels stay solid, the pane reflects at grazing angles
        trans = nodes.new("ShaderNodeBsdfTransparent")
        links.new(base, trans.inputs["Color"])
        gloss = nodes.new("ShaderNodeBsdfGlossy") if "ShaderNodeBsdfGlossy" in dir(bpy.types) \
            else nodes.new("ShaderNodeBsdfAnisotropic")
        gloss.inputs["Roughness"].default_value = 0.04
        fres = nodes.new("ShaderNodeFresnel")
        fres.inputs["IOR"].default_value = 1.5
        pane = nodes.new("ShaderNodeMixShader")
        links.new(fres.outputs["Fac"], pane.inputs[0])
        links.new(trans.outputs["BSDF"], pane.inputs[1])
        links.new(gloss.outputs["BSDF"], pane.inputs[2])
        mix = nodes.new("ShaderNodeMixShader")
        if alpha_out:
            links.new(alpha_out, mix.inputs[0])
        links.new(pane.outputs["Shader"], mix.inputs[1])
        links.new(surface, mix.inputs[2])
        surface = mix.outputs["Shader"]
    elif cls == "water":
        bsdf.inputs["Alpha"].default_value = 0.72
        noise = add(nodes, "ShaderNodeTexNoise", Scale=2.2, Detail=3.0)
        bump = add(nodes, "ShaderNodeBump", Strength=0.12, Distance=0.1)
        links.new(noise.outputs["Fac"], bump.inputs["Height"])
        links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    elif m.get("has_alpha") and alpha_out:
        cut = nodes.new("ShaderNodeMath")
        cut.operation = "GREATER_THAN"
        cut.inputs[1].default_value = 0.5
        links.new(alpha_out, cut.inputs[0])
        solid = surface
        if cls == "foliage":        # sunlight through leaves
            leaf = nodes.new("ShaderNodeBsdfTranslucent")
            links.new(base, leaf.inputs["Color"])
            lit = nodes.new("ShaderNodeMixShader")
            lit.inputs[0].default_value = 0.35
            links.new(surface, lit.inputs[1])
            links.new(leaf.outputs["BSDF"], lit.inputs[2])
            solid = lit.outputs["Shader"]
        hole = nodes.new("ShaderNodeBsdfTransparent")
        mix = nodes.new("ShaderNodeMixShader")
        links.new(cut.outputs["Value"], mix.inputs[0])
        links.new(hole.outputs["BSDF"], mix.inputs[1])
        links.new(solid, mix.inputs[2])
        surface = mix.outputs["Shader"]
    links.new(surface, out.inputs["Surface"])
    return mat


# ----------------------------------------------------------------------- mesh
def make_mesh(name, verts, uv, tint, mats, materials):
    """One object from F quads. Faces are not shared: each carries its own UV corners."""
    f = len(mats)
    mesh = bpy.data.meshes.new(name)
    mesh.vertices.add(f * 4)
    mesh.vertices.foreach_set("co", verts.reshape(-1))
    mesh.loops.add(f * 4)
    mesh.loops.foreach_set("vertex_index", np.arange(f * 4, dtype=np.int32))
    mesh.polygons.add(f)
    mesh.polygons.foreach_set("loop_start", np.arange(f, dtype=np.int32) * 4)
    used = sorted(set(mats.tolist()))
    remap = {m: i for i, m in enumerate(used)}
    for m in used:
        mesh.materials.append(materials[m])
    mesh.polygons.foreach_set("material_index", np.array([remap[m] for m in mats.tolist()], np.int32))
    mesh.polygons.foreach_set("use_smooth", np.zeros(f, dtype=bool))
    mesh.update(calc_edges=True)
    mesh.validate(clean_customdata=False)
    layer = mesh.uv_layers.new(name="UVMap")
    layer.uv.foreach_set("vector", uv.reshape(-1))
    colours = mesh.attributes.new("tint", "FLOAT_COLOR", "CORNER")
    rgba = np.ones((f * 4, 4), np.float32)
    rgba[:, :3] = np.repeat(tint, 4, axis=0)
    colours.data.foreach_set("color", rgba.reshape(-1))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def make_cage(accent):
    """A unit-cube edge frame; scaled onto the cell being placed, invisible to light."""
    s = 0.0075
    bars = []
    for a in (0, 1):
        for b in (0, 1):
            bars.append(((-s, a - s, b - s), (1 + s, a + s, b + s)))
            bars.append(((a - s, -s, b - s), (a + s, 1 + s, b + s)))
            bars.append(((a - s, b - s, -s), (a + s, b + s, 1 + s)))
    verts, faces = [], []
    for lo, hi in bars:
        n = len(verts)
        verts += [(x, y, z) for x in (lo[0], hi[0]) for y in (lo[1], hi[1]) for z in (lo[2], hi[2])]
        faces += [(n, n + 1, n + 3, n + 2), (n + 4, n + 6, n + 7, n + 5), (n, n + 4, n + 5, n + 1),
                  (n + 2, n + 3, n + 7, n + 6), (n, n + 2, n + 6, n + 4), (n + 1, n + 5, n + 7, n + 3)]
    mesh = bpy.data.meshes.new("cage")
    mesh.from_pydata(verts, [], faces)
    mat = bpy.data.materials.new("cage")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*accent, 1)
    em.inputs["Strength"].default_value = 1.6
    out = nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(em.outputs[0], out.inputs["Surface"])
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("cage", mesh)
    bpy.context.scene.collection.objects.link(obj)
    for ray in ("visible_diffuse", "visible_glossy", "visible_transmission",
                "visible_volume_scatter", "visible_shadow"):
        setattr(obj, ray, False)
    return obj


def make_ground(z, radius):
    mesh = bpy.data.meshes.new("ground")
    r = radius
    mesh.from_pydata([(-r, -r, z), (r, -r, z), (r, r, z), (-r, r, z)], [], [(0, 1, 2, 3)])
    mat = bpy.data.materials.new("ground")
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.72
    noise = add(nodes, "ShaderNodeTexNoise", Scale=0.11, Detail=6.0, Roughness=0.55)
    ramp = nodes.new("ShaderNodeMapRange")
    ramp.inputs["To Min"].default_value = 0.30
    ramp.inputs["To Max"].default_value = 0.42
    links.new(noise.outputs["Fac"], ramp.inputs["Value"])
    hsv = nodes.new("ShaderNodeCombineColor")
    # a warm pale paving: the ground should not hand the sky's blue back to the building
    warm = {0: 1.0, 1: 0.86, 2: 0.66}
    for i, k in warm.items():
        ch = nodes.new("ShaderNodeMath")
        ch.operation = "MULTIPLY"
        ch.inputs[1].default_value = k
        links.new(ramp.outputs["Result"], ch.inputs[0])
        links.new(ch.outputs["Value"], hsv.inputs[i])
    links.new(hsv.outputs[0], bsdf.inputs["Base Color"])
    out = nodes.new("ShaderNodeOutputMaterial")
    links.new(bsdf.outputs[0], out.inputs["Surface"])
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("ground", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


# ---------------------------------------------------------------------- world
def set_world(scene, preset, cam_azimuth):
    p = SUN[preset]
    world = bpy.data.worlds.new("sky")
    scene.world = world
    world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    nodes.clear()
    sky = nodes.new("ShaderNodeTexSky")
    sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_disc = False
    sky.sun_elevation = math.radians(max(p["elev"], 1.0))
    az = cam_azimuth + math.radians(p["az"])   # measured like the camera: from +x toward -y
    sky.sun_rotation = (math.pi / 2 + az) % (2 * math.pi)   # the sky measures clockwise from +y
    bg = nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = p["sky"]
    out = nodes.new("ShaderNodeOutputWorld")
    links.new(sky.outputs[0], bg.inputs["Color"])
    links.new(bg.outputs[0], out.inputs["Surface"])

    lamp = bpy.data.lights.new("sun", "SUN")
    lamp.energy = p["energy"]
    lamp.color = p["color"]
    lamp.angle = math.radians(2.2)
    obj = bpy.data.objects.new("sun", lamp)
    scene.collection.objects.link(obj)
    e = math.radians(p["elev"])
    toward_sun = (math.cos(e) * math.cos(az), -math.cos(e) * math.sin(az), math.sin(e))
    look_at(obj, toward_sun, (0, 0, 0))
    return obj


def setup_cycles(scene, plan):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    picked = "CPU"
    for backend in ("OPTIX", "CUDA"):
        try:
            prefs.compute_device_type = backend
            prefs.get_devices()
            gpus = [d for d in prefs.devices if d.type == backend]
            if gpus:
                for d in prefs.devices:
                    d.use = d.type == backend
                picked = backend
                break
        except (TypeError, RuntimeError):
            continue
    c = scene.cycles
    c.device = "GPU" if picked != "CPU" else "CPU"
    say("cycles device:", picked)
    c.use_adaptive_sampling = True
    c.adaptive_threshold = plan["noise"]
    c.use_denoising = True
    c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.denoising_use_gpu = picked != "CPU"
    c.max_bounces = 8
    c.diffuse_bounces = 4
    c.glossy_bounces = 4
    c.transmission_bounces = 8
    c.transparent_max_bounces = 48
    c.volume_bounces = 0
    c.sample_clamp_indirect = 8.0
    c.sample_clamp_direct = 0
    c.use_light_tree = True
    c.caustics_reflective = False
    c.caustics_refractive = False
    c.blur_glossy = 1.0
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = plan["resolution"]
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    vs = scene.view_settings
    vs.view_transform = "AgX"
    try:
        vs.look = plan.get("look", "AgX - Medium High Contrast")
    except TypeError:
        say("no such look:", plan.get("look"))
    vs.exposure = SUN[plan["time"]]["exposure"] + plan.get("exposure", 0.0)


def look_at(obj, eye, target):
    from mathutils import Vector
    obj.location = eye
    obj.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    bundle, plan_path = argv[0], argv[1]
    with open(os.path.join(bundle, "scene.json")) as f:
        info = json.load(f)
    with open(plan_path) as f:
        plan = json.load(f)
    todo = [fr for fr in plan["frames"] if not os.path.exists(fr["path"])]
    say(f"{len(plan['frames'])} frames planned, {len(todo)} to render")
    if not todo:
        return

    global LAMP
    LAMP = plan["lamp"] if plan["lamp"] is not None else SUN[plan["time"]]["lamp"]
    reset()
    scene = bpy.context.scene
    setup_cycles(scene, plan)
    geo = np.load(os.path.join(bundle, "geometry.npz"))
    images = {}
    tex_dir = os.path.join(bundle, "textures")
    materials = {m["id"]: make_material(m, tex_dir, images) for m in info["materials"]}

    t0 = time.time()
    order = np.argsort(geo["unit"], kind="stable")
    unit_sorted = geo["unit"][order]
    objects = {}
    for u in range(info["n_units"]):
        i0, i1 = np.searchsorted(unit_sorted, [u, u + 1])
        if i0 == i1:
            continue
        sel = order[i0:i1]
        objects[u] = make_mesh(f"qc{u:04d}", geo["verts"][sel], geo["uv"][sel], geo["tint"][sel],
                               geo["mat"][sel], materials)
    say(f"{len(objects)} unit meshes, {len(geo['mat'])} faces, {time.time() - t0:.1f}s")

    make_ground(info["ground_z"], plan["camera_radius"] * 8)
    set_world(scene, plan["time"], plan["camera_azimuth"])
    cage = make_cage((0.25, 0.75, 1.0))
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = plan["lens"]
    cam_data.sensor_width = 36
    cam_data.clip_end = plan["camera_radius"] * 50
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    cells = info["unit_boxes"]
    frames_done = 0
    t0 = time.time()
    for fr in todo:
        visible = set(fr["visible"])
        moving = fr.get("moving")
        for u, obj in objects.items():
            obj.hide_render = u not in visible
            obj.location = (0, 0, fr["drop"] if u == moving else 0.0)
        if fr.get("cage") is not None:
            lo, hi = cells[fr["cage"]]
            cage.hide_render = False
            cage.location = lo
            cage.scale = (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2])
        else:
            cage.hide_render = True
        look_at(cam, fr["eye"], fr["look"])
        scene.cycles.samples = fr["samples"]
        os.makedirs(os.path.dirname(fr["path"]), exist_ok=True)
        tmp = fr["path"] + ".part.png"
        scene.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        os.replace(tmp, fr["path"])       # a killed render leaves no half-written frame
        frames_done += 1
        rate = (time.time() - t0) / frames_done
        say(f"frame {frames_done}/{len(todo)} {os.path.basename(fr['path'])} "
            f"{rate:.1f}s/frame, {rate * (len(todo) - frames_done) / 60:.1f} min left")


LAMP = 12.0
main()
