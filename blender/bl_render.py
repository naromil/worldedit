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


def make_cage(accent, s=0.0075, name="cage", fade=False):
    """A unit-cube edge frame; scaled onto the cell being placed, invisible to light.
    fade: the emission is scaled by the object's colour (Object Info), so one material serves
    several frames of different strengths (qcfx glow)."""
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
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], faces)
    mesh.materials.append(fx_emission(name, accent, 1.6, fade))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    no_light(obj)
    return obj


def make_ghost_fill(colour, name="ghostfill"):
    """A unit cube of faint emission that goes clear with the object's colour (as fade cages)."""
    v = (CUBE_V + 0.5).tolist()
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(v, [], CUBE_F.tolist())
    mesh.materials.append(fx_emission(name, colour, 2.0, by_object=True))
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    no_light(obj)
    return obj


def no_light(obj):
    for ray in ("visible_diffuse", "visible_glossy", "visible_transmission",
                "visible_volume_scatter", "visible_shadow"):
        setattr(obj, ray, False)


def fx_emission(name, colour, strength, by_object=False, by_attribute=None):
    """An emission that lights nothing: strength x the object's colour (by_object) or x a
    mesh attribute's first channel (by_attribute)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    links = mat.node_tree.links
    nodes.clear()
    em = nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*colour, 1)
    em.inputs["Strength"].default_value = strength
    if by_object or by_attribute:
        src = nodes.new("ShaderNodeObjectInfo") if by_object else nodes.new("ShaderNodeAttribute")
        if by_attribute:
            src.attribute_name = by_attribute
        sep = nodes.new("ShaderNodeSeparateColor")
        links.new(src.outputs["Color"], sep.inputs[0])
        mul = nodes.new("ShaderNodeMath")
        mul.operation = "MULTIPLY"
        mul.inputs[1].default_value = strength
        links.new(sep.outputs[0], mul.inputs[0])
        links.new(mul.outputs[0], em.inputs["Strength"])
        # fading out means going clear, not dark: mix toward transparent by the same share
        clear = nodes.new("ShaderNodeBsdfTransparent")
        mix = nodes.new("ShaderNodeMixShader")
        links.new(sep.outputs[0], mix.inputs["Fac"])
        links.new(clear.outputs[0], mix.inputs[1])
        links.new(em.outputs[0], mix.inputs[2])
        surface = mix.outputs[0]
    else:
        surface = em.outputs[0]
    out = nodes.new("ShaderNodeOutputMaterial")
    links.new(surface, out.inputs["Surface"])
    for owner in (mat, getattr(mat, "cycles", None)):
        try:
            owner.emission_sampling = "NONE"      # specks are not lights: no light-tree noise
        except (AttributeError, TypeError):
            pass
    return mat


def dust_material():
    """Matte, coloured per cube by the mesh's colour attribute."""
    mat = bpy.data.materials.new("dust")
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    col = nodes.new("ShaderNodeAttribute")
    col.attribute_name = "dust"
    bsdf = nodes.new("ShaderNodeBsdfDiffuse")
    mat.node_tree.links.new(col.outputs["Color"], bsdf.inputs["Color"])
    out = nodes.new("ShaderNodeOutputMaterial")
    mat.node_tree.links.new(bsdf.outputs[0], out.inputs["Surface"])
    return mat


CUBE_V = np.array([(x, y, z) for x in (-0.5, 0.5) for y in (-0.5, 0.5) for z in (-0.5, 0.5)])
CUBE_F = np.array([(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)])


