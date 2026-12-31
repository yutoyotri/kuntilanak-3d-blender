import math
import os
import random
import bpy
import bmesh
from mathutils import Vector

OUTPUT_DIR = "/home/antigravity/kuntilanak_3d"
RENDER_DIR = os.path.join(OUTPUT_DIR, "renders")
os.makedirs(RENDER_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def set_smooth(obj):
    if obj.type != "MESH":
        return
    for poly in obj.data.polygons:
        poly.use_smooth = True


def add_subsurf(obj, levels=2, render_levels=2):
    mod = obj.modifiers.new(name="Subsurf", type="SUBSURF")
    mod.levels = levels
    mod.render_levels = render_levels
    return mod


def create_material_skin():
    """Pale corpse skin with procedural veins AND smooth organic darkening around eyes/mouth."""
    mat = bpy.data.materials.new(name="Mat_CorpseSkin")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1100, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (750, 0)
    bsdf.inputs["Roughness"].default_value = 0.62
    bsdf.inputs["Subsurface Weight"].default_value = 0.15
    bsdf.inputs["Subsurface Scale"].default_value = 0.012
    bsdf.inputs["Specular IOR Level"].default_value = 0.28

    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1100, 0)

    # Fine skin blotches
    noise_blotch = nodes.new("ShaderNodeTexNoise")
    noise_blotch.location = (-800, 220)
    noise_blotch.inputs["Scale"].default_value = 14.0
    noise_blotch.inputs["Detail"].default_value = 8.0
    noise_blotch.inputs["Roughness"].default_value = 0.68

    # Subtle veins
    noise_vein_warp = nodes.new("ShaderNodeTexNoise")
    noise_vein_warp.location = (-850, -140)
    noise_vein_warp.inputs["Scale"].default_value = 10.0
    noise_vein_warp.inputs["Detail"].default_value = 6.0

    voronoi_vein = nodes.new("ShaderNodeTexVoronoi")
    voronoi_vein.location = (-600, -140)
    voronoi_vein.feature = "DISTANCE_TO_EDGE"
    voronoi_vein.inputs["Scale"].default_value = 22.0

    ramp_vein = nodes.new("ShaderNodeValToRGB")
    ramp_vein.location = (-350, -140)
    ramp_vein.color_ramp.elements[0].position = 0.0
    ramp_vein.color_ramp.elements[0].color = (0.35, 0.32, 0.36, 1.0)
    ramp_vein.color_ramp.elements[1].position = 0.06
    ramp_vein.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    ramp_skin = nodes.new("ShaderNodeValToRGB")
    ramp_skin.location = (-500, 220)
    ramp_skin.color_ramp.elements[0].position = 0.28
    ramp_skin.color_ramp.elements[0].color = (0.28, 0.27, 0.26, 1.0)
    ramp_skin.color_ramp.elements[1].position = 0.72
    ramp_skin.color_ramp.elements[1].color = (0.52, 0.50, 0.47, 1.0)

    mix_vein = nodes.new("ShaderNodeMix")
    mix_vein.data_type = "RGBA"
    mix_vein.blend_type = "MULTIPLY"
    mix_vein.location = (-80, 120)
    mix_vein.inputs["Factor"].default_value = 0.30

    # Ambient Occlusion node to naturally darken sunken eye sockets, mouth hollow, and creases!
    ao = nodes.new("ShaderNodeAmbientOcclusion")
    ao.location = (-80, 360)
    ao.samples = 16
    ao.inputs["Distance"].default_value = 0.045

    ramp_ao = nodes.new("ShaderNodeValToRGB")
    ramp_ao.location = (140, 360)
    ramp_ao.color_ramp.elements[0].position = 0.35
    ramp_ao.color_ramp.elements[0].color = (0.04, 0.035, 0.035, 1.0)
    ramp_ao.color_ramp.elements[1].position = 0.88
    ramp_ao.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)

    mix_ao = nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.location = (420, 180)
    mix_ao.inputs["Factor"].default_value = 0.92

    bump = nodes.new("ShaderNodeBump")
    bump.location = (420, -180)
    bump.inputs["Strength"].default_value = 0.10
    bump.inputs["Distance"].default_value = 0.002

    links.new(tex_coord.outputs["Object"], noise_blotch.inputs["Vector"])
    links.new(tex_coord.outputs["Object"], noise_vein_warp.inputs["Vector"])
    links.new(noise_vein_warp.outputs["Color"], voronoi_vein.inputs["Vector"])
    links.new(voronoi_vein.outputs["Distance"], ramp_vein.inputs["Fac"])
    links.new(noise_blotch.outputs["Fac"], ramp_skin.inputs["Fac"])

    links.new(ramp_skin.outputs["Color"], mix_vein.inputs["A"])
    links.new(ramp_vein.outputs["Color"], mix_vein.inputs["B"])

    links.new(ao.outputs["AO"], ramp_ao.inputs["Fac"])
    links.new(mix_vein.outputs["Result"], mix_ao.inputs["A"])
    links.new(ramp_ao.outputs["Color"], mix_ao.inputs["B"])
    links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])

    links.new(noise_blotch.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_material_dress():
    mat = bpy.data.materials.new(name="Mat_TatteredDress")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (1000, 0)

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (680, 0)
    bsdf.inputs["Roughness"].default_value = 0.90
    bsdf.inputs["Sheen Weight"].default_value = 0.30

    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-1000, 0)

    sep_xyz = nodes.new("ShaderNodeSeparateXYZ")
    sep_xyz.location = (-780, -220)

    map_z = nodes.new("ShaderNodeMapRange")
    map_z.location = (-560, -220)
    map_z.inputs["From Min"].default_value = 0.04
    map_z.inputs["From Max"].default_value = 1.05
    map_z.inputs["To Min"].default_value = 0.85
    map_z.inputs["To Max"].default_value = 0.12

    noise_stain = nodes.new("ShaderNodeTexNoise")
    noise_stain.location = (-750, 180)
    noise_stain.inputs["Scale"].default_value = 7.0
    noise_stain.inputs["Detail"].default_value = 10.0
    noise_stain.inputs["Roughness"].default_value = 0.72

    noise_splatter = nodes.new("ShaderNodeTexNoise")
    noise_splatter.location = (-750, -20)
    noise_splatter.inputs["Scale"].default_value = 16.0
    noise_splatter.inputs["Detail"].default_value = 8.0

    math_mul = nodes.new("ShaderNodeMath")
    math_mul.operation = "MULTIPLY"
    math_mul.location = (-340, -60)

    math_add = nodes.new("ShaderNodeMath")
    math_add.operation = "ADD"
    math_add.location = (-160, 80)

    ramp_stain = nodes.new("ShaderNodeValToRGB")
    ramp_stain.location = (60, 160)
    ramp_stain.color_ramp.elements[0].position = 0.36
    ramp_stain.color_ramp.elements[0].color = (0.58, 0.54, 0.48, 1.0)
    e_mid = ramp_stain.color_ramp.elements.new(0.66)
    e_mid.color = (0.28, 0.21, 0.16, 1.0)
    ramp_stain.color_ramp.elements[2].position = 0.90
    ramp_stain.color_ramp.elements[2].color = (0.10, 0.055, 0.045, 1.0)

    wave_u = nodes.new("ShaderNodeTexWave")
    wave_u.location = (-500, -450)
    wave_u.inputs["Scale"].default_value = 95.0
    wave_u.inputs["Distortion"].default_value = 1.5

    bump = nodes.new("ShaderNodeBump")
    bump.location = (350, -300)
    bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = 0.002

    links.new(tex_coord.outputs["Object"], sep_xyz.inputs["Vector"])
    links.new(sep_xyz.outputs["Z"], map_z.inputs["Value"])
    links.new(tex_coord.outputs["Object"], noise_stain.inputs["Vector"])
    links.new(tex_coord.outputs["Object"], noise_splatter.inputs["Vector"])
    links.new(tex_coord.outputs["Object"], wave_u.inputs["Vector"])

    links.new(noise_splatter.outputs["Fac"], math_mul.inputs[0])
    links.new(map_z.outputs["Result"], math_mul.inputs[1])
    links.new(noise_stain.outputs["Fac"], math_add.inputs[0])
    links.new(math_mul.outputs["Value"], math_add.inputs[1])
    links.new(math_add.outputs["Value"], ramp_stain.inputs["Fac"])

    links.new(ramp_stain.outputs["Color"], bsdf.inputs["Base Color"])
    links.new(wave_u.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_material_hair():
    mat = bpy.data.materials.new(name="Mat_DarkHair")
    mat.use_nodes = True
    nt = mat.node_tree
    nodes = nt.nodes
    links = nt.links
    nodes.clear()

    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (600, 0)
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (250, 0)
    bsdf.inputs["Base Color"].default_value = (0.012, 0.012, 0.014, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.68
    bsdf.inputs["Specular IOR Level"].default_value = 0.18

    tex_coord = nodes.new("ShaderNodeTexCoord")
    tex_coord.location = (-500, -100)
    wave = nodes.new("ShaderNodeTexWave")
    wave.location = (-250, -100)
    wave.wave_type = "BANDS"
    wave.bands_direction = "X"
    wave.inputs["Scale"].default_value = 75.0
    wave.inputs["Distortion"].default_value = 3.5

    bump = nodes.new("ShaderNodeBump")
    bump.location = (0, -150)
    bump.inputs["Strength"].default_value = 0.25
    bump.inputs["Distance"].default_value = 0.0015

    links.new(tex_coord.outputs["Generated"], wave.inputs["Vector"])
    links.new(wave.outputs["Fac"], bump.inputs["Height"])
    links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def create_material_eye():
    mat = bpy.data.materials.new(name="Mat_PaleEye")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.70, 0.72, 0.74, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.12
    bsdf.inputs["Coat Weight"].default_value = 0.85
    bsdf.inputs["Emission Color"].default_value = (0.55, 0.62, 0.68, 1.0)
    bsdf.inputs["Emission Strength"].default_value = 0.28
    return mat


def create_material_pupil():
    mat = bpy.data.materials.new(name="Mat_Pupil")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.015, 0.015, 0.015, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.1
    return mat


def create_material_teeth():
    mat = bpy.data.materials.new(name="Mat_Teeth")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.52, 0.47, 0.36, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.38
    return mat


def create_material_mouth():
    mat = bpy.data.materials.new(name="Mat_MouthCavity")
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (0.015, 0.005, 0.005, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    return mat


def build_head_and_face(mat_skin, mat_eye, mat_pupil, mat_teeth, mat_mouth):
    """Build gaunt horror head with deeply recessed eye sockets and hollow screaming mouth."""
    mesh = bpy.data.meshes.new("Kuntilanak_Head_Mesh")
    obj = bpy.data.objects.new("Kuntilanak_Head", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_skin)
    obj.data.materials.append(mat_mouth)

    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=36, radius=0.100)

    for v in bm.verts:
        x, y, z = v.co.x, v.co.y, v.co.z
        x *= 0.78
        y *= 0.94
        z *= 1.18

        # Taper jaw/chin downward
        if z < -0.02:
            t = min(1.0, abs(z + 0.02) / 0.10)
            x *= (1.0 - 0.34 * t)
            if y < 0:
                y *= (1.0 - 0.08 * t)

        # Cheekbones
        if -0.025 < z < 0.015 and y < -0.04 and 0.028 < abs(x) < 0.068:
            y -= 0.013 * math.cos((abs(x) - 0.045) * 35.0)

        # Sunken hollow cheeks
        if -0.055 < z < -0.015 and y < -0.03 and 0.024 < abs(x) < 0.065:
            y += 0.014

        # Deeply recessed eye sockets
        for sx in (-0.030, 0.030):
            dist_eye = math.sqrt((x - sx) ** 2 + (z - 0.016) ** 2)
            if y < -0.03 and dist_eye < 0.025:
                depth = (1.0 - dist_eye / 0.025) ** 1.4
                y += 0.032 * depth

        # Brow ridge
        if 0.028 < z < 0.048 and y < -0.04 and abs(x) < 0.055:
            y -= 0.009 * (1.0 - abs(x) / 0.055)

        # Nose bridge & tip
        if -0.012 < z < 0.028 and y < -0.05 and abs(x) < 0.015:
            nose_t = 1.0 - abs(x) / 0.015
            nose_h = 1.0 - abs(z - 0.002) / 0.025
            y -= 0.024 * max(0.0, nose_t * nose_h)

        # Deep hollow screaming mouth (pushed deep inward into skull, NO convex bulge!)
        mouth_dx = abs(x) / 0.022
        mouth_dz = abs(z - (-0.048)) / 0.028
        mouth_r = math.sqrt(mouth_dx ** 2 + mouth_dz ** 2)
        if y < -0.02 and mouth_r < 1.0:
            y += 0.075 * (1.0 - mouth_r ** 1.8)

        # Drop chin for screaming jaw
        if z < -0.065 and y < 0.01:
            z -= 0.020

        v.co = Vector((x, y, z + 1.585))

    bm.to_mesh(mesh)
    bm.free()

    # Only assign dark matte mouth cavity inside the deep mouth recess (y > -0.045)
    for poly in mesh.polygons:
        c = poly.center
        if c.y > -0.050 and c.y < 0.015 and abs(c.x) < 0.020 and 1.512 < c.z < 1.562:
            poly.material_index = 1

    set_smooth(obj)
    add_subsurf(obj, 2, 2)

    # Eyeballs nested inside the sunken sockets
    for side, sx in (("L", -0.030), ("R", 0.030)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=0.0125, location=(sx, -0.074, 1.601))
        eye = bpy.context.active_object
        eye.name = f"Eye_{side}"
        eye.data.materials.append(mat_eye)
        set_smooth(eye)
        eye.parent = obj

        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.0032, location=(sx, -0.0855, 1.601))
        pupil = bpy.context.active_object
        pupil.name = f"Pupil_{side}"
        pupil.data.materials.append(mat_pupil)
        set_smooth(pupil)
        pupil.parent = obj

    # Upper and lower teeth recessed slightly inside the lips
    for row_name, z_pos in (("UpperTeeth", 1.556), ("LowerTeeth", 1.518)):
        for i in range(-4, 5):
            angle = i * 0.22
            tx = math.sin(angle) * 0.015
            ty = -0.056 + (1.0 - math.cos(angle)) * 0.012
            bpy.ops.mesh.primitive_cube_add(size=0.0034, location=(tx, ty, z_pos))
            tooth = bpy.context.active_object
            tooth.name = f"{row_name}_{i+4}"
            tooth.scale = (0.85, 0.65, 1.2)
            tooth.data.materials.append(mat_teeth)
            set_smooth(tooth)
            tooth.parent = obj

    return obj


def build_body_base(mat_skin):
    """Build neck, wrists/forearms inside sleeves, full hands with connected fingers, and bare feet."""
    parts = []

    # Neck
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=24, radius1=0.062, radius2=0.043, depth=0.18)
    for v in bm.verts:
        v.co.z += 1.43
        v.co.y -= 0.005
    mesh = bpy.data.meshes.new("Neck_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    neck = bpy.data.objects.new("Kuntilanak_Neck", mesh)
    bpy.context.collection.objects.link(neck)
    neck.data.materials.append(mat_skin)
    set_smooth(neck)
    add_subsurf(neck, 1, 2)
    parts.append(neck)

    # Wrists, palms, fingers, and bare feet
    for side, sign in (("L", -1.0), ("R", 1.0)):
        # Wrist/forearm emerging from sleeve cuff (z = 0.98 down to 0.89)
        bpy.ops.mesh.primitive_cylinder_add(
            vertices=14, radius=0.022, depth=0.11,
            location=(sign * 0.236, -0.019, 0.935)
        )
        wrist = bpy.context.active_object
        wrist.name = f"Wrist_{side}"
        wrist.rotation_euler = (0.04, sign * -0.06, 0.0)
        wrist.data.materials.append(mat_skin)
        set_smooth(wrist)
        add_subsurf(wrist, 1, 2)
        parts.append(wrist)

        hand_x = sign * 0.242
        hand_y = -0.022
        hand_z = 0.865

        # Full palm connected to wrist
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(hand_x, hand_y, hand_z))
        palm = bpy.context.active_object
        palm.name = f"Hand_Palm_{side}"
        palm.scale = (0.024, 0.040, 0.058)
        palm.rotation_euler = (0.06, sign * -0.08, 0.0)
        palm.data.materials.append(mat_skin)
        set_smooth(palm)
        add_subsurf(palm, 2, 2)
        parts.append(palm)

        # 5 Fingers attached directly to palm bottom
        finger_specs = [
            ("Thumb", -0.016 * sign, -0.026, -0.018, 0.040, 0.30),
            ("Index", -0.005 * sign, -0.022, -0.040, 0.056, 0.20),
            ("Middle", 0.0, -0.007, -0.042, 0.062, 0.22),
            ("Ring", 0.004 * sign, 0.007, -0.040, 0.056, 0.25),
            ("Pinky", 0.007 * sign, 0.020, -0.036, 0.046, 0.28),
        ]
        for fname, dx, dy, dz, flen, curl in finger_specs:
            bpy.ops.mesh.primitive_cylinder_add(
                vertices=10, radius=0.0055, depth=flen,
                location=(hand_x + dx, hand_y + dy, hand_z + dz - flen * 0.42)
            )
            fobj = bpy.context.active_object
            fobj.name = f"Finger_{fname}_{side}"
            fobj.rotation_euler = (curl, sign * 0.10, 0.0)
            fobj.data.materials.append(mat_skin)
            set_smooth(fobj)
            add_subsurf(fobj, 1, 2)
            parts.append(fobj)

        # Bare Feet
        foot_x = sign * 0.095
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(foot_x, -0.055, 0.026))
        foot = bpy.context.active_object
        foot.name = f"Foot_{side}"
        foot.scale = (0.042, 0.105, 0.024)
        foot.data.materials.append(mat_skin)
        set_smooth(foot)
        add_subsurf(foot, 2, 2)
        parts.append(foot)

        for t in range(5):
            tx = foot_x + sign * (-0.028 + t * 0.014)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.0075, location=(tx, -0.155, 0.015))
            toe = bpy.context.active_object
            toe.name = f"Toe_{side}_{t}"
            toe.scale = (0.85, 1.4, 0.8)
            toe.data.materials.append(mat_skin)
            set_smooth(toe)
            parts.append(toe)

    return parts