class Specks:
    """One object whose mesh is rebuilt every frame: a cube per row (qcfx dust / motes)."""

    def __init__(self, name, material, attribute):
        self.name, self.attribute = name, attribute
        self.mesh = bpy.data.meshes.new(name)
        self.mesh.materials.append(material)
        self.obj = bpy.data.objects.new(name, self.mesh)
        bpy.context.scene.collection.objects.link(self.obj)

    def show(self, pos, size, spin, colour):
        """pos (n, 3), size (n,), spin (n,) radians about z, colour (n, 3)."""
        old = self.mesh
        self.mesh = bpy.data.meshes.new(self.name)
        self.mesh.materials.append(old.materials[0])
        n = len(pos)
        if n:
            c, s = np.cos(spin), np.sin(spin)
            v = CUBE_V[None, :, :] * size[:, None, None]
            x = v[..., 0] * c[:, None] - v[..., 1] * s[:, None]
            y = v[..., 0] * s[:, None] + v[..., 1] * c[:, None]
            verts = np.stack([x, y, v[..., 2]], -1) + pos[:, None, :]
            faces = (CUBE_F[None] + 8 * np.arange(n)[:, None, None]).reshape(-1, 4)
            self.mesh.from_pydata(verts.reshape(-1, 3).tolist(), [], faces.tolist())
            attr = self.mesh.color_attributes.new(self.attribute, "FLOAT_COLOR", "POINT")
            rgba = np.concatenate([np.repeat(colour, 8, 0), np.ones((8 * n, 1))], 1)
            attr.data.foreach_set("color", rgba.astype(np.float32).reshape(-1))
        self.obj.data = self.mesh
        bpy.data.meshes.remove(old)
        self.obj.hide_render = n == 0


GROUND = {  # low and high albedo of the ground's mottling, per channel
    "paving": ((0.30, 0.258, 0.198), (0.42, 0.361, 0.277)),   # warm, so it hands no blue back
    "grass": ((0.075, 0.135, 0.040), (0.135, 0.215, 0.060)),
    "sand": ((0.47, 0.38, 0.25), (0.60, 0.50, 0.34)),
    # the walls of grass steps: turf more than earth, or far hills (all walls, seen side on) go brown
    "dirt": ((0.070, 0.098, 0.036), (0.120, 0.150, 0.054)),
    "sandstone": ((0.38, 0.30, 0.19), (0.49, 0.40, 0.26)),    # the walls of sand steps
}
STEP_WALL = {"grass": "dirt", "sand": "sandstone", "paving": "paving"}
# EEVEE only
GLOW = {"Type": "Fog Glow", "Quality": "Medium", "Threshold": 0.0, "Strength": 1.0, "Size": 0.6}
#   the lantern halo (finish_eevee), the light Cycles spills round a lamp
WALL_LIFT = 1.5    # how far a step wall's shading normal leans up (make_terrain)
EEVEE_CLIP = 60    # camera clip_end in camera radii (a raster depth buffer)


def ground_material(name, kind, near, sky, sky_strength, plot=None):
    """Mottled ground that melts into the sky far away. plot: dict(kind, lo, hi, apron): inside
    that rectangle (and `apron` blocks around it, the edge wandering a little) the ground is the
    plot's kind instead: a paved site in green country. -> (material, its haze sky node)."""
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    nodes.clear()
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.72
    noise = add(nodes, "ShaderNodeTexNoise", Scale=0.11, Detail=6.0, Roughness=0.55)

    def mottle(which):
        rgb = nodes.new("ShaderNodeCombineColor")
        low, high = GROUND[which]
        for i in range(3):
            ch = nodes.new("ShaderNodeMapRange")
            ch.inputs["To Min"].default_value = low[i]
            ch.inputs["To Max"].default_value = high[i]
            links.new(noise.outputs["Fac"], ch.inputs["Value"])
            links.new(ch.outputs["Result"], rgb.inputs[i])
        return rgb.outputs[0]

    colour = mottle(kind)
    if plot and plot["kind"] != kind:
        def math_(op, a, b=None):
            n = nodes.new("ShaderNodeMath")
            n.operation = op
            for socket, v in zip(n.inputs, (a, b)):
                if v is None:
                    continue
                if isinstance(v, (int, float)):
                    socket.default_value = v
                else:
                    links.new(v, socket)
            return n.outputs[0]
        pos = nodes.new("ShaderNodeNewGeometry")
        xyz = nodes.new("ShaderNodeSeparateXYZ")
        links.new(pos.outputs["Position"], xyz.inputs[0])
        beyond = []
        for i in range(2):
            c, h = (plot["lo"][i] + plot["hi"][i]) / 2, (plot["hi"][i] - plot["lo"][i]) / 2
            beyond.append(math_("SUBTRACT", math_("ABSOLUTE", math_("SUBTRACT", xyz.outputs[i], c)), h))
        edge = add(nodes, "ShaderNodeTexNoise", Scale=0.045, Detail=3.0, Roughness=0.5)
        wander = math_("MULTIPLY", math_("SUBTRACT", edge.outputs["Fac"], 0.5), 10.0)
        out_by = math_("ADD", math_("MAXIMUM", beyond[0], beyond[1]), wander)
        f = nodes.new("ShaderNodeMapRange")
        f.interpolation_type = "SMOOTHSTEP"
        f.inputs["From Min"].default_value = plot["apron"] - 1.5
        f.inputs["From Max"].default_value = plot["apron"] + 1.5
        links.new(out_by, f.inputs["Value"])
        mix = nodes.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        links.new(f.outputs["Result"], mix.inputs[0])
        links.new(mottle(plot["kind"]), mix.inputs[6])
        links.new(colour, mix.inputs[7])
        colour = mix.outputs[2]
    links.new(colour, bsdf.inputs["Base Color"])
    out = nodes.new("ShaderNodeOutputMaterial")
    # the far ground melts into the sky at the horizon, sampled from the same sky model
    haze = nodes.new("ShaderNodeTexSky")
    haze.sky_type = sky.sky_type
    haze.sun_disc = False
    haze.sun_elevation = sky.sun_elevation
    haze.sun_rotation = sky.sun_rotation
    geo = nodes.new("ShaderNodeNewGeometry")
    flip = nodes.new("ShaderNodeVectorMath")
    flip.operation = "MULTIPLY"
    flip.inputs[1].default_value = (-1, -1, 0)
    lift = nodes.new("ShaderNodeVectorMath")
    lift.operation = "ADD"
    lift.inputs[1].default_value = (0, 0, 0.012)
    links.new(geo.outputs["Incoming"], flip.inputs[0])
    links.new(flip.outputs[0], lift.inputs[0])
    links.new(lift.outputs[0], haze.inputs["Vector"])
    glow = nodes.new("ShaderNodeEmission")
    glow.inputs["Strength"].default_value = sky_strength
    links.new(haze.outputs[0], glow.inputs["Color"])
    cam = nodes.new("ShaderNodeCameraData")
    fade = nodes.new("ShaderNodeMapRange")
    fade.interpolation_type = "SMOOTHSTEP"
    fade.inputs["From Min"].default_value = near
    fade.inputs["From Max"].default_value = near * 14
    links.new(cam.outputs["View Distance"], fade.inputs["Value"])
    blend = nodes.new("ShaderNodeMixShader")
    links.new(fade.outputs["Result"], blend.inputs[0])
    links.new(bsdf.outputs[0], blend.inputs[1])
    links.new(glow.outputs[0], blend.inputs[2])
    links.new(blend.outputs[0], out.inputs["Surface"])
    return mat, haze