def build_tattered_dress(mat_dress):
    """Build ankle-length pleated tattered gown with rounded sloped shoulders and long sleeves."""
    mesh = bpy.data.meshes.new("Kuntilanak_Dress_Mesh")
    obj = bpy.data.objects.new("Kuntilanak_Dress", mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat_dress)

    bm = bmesh.new()
    rings = 40
    segs = 64
    ring_verts = []

    for r in range(rings):
        t = r / (rings - 1)
        z = 0.055 + t * (1.41 - 0.055)

        if t < 0.72:
            st = 1.0 - t / 0.72
            rx = 0.132 + 0.178 * (st ** 0.85)
            ry = 0.102 + 0.138 * (st ** 0.85)
        elif t < 0.89:
            bt = (t - 0.72) / 0.17
            rx = 0.132 + 0.050 * bt
            ry = 0.102 + 0.026 * bt
        else:
            # Smoothly slope shoulders inward to collar
            ct = (t - 0.89) / 0.11
            rx = 0.182 * (1.0 - 0.56 * (ct ** 1.4))
            ry = 0.128 * (1.0 - 0.48 * (ct ** 1.4))

        row = []
        for s in range(segs):
            ang = (s / segs) * 2.0 * math.pi
            pleat_amp = 0.018 * max(0.0, 1.0 - t / 0.78)
            pleat = math.sin(ang * 14.0) * pleat_amp + math.cos(ang * 7.0 + t * 2.0) * (pleat_amp * 0.5)

            z_offset = 0.0
            if r < 3:
                tear = (math.sin(ang * 9.0) * 0.5 + math.cos(ang * 17.0) * 0.5) * 0.026 * (1.0 - r / 3.0)
                z_offset = tear

            vx = math.cos(ang) * (rx + pleat)
            vy = math.sin(ang) * (ry + pleat)
            v = bm.verts.new((vx, vy, z + z_offset))
            row.append(v)
        ring_verts.append(row)

    for r in range(rings - 1):
        for s in range(segs):
            s_next = (s + 1) % segs
            bm.faces.new((
                ring_verts[r][s],
                ring_verts[r][s_next],
                ring_verts[r + 1][s_next],
                ring_verts[r + 1][s],
            ))

    bm.to_mesh(mesh)
    bm.free()

    sol = obj.modifiers.new(name="Solidify", type="SOLIDIFY")
    sol.thickness = 0.004
    set_smooth(obj)
    add_subsurf(obj, 1, 2)

    # Rounded shoulder caps + long sleeves
    sleeves = []
    for side, sign in (("L", -1.0), ("R", 1.0)):
        # Rounded shoulder joint blending torso into sleeve
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=12, radius=0.058, location=(sign * 0.165, 0.0, 1.355))
        cap = bpy.context.active_object
        cap.name = f"Shoulder_Cap_{side}"
        cap.scale = (0.95, 0.90, 0.85)
        cap.data.materials.append(mat_dress)
        set_smooth(cap)
        sleeves.append(cap)

        smesh = bpy.data.meshes.new(f"Sleeve_{side}_Mesh")
        sobj = bpy.data.objects.new(f"Dress_Sleeve_{side}", smesh)
        bpy.context.collection.objects.link(sobj)
        sobj.data.materials.append(mat_dress)

        sbm = bmesh.new()
        s_rings = 18
        s_segs = 20
        s_rows = []
        for r in range(s_rings):
            t = r / (s_rings - 1)
            cx = sign * (0.168 + t * 0.068)
            cy = -0.018 * t
            cz = 1.355 - t * 0.445  # ends at Z=0.910 over wrist
            rad = 0.055 * (1.0 - 0.34 * t)
            row = []
            for s in range(s_segs):
                ang = (s / s_segs) * 2.0 * math.pi
                wrinkle = math.sin(t * 18.0 + ang * 2.0) * 0.003
                vx = cx + math.cos(ang) * (rad + wrinkle)
                vy = cy + math.sin(ang) * (rad + wrinkle)
                vz = cz
                if r == s_rings - 1:
                    vz += math.sin(ang * 5.0) * 0.010
                row.append(sbm.verts.new((vx, vy, vz)))
            s_rows.append(row)

        for r in range(s_rings - 1):
            for s in range(s_segs):
                sn = (s + 1) % s_segs
                sbm.faces.new((s_rows[r][s], s_rows[r][sn], s_rows[r + 1][sn], s_rows[r + 1][s]))

        sbm.to_mesh(smesh)
        sbm.free()
        sol_s = sobj.modifiers.new(name="Solidify", type="SOLIDIFY")
        sol_s.thickness = 0.003
        set_smooth(sobj)
        add_subsurf(sobj, 1, 2)
        sleeves.append(sobj)

    return [obj] + sleeves


def build_long_hair(mat_hair):
    """Build dense, tapered long black hair locks originating smoothly from the scalp."""
    random.seed(42)
    hair_objs = []

    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.096, location=(0.0, 0.010, 1.612))
    scalp = bpy.context.active_object
    scalp.name = "Hair_Scalp"
    scalp.scale = (0.85, 1.02, 1.05)
    scalp.data.materials.append(mat_hair)
    set_smooth(scalp)
    hair_objs.append(scalp)

    curve_data = bpy.data.curves.new("Hair_Strands_Curve", type="CURVE")
    curve_data.dimensions = "3D"
    curve_data.bevel_depth = 0.0065
    curve_data.bevel_resolution = 2
    curve_data.resolution_u = 12

    # Back & side hair locks originating smoothly from scalp crown (no flat tubes sticking up!)
    num_back_locks = 105
    for i in range(num_back_locks):
        ang = -0.15 * math.pi + (i / (num_back_locks - 1)) * 1.30 * math.pi
        # Root inside scalp near crown
        crown_r = random.uniform(0.035, 0.068)
        root_x = math.cos(ang) * crown_r * 0.85
        root_y = math.sin(ang) * crown_r + 0.012
        root_z = 1.675 - crown_r * 0.25

        # Shoulder/drape outward radius
        mid_x = math.cos(ang) * 0.095
        mid_y = math.sin(ang) * 0.105 + 0.012

        end_z = random.uniform(0.42, 0.82)
        flare = random.uniform(1.85, 2.75)

        spline = curve_data.splines.new("NURBS")
        pts = 8
        spline.points.add(pts - 1)
        for p in range(pts):
            pt = p / (pts - 1)
            if p == 0:
                px, py, pz = root_x, root_y, root_z
            elif p == 1:
                px, py, pz = mid_x, mid_y, 1.62
            else:
                dt = (p - 1) / (pts - 2)
                pz = 1.62 * (1.0 - dt) + end_z * dt
                spread = 1.0 + (flare - 1.0) * math.sin(dt * math.pi * 0.65)
                wave_x = math.sin(dt * 8.0 + i) * 0.014 * dt
                wave_y = math.cos(dt * 6.0 + i * 0.7) * 0.012 * dt
                px = mid_x * spread + wave_x
                py = mid_y * spread + wave_y
                if dt > 0.20 and py > -0.02:
                    py += 0.065 * math.sin(dt * math.pi * 0.8)

            spline.points[p].co = (px, py, pz, 1.0)
            # Taper radius smoothly to fine tip
            spline.points[p].radius = max(0.18, 1.15 - 0.95 * (pt ** 1.4))
        spline.use_endpoint_u = True

    # Front framing messy strands draping from top parting
    for side in (-1.0, 1.0):
        for j in range(14):
            spline = curve_data.splines.new("NURBS")
            pts = 7
            spline.points.add(pts - 1)
            rx = side * random.uniform(0.015, 0.045)
            ry = random.uniform(-0.040, 0.005)
            rz = 1.690
            sx = side * random.uniform(0.062, 0.090)
            sy = random.uniform(-0.068, -0.025)
            ez = random.uniform(0.85, 1.28)
            for p in range(pts):
                pt = p / (pts - 1)
                if p == 0:
                    px, py, pz = rx, ry, rz
                elif p == 1:
                    px, py, pz = sx, sy, 1.63
                else:
                    dt = (p - 1) / (pts - 2)
                    pz = 1.63 * (1.0 - dt) + ez * dt
                    px = sx * (1.0 + 0.55 * dt) + math.sin(dt * 9.0 + j) * 0.012
                    py = sy - 0.025 * math.sin(dt * math.pi * 0.5) + math.cos(dt * 7.0 + j) * 0.008
                spline.points[p].co = (px, py, pz, 1.0)
                spline.points[p].radius = max(0.15, 1.05 - 0.90 * (pt ** 1.3))
            spline.use_endpoint_u = True

    hair_curve_obj = bpy.data.objects.new("Kuntilanak_Hair_Locks", curve_data)
    bpy.context.collection.objects.link(hair_curve_obj)
    hair_curve_obj.data.materials.append(mat_hair)

    bpy.context.view_layer.objects.active = hair_curve_obj
    hair_curve_obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    set_smooth(hair_curve_obj)
    hair_objs.append(hair_curve_obj)

    return hair_objs