def make_ground(z, radius, near, sky, sky_strength, kind="paving", terrain=None, clip=None):
    """The endless plane. With a terrain whose country is not the plot's ground (a paved site
    among grass hills), the plane is the country and the plot a patch of `kind` on it."""
    mesh = bpy.data.meshes.new("ground")
    if clip is None:
        r = radius
        mesh.from_pydata([(-r, -r, z), (r, -r, z), (r, r, z), (-r, r, z)], [], [(0, 1, 2, 3)])
    else:
        # EEVEE dropped one huge quad far past the clip range for some camera angles (about 1
        # frame in 16 showed the sky under the build), so: a grid of tiles inside the clip range
        r = min(radius, clip * 0.7)
        n = 32
        xs = np.linspace(-r, r, n + 1)
        verts = [(x, y, z) for y in xs for x in xs]
        faces = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i)
                 for j in range(n) for i in range(n)]
        mesh.from_pydata(verts, [], faces)
    if terrain and terrain["surround"] != kind:
        mat, haze = ground_material("ground", terrain["surround"], near, sky, sky_strength,
                                    plot=dict(kind=kind, lo=terrain["lo"], hi=terrain["hi"],
                                              apron=terrain["flat"] * 0.75))
    else:
        mat, haze = ground_material("ground", kind, near, sky, sky_strength)
    mesh.materials.append(mat)
    obj = bpy.data.objects.new("ground", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj, haze


def make_terrain(path, terrain, z, near, sky, sky_strength):
    """The stepped land around the site (qcterrain.py's quads): tops in the country's ground,
    the walls between steps in its earth. -> the two materials' haze nodes."""
    data = np.load(path)
    verts, side = data["verts"].copy(), data["side"]
    verts[..., 2] += z
    f = len(side)
    mesh = bpy.data.meshes.new("terrain")
    mesh.vertices.add(f * 4)
    mesh.vertices.foreach_set("co", verts.reshape(-1))
    mesh.loops.add(f * 4)
    mesh.loops.foreach_set("vertex_index", np.arange(f * 4, dtype=np.int32))
    mesh.polygons.add(f)
    mesh.polygons.foreach_set("loop_start", np.arange(f, dtype=np.int32) * 4)
    top, haze_top = ground_material("terrain_top", terrain["surround"], near, sky, sky_strength)
    wall, haze_wall = ground_material("terrain_wall", STEP_WALL[terrain["surround"]], near, sky, sky_strength)
    mesh.materials.append(top)
    mesh.materials.append(wall)
    mesh.polygons.foreach_set("material_index", side.astype(np.int32))
    mesh.polygons.foreach_set("use_smooth", np.zeros(f, dtype=bool))
    mesh.update(calc_edges=True)
    mesh.validate(clean_customdata=False)
    if bpy.context.scene.render.engine != "CYCLES":
        # EEVEE has no bounce light off the sand, so a wall in shade came out as a dark dash;
        # tilting the walls' shading normals up lights them about as Cycles' bounce does
        q = verts.reshape(f, 4, 3)
        n = np.cross(q[:, 1] - q[:, 0], q[:, 3] - q[:, 0])
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        n[side.astype(bool)] += (0.0, 0.0, WALL_LIFT)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        mesh.normals_split_custom_set(np.repeat(n, 4, axis=0).tolist())
    obj = bpy.data.objects.new("terrain", mesh)
    bpy.context.scene.collection.objects.link(obj)
    say(f"terrain {terrain['kind']}: {f} quads")
    return [haze_top, haze_wall]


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
    aim_sun(sky, obj, preset, cam_azimuth)
    return sky, obj


def aim_sun(sky, lamp, preset, cam_azimuth):
    """Put sun and sky at the preset's angle from this camera; they must share an azimuth."""
    p = SUN[preset]
    az = cam_azimuth + math.radians(p["az"])   # measured like the camera: from +x toward -y
    sky.sun_rotation = (math.pi / 2 + az) % (2 * math.pi)   # the sky measures clockwise from +y
    e = math.radians(p["elev"])
    toward_sun = (math.cos(e) * math.cos(az), -math.cos(e) * math.sin(az), math.sin(e))
    look_at(lamp, toward_sun, (0, 0, 0))


def setup_eevee(scene, plan):
    """EEVEE (raster, GPU) for --engine eevee: screen-space ray tracing, soft sun shadows.
    Faster than Cycles; the look is close, not equal (no path-traced bounce light)."""
    scene.render.engine = "BLENDER_EEVEE"
    e = scene.eevee
    e.taa_render_samples = plan["frames"][0]["samples"] if plan["frames"] else 32
    for k, v in (("use_raytracing", True), ("use_shadows", True), ("shadow_ray_count", 2),
                 ("shadow_step_count", 8), ("use_fast_gi", True), ("fast_gi_method", "GLOBAL_ILLUMINATION"),
                 ("use_volumetric_shadows", False), ("use_gtao", True)):
        if hasattr(e, k):
            try:
                setattr(e, k, v)
            except (TypeError, AttributeError):
                say("eevee: cannot set", k)
    ro = getattr(e, "ray_tracing_options", None)
    if ro is not None:
        for k, v in (("resolution_scale", "2"), ("use_denoise", True)):
            try:
                setattr(ro, k, v)
            except (TypeError, AttributeError):
                pass
    say("render engine: EEVEE", bpy.app.version_string)


def finish_eevee(scene):
    """EEVEE's lamps light nothing round them, so the lanterns lost the warm halo Cycles gives
    them: bloom the emission pass alone and add it back, so the rest of the frame stays sharp."""
    for vl in scene.view_layers:
        vl.use_pass_emit = True
    tree = bpy.data.node_groups.new("eevee_glow", "CompositorNodeTree")
    tree.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = tree.nodes.new("CompositorNodeRLayers")
    glare = tree.nodes.new("CompositorNodeGlare")
    for k, v in GLOW.items():
        if k in glare.inputs:
            glare.inputs[k].default_value = v
    add_ = tree.nodes.new("ShaderNodeMix")
    add_.data_type = "RGBA"
    add_.blend_type = "ADD"
    add_.inputs[0].default_value = 1.0
    out = tree.nodes.new("NodeGroupOutput")
    tree.links.new(rl.outputs["Emission"], glare.inputs["Image"])
    tree.links.new(rl.outputs["Image"], add_.inputs[6])
    tree.links.new(glare.outputs["Glare"], add_.inputs[7])
    tree.links.new(add_.outputs[2], out.inputs[0])
    scene.compositing_node_group = tree
    scene.render.use_compositing = True


def setup_render(scene, plan):
    if plan.get("engine") == "eevee":
        setup_eevee(scene, plan)
    else:
        setup_cycles(scene, plan)
        return
    scene.render.use_persistent_data = False      # EEVEE kept last frame's hidden objects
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
    c.diffuse_bounces = plan.get("diffuse_bounces", 4)
    c.glossy_bounces = 4
    c.transmission_bounces = 8
    c.transparent_max_bounces = plan.get("transparent_bounces", 48)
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
    setup_render(scene, plan)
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

    sky, sun = set_world(scene, plan["time"], plan["camera_azimuth"])
    if plan.get("engine") == "eevee":
        finish_eevee(scene)
    terrain = info.get("terrain")
    near = plan["camera_radius"] * 2.5
    _, haze = make_ground(info["ground_z"], plan["camera_radius"] * 400, near, sky,
                          SUN[plan["time"]]["sky"], plan.get("ground", "paving"), terrain,
                          clip=EEVEE_CLIP * plan["camera_radius"] if plan.get("engine") == "eevee" else None)
    hazes = [haze]
    if terrain:
        hazes += make_terrain(os.path.join(bundle, "terrain.npz"), terrain, info["ground_z"], near, sky,
                              SUN[plan["time"]]["sky"])
    cage = make_cage((0.25, 0.75, 1.0))
    glows = []                                   # qcfx: a pool of fading outlines
    dust = Specks("dust", dust_material(), "dust")
    dust.obj.visible_shadow = False
    motes = Specks("motes", fx_emission("motes", plan.get("mote_colour", (1, 0.8, 0.5)), 9.0,
                                        by_attribute="mote"), "mote")
    no_light(motes.obj)
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = plan["lens"]
    cam_data.sensor_fit = "HORIZONTAL"   # AUTO would put the 36 mm on a portrait frame's height
    cam_data.sensor_width = 36
    cam_data.clip_end = plan["camera_radius"] * 1000
    if plan.get("engine") == "eevee":             # a raster depth buffer: 1:1e5 z-fights the ground
        cam_data.clip_start = 1.0
        cam_data.clip_end = plan["camera_radius"] * EEVEE_CLIP
    cam = bpy.data.objects.new("cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam

    ghosts = []                                  # vote candidates: per lot, cell cages + one fill
    gcol = plan.get("ghost_colour", (0.3, 0.72, 1.0))
    for g, boxes in enumerate(plan.get("ghosts") or []):
        objs = []
        for k, b in enumerate(boxes):
            c = make_cage(gcol, s=0.1, name=f"ghost{g}_{k}", fade=True)
            c.location, c.scale = b[:3], (b[3] - b[0], b[4] - b[1], b[5] - b[2])
            objs.append((c, 1.0))
        lo = np.min([b[:3] for b in boxes], axis=0)
        hi = np.max([b[3:] for b in boxes], axis=0)
        f = make_ghost_fill(gcol, name=f"ghostfill{g}")
        f.location, f.scale = lo.tolist(), (hi - lo).tolist()
        objs.append((f, 0.45))
        ghosts.append(objs)

    cells = info["unit_boxes"]
    frames_done = 0
    t0 = time.time()
    stop = os.environ.get("QC_STOP_FILE")      # qcpower.Watch: the charger was pulled
    for fr in todo:
        if stop and os.path.exists(stop):
            say(f"stopped on battery after {frames_done}/{len(todo)} frames; rerun on AC to resume")
            return
        visible = set(fr["visible"])
        moving = fr.get("moving")
        lifts = {int(u): dz for u, dz in (fr.get("lifts") or [])}
        for u, obj in objects.items():
            obj.hide_render = u not in visible
            obj.location = (0, 0, fr["drop"] if u == moving else lifts.get(u, 0.0))
        for g, objs in enumerate(ghosts):
            st = (fr.get("ghost") or [0.0] * len(ghosts))[g]
            for obj, share in objs:
                obj.hide_render = st <= 0.01
                obj.color = (st * share, st * share, st * share, 1)
        if fr.get("cage") is not None:
            lo, hi = cells[fr["cage"]]
            cage.hide_render = False
            cage.location = lo
            cage.scale = (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2])
        else:
            cage.hide_render = True
        glow = fr.get("glow") or []
        while len(glows) < len(glow):
            g = make_cage(plan.get("glow_colour", (1, 0.86, 0.62)), s=0.011, name=f"glow{len(glows)}",
                          fade=True)
            glows.append(g)
        for k, g in enumerate(glows):
            if k < len(glow):
                u, strength = glow[k]
                lo, hi = cells[u]
                g.location = lo
                g.scale = (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2])
                g.color = (strength, strength, strength, 1)
                g.hide_render = False
            else:
                g.hide_render = True
        rows = np.asarray(fr.get("dust") or np.zeros((0, 8)), float).reshape(-1, 8)
        dust.show(rows[:, :3], rows[:, 3], rows[:, 4], rows[:, 5:8])
        rows = np.asarray(fr.get("motes") or np.zeros((0, 5)), float).reshape(-1, 5)
        motes.show(rows[:, :3], rows[:, 3], np.zeros(len(rows)), np.repeat(rows[:, 4:5], 3, 1))
        look_at(cam, fr["eye"], fr["look"])
        if fr.get("sun_az") is not None:      # light fixed to the camera: a turntable
            aim_sun(sky, sun, plan["time"], fr["sun_az"])
            for haze in hazes:
                haze.sun_rotation = sky.sun_rotation
        if scene.render.engine == "CYCLES":
            scene.cycles.samples = fr["samples"]
        os.makedirs(os.path.dirname(fr["path"]), exist_ok=True)
        tmp = fr["path"] + ".part.png"
        scene.render.filepath = tmp
        bpy.context.view_layer.update()
        bpy.ops.render.render(write_still=True)
        os.replace(tmp, fr["path"])       # a killed render leaves no half-written frame
        frames_done += 1
        rate = (time.time() - t0) / frames_done
        say(f"frame {frames_done}/{len(todo)} {os.path.basename(fr['path'])} "
            f"{rate:.1f}s/frame, {rate * (len(todo) - frames_done) / 60:.1f} min left")


LAMP = 12.0
main()