def build_armature():
    arm_data = bpy.data.armatures.new("Kuntilanak_Armature")
    arm_obj = bpy.data.objects.new("Kuntilanak_Rig", arm_data)
    bpy.context.collection.objects.link(arm_obj)
    bpy.context.view_layer.objects.active = arm_obj
    bpy.ops.object.mode_set(mode="EDIT")

    bones_spec = [
        ("root", None, (0, 0, 0), (0, 0, 0.15)),
        ("pelvis", "root", (0, 0, 0.92), (0, 0, 1.03)),
        ("spine_01", "pelvis", (0, 0, 1.03), (0, 0, 1.22)),
        ("chest", "spine_01", (0, 0, 1.22), (0, 0, 1.40)),
        ("neck", "chest", (0, 0, 1.40), (0, 0, 1.50)),
        ("head", "neck", (0, 0, 1.50), (0, 0, 1.69)),
        ("jaw", "head", (0, -0.02, 1.55), (0, -0.06, 1.51)),
        ("upper_arm.L", "chest", (-0.165, 0, 1.36), (-0.21, -0.01, 1.12)),
        ("forearm.L", "upper_arm.L", (-0.21, -0.01, 1.12), (-0.242, -0.022, 0.89)),
        ("hand.L", "forearm.L", (-0.242, -0.022, 0.89), (-0.242, -0.022, 0.78)),
        ("upper_arm.R", "chest", (0.165, 0, 1.36), (0.21, -0.01, 1.12)),
        ("forearm.R", "upper_arm.R", (0.21, -0.01, 1.12), (0.242, -0.022, 0.89)),
        ("hand.R", "forearm.R", (0.242, -0.022, 0.89), (0.242, -0.022, 0.78)),
        ("thigh.L", "pelvis", (-0.09, 0, 0.92), (-0.095, 0, 0.48)),
        ("shin.L", "thigh.L", (-0.095, 0, 0.48), (-0.095, 0, 0.06)),
        ("foot.L", "shin.L", (-0.095, 0, 0.06), (-0.095, -0.14, 0.02)),
        ("thigh.R", "pelvis", (0.09, 0, 0.92), (0.095, 0, 0.48)),
        ("shin.R", "thigh.R", (0.095, 0, 0.48), (0.095, 0, 0.06)),
        ("foot.R", "shin.R", (0.095, 0, 0.06), (0.095, -0.14, 0.02)),
    ]

    created = {}
    for name, parent_name, head, tail in bones_spec:
        b = arm_data.edit_bones.new(name)
        b.head = Vector(head)
        b.tail = Vector(tail)
        if parent_name:
            b.parent = created[parent_name]
        created[name] = b

    bpy.ops.object.mode_set(mode="OBJECT")
    arm_obj.show_in_front = True
    return arm_obj


def setup_horror_stage_and_lights():
    world = bpy.data.worlds.new("HorrorWorld")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.016, 0.018, 0.022, 1.0)
    bg.inputs["Strength"].default_value = 0.45

    bpy.ops.mesh.primitive_plane_add(size=8.0, location=(0, 0, 0))
    ground = bpy.context.active_object
    ground.name = "Stage_Floor"
    gmat = bpy.data.materials.new("Mat_Floor")
    gmat.use_nodes = True
    gbsdf = gmat.node_tree.nodes.get("Principled BSDF")
    gbsdf.inputs["Base Color"].default_value = (0.025, 0.027, 0.030, 1.0)
    gbsdf.inputs["Roughness"].default_value = 0.85
    ground.data.materials.append(gmat)

    bpy.ops.object.light_add(type="AREA", location=(-1.4, -2.2, 2.3))
    key = bpy.context.active_object
    key.name = "Light_Key_Cold"
    key.data.energy = 150.0
    key.data.color = (0.78, 0.86, 1.0)
    key.data.size = 1.2
    key.rotation_euler = (math.radians(58), 0, math.radians(-30))

    bpy.ops.object.light_add(type="AREA", location=(1.5, 2.0, 2.0))
    rim = bpy.context.active_object
    rim.name = "Light_Rim"
    rim.data.energy = 210.0
    rim.data.color = (0.72, 0.82, 0.95)
    rim.data.size = 1.0
    rim.rotation_euler = (math.radians(115), 0, math.radians(145))

    bpy.ops.object.light_add(type="AREA", location=(1.8, -1.6, 1.2))
    fill = bpy.context.active_object
    fill.name = "Light_Fill"
    fill.data.energy = 32.0
    fill.data.color = (0.85, 0.88, 0.95)
    fill.data.size = 1.5
    fill.rotation_euler = (math.radians(78), 0, math.radians(45))


def render_camera_view(name, cam_loc, target_loc, lens=50.0, res=(720, 1080)):
    scene = bpy.context.scene
    scene.render.resolution_x = res[0]
    scene.render.resolution_y = res[1]

    cam_data = bpy.data.cameras.new(f"Cam_{name}")
    cam_data.lens = lens
    cam_obj = bpy.data.objects.new(f"Cam_{name}", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    cam_obj.location = Vector(cam_loc)

    direction = Vector(target_loc) - Vector(cam_loc)
    rot_quat = direction.to_track_quat("-Z", "Y")
    cam_obj.rotation_euler = rot_quat.to_euler()

    scene.camera = cam_obj
    scene.render.filepath = os.path.join(RENDER_DIR, f"{name}.png")
    bpy.ops.render.render(write_still=True)


def main():
    clear_scene()

    mat_skin = create_material_skin()
    mat_dress = create_material_dress()
    mat_hair = create_material_hair()
    mat_eye = create_material_eye()
    mat_pupil = create_material_pupil()
    mat_teeth = create_material_teeth()
    mat_mouth = create_material_mouth()

    head = build_head_and_face(mat_skin, mat_eye, mat_pupil, mat_teeth, mat_mouth)
    body_parts = build_body_base(mat_skin)
    dress_parts = build_tattered_dress(mat_dress)
    hair_parts = build_long_hair(mat_hair)
    rig = build_armature()

    for obj in [head] + body_parts + dress_parts + hair_parts:
        obj.parent = rig

    setup_horror_stage_and_lights()

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_denoising = False
    scene.render.image_settings.file_format = "PNG"

    blend_path = os.path.join(OUTPUT_DIR, "kuntilanak.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)
    print(f"Saved Blender file: {blend_path}")

    bpy.ops.object.select_all(action="DESELECT")
    for obj in bpy.data.objects:
        if obj.name != "Stage_Floor" and obj.type in {"MESH", "ARMATURE"}:
            obj.select_set(True)
    glb_path = os.path.join(OUTPUT_DIR, "kuntilanak.glb")
    bpy.ops.export_scene.gltf(
        filepath=glb_path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
    )
    print(f"Exported GLB file: {glb_path}")

    render_camera_view("render_front", (0.0, -3.2, 0.92), (0.0, 0.0, 0.88), lens=50.0, res=(720, 1080))
    render_camera_view("render_side", (3.2, 0.0, 0.92), (0.0, 0.0, 0.88), lens=50.0, res=(720, 1080))
    render_camera_view("render_back", (0.0, 3.2, 0.92), (0.0, 0.0, 0.88), lens=50.0, res=(720, 1080))
    render_camera_view("render_closeup", (-0.12, -0.62, 1.60), (0.0, -0.05, 1.57), lens=65.0, res=(768, 768))


if __name__ == "__main__":
    main()
