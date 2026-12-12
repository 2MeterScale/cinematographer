"""ショット JSON から Blender の場面を組み、Cycles（GPU）で描画する。

使い方:
  blender -b --python blender_build.py -- <shot.json> <out_dir> [--frame N | --render] [--samples N]

出力: <out_dir>/scene.blend、<out_dir>/frames/####.exr（マルチレイヤー: Combined + Mist）
照明は HDRI だけ。曇天なので太陽ランプも逆光のリムライトも置かない。
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "cinematographer-camera" / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "cinematographer-acting" / "scripts"))
try:
    from camera import SENSORS  # noqa: E402
    from shot_spec import Shot, load_shot  # noqa: E402
except ImportError as exc:
    raise SystemExit(
        f"{exc}: install cinematographer-camera and cinematographer-acting "
        "in the same skills/ folder as cinematographer-graybox"
    ) from exc

GROUND_SIZE_M = 6000.0
GROUND_TEXTURE_TILE_M = 2.0
PUDDLE_NOISE_SCALE = 0.08
PUDDLE_THRESHOLD = 0.5
PUDDLE_ROUGHNESS = 0.02
PUDDLE_DARKEN = 0.25
SAND_ROUGHNESS_SCALE = 0.65
WATER_IOR = 1.33
MIST_START_M = 3.0
MIST_DEPTH_M = 1200.0
HANDHELD_HARMONICS = ((1.0, 1.0), (2.3, 0.45), (5.1, 0.18))
RIG_COLLECTION = "CH-rain"
RIG_OBJECT = "RIG-rain"
HEAD_BONE = "FK-Head"
NECK_BONE = "FK-Neck"
HEAD_LEAD_S = 0.35
HEAD_LEAD_FRACTION = 0.45
RIG_FORWARD_IS_MINUS_Y = True
ARM_DOWN_DEG = 72.0
FOREARM_BEND_DEG = 12.0
IKFK_BONE = "Properties_IKFK"
STAKE_RADIUS_M = 0.06
STAKE_HEIGHT_M = 1.4
SANDBAR_HEIGHT_M = 0.6
NEAR_GROUND_SIZE_M = 160.0
NEAR_GROUND_VERTS = 420
UNDULATION_AMP_M = 0.07
UNDULATION_WAVELENGTHS_M = (9.0, 17.0, 31.0)
RIPPLE_AMP_M = 0.03
RIPPLE_WAVELENGTH_M = 0.8
RIPPLE_DIRECTION_DEG = 20.0
HEIGHT_ATTRIBUTE = "height"
PUDDLE_LEVEL_M = -0.035
PUDDLE_FEATHER_M = 0.02
NEAR_GROUND_FADE_START_M = 55.0
NEAR_GROUND_FADE_END_M = 78.0


def smoothstep(t: float) -> float:
    t = min(1.0, max(0.0, t))
    return t * t * (3.0 - 2.0 * t)


def lerp(a: Vector, b: Vector, t: float) -> Vector:
    return a + (b - a) * t


# ----------------------------------------------------------------- 描画設定
def configure_gpu() -> list[str]:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.refresh_devices()
    gpus = []
    for device in prefs.devices:
        device.use = device.type == "METAL"
        if device.use:
            gpus.append(device.name)
    if not gpus:
        raise RuntimeError("no METAL GPU device found; refusing to render on CPU")
    return gpus


def configure_render(shot: Shot, out_dir: Path, samples: int | None) -> None:
    scene = bpy.context.scene
    render = scene.render
    render.engine = "CYCLES"
    render.fps = shot.fps
    scene.frame_start, scene.frame_end = 1, shot.frame_count
    render.resolution_x, render.resolution_y = shot.resolution
    render.resolution_percentage = 100
    render.use_motion_blur = True
    render.motion_blur_shutter = shot.camera.shutter_angle_deg / 360.0
    render.film_transparent = True  # 空は環境パスで別に受け取り、霞を地物だけにかける

    cycles = scene.cycles
    cycles.device = "GPU"
    cycles.samples = samples or shot.render.samples
    cycles.use_adaptive_sampling = True
    cycles.adaptive_threshold = 0.02
    cycles.use_denoising = shot.render.denoise
    cycles.denoiser = "OPENIMAGEDENOISE"
    cycles.denoising_input_passes = "RGB_ALBEDO_NORMAL"  # 少ないサンプルでもディテールが残る
    cycles.max_bounces = 6
    render.use_persistent_data = True  # 連番描画でシーンの再構築を省く

    view_layer = scene.view_layers[0]
    view_layer.use_pass_mist = True
    view_layer.use_pass_environment = True
    scene.world.mist_settings.start = MIST_START_M
    scene.world.mist_settings.depth = MIST_DEPTH_M
    scene.world.mist_settings.falloff = "LINEAR"

    # 現像は numpy 側で行うので、Blender の出力は線形のままにする
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    image = render.image_settings
    image.media_type = "MULTI_LAYER_IMAGE"  # Blender 5: マルチレイヤーは media_type で選ぶ
    image.file_format = "OPEN_EXR_MULTILAYER"
    image.color_depth = "16"
    image.exr_codec = "ZIP"
    render.filepath = str(out_dir / "frames" / "####")


# ----------------------------------------------------------------- 世界（空）
def build_world(shot: Shot, base: Path) -> None:
    world = bpy.data.worlds.new("Overcast")
    if hasattr(world, "use_nodes"):
        world.use_nodes = True
    nodes, links = world.node_tree.nodes, world.node_tree.links
    nodes.clear()
    env = nodes.new("ShaderNodeTexEnvironment")
    env.image = bpy.data.images.load(str(base / shot.light["hdri"]))
    mapping = nodes.new("ShaderNodeMapping")
    mapping.inputs["Rotation"].default_value[2] = math.radians(shot.light.get("rotation_deg", 0.0))
    coord = nodes.new("ShaderNodeTexCoord")
    background = nodes.new("ShaderNodeBackground")
    background.inputs["Strength"].default_value = shot.light.get("strength", 1.0)
    output = nodes.new("ShaderNodeOutputWorld")
    links.new(coord.outputs["Generated"], mapping.inputs["Vector"])
    links.new(mapping.outputs["Vector"], env.inputs["Vector"])
    links.new(env.outputs["Color"], background.inputs["Color"])
    links.new(background.outputs["Background"], output.inputs["Surface"])
    bpy.context.scene.world = world


# ----------------------------------------------------------------- 干潟
def _image_node(nodes, path: Path, colorspace: str):
    node = nodes.new("ShaderNodeTexImage")
    node.image = bpy.data.images.load(str(path))
    node.image.colorspace_settings.name = colorspace
    node.projection = "BOX"
    return node


def _sand_layer(nodes, links, base: Path, texture_id: str, mapping_out):
    """一組の砂テクスチャ（色、粗さ、法線）を読み、ノードの出力を返す。"""
    sand_dir = base / "assets" / "sand"
    diff = _image_node(nodes, sand_dir / f"{texture_id}_diff_2k.jpg", "sRGB")
    rough = _image_node(nodes, sand_dir / f"{texture_id}_rough_2k.exr", "Non-Color")
    normal = _image_node(nodes, sand_dir / f"{texture_id}_nor_gl_2k.exr", "Non-Color")
    for node in (diff, rough, normal):
        links.new(mapping_out, node.inputs["Vector"])
    return diff.outputs["Color"], rough.outputs["Color"], normal.outputs["Color"]


def tidal_heightfield(size_m: float, n: int, seed: int = 3) -> tuple:
    """緩いうねり（数本の正弦波の和）と方向のある砂紋。numpy だけで決定的に作る。"""
    import numpy as np

    rng = np.random.default_rng(seed)
    axis = np.linspace(-size_m / 2, size_m / 2, n, dtype=np.float32)
    x, y = np.meshgrid(axis, axis)
    height = np.zeros_like(x)
    for wavelength in UNDULATION_WAVELENGTHS_M:
        for _ in range(3):
            theta = rng.uniform(0, 2 * np.pi)
            phase = rng.uniform(0, 2 * np.pi)
            k = 2 * np.pi / wavelength
            height += np.sin(k * (x * np.cos(theta) + y * np.sin(theta)) + phase)
    height *= UNDULATION_AMP_M / (3 * len(UNDULATION_WAVELENGTHS_M)) * 2.2
    theta = math.radians(RIPPLE_DIRECTION_DEG)
    along = x * math.cos(theta) + y * math.sin(theta)
    across = -x * math.sin(theta) + y * math.cos(theta)
    # 砂紋: 位相のうねり（枝分かれ）、場所による振幅の消長、波長のゆらぎで格子感を消す
    wobble = sum(
        amp * np.sin(2 * np.pi * (across * np.cos(a) + along * np.sin(a)) / lam + ph)
        for amp, lam, a, ph in (
            (0.9, 3.1, 0.10, 0.4), (0.6, 7.3, -0.22, 2.1), (0.4, 1.7, 0.35, 1.3), (1.1, 13.0, 0.05, 5.0),
        )
    )
    patchiness = 0.55 + 0.45 * np.sin(2 * np.pi * (x * 0.37 + y * 0.91) / 9.0 + 0.7) * np.sin(2 * np.pi * (x * 0.8 - y * 0.6) / 14.0)
    stretch = 1.0 + 0.12 * np.sin(2 * np.pi * across / 21.0)
    ripple = np.sin(2 * np.pi * along / (RIPPLE_WAVELENGTH_M * stretch) + wobble)
    ripple = np.sign(ripple) * np.abs(ripple) ** 0.7  # 砂紋は山が鋭く谷が丸い
    height += RIPPLE_AMP_M * ripple * patchiness
    height += rng.normal(0, 0.002, height.shape).astype(np.float32)
    # 端は遠景の平面（z = 0）へなだらかに落とす
    radius = np.maximum(np.abs(x), np.abs(y))
    fade = np.clip((NEAR_GROUND_FADE_END_M - radius) / (NEAR_GROUND_FADE_END_M - NEAR_GROUND_FADE_START_M), 0.0, 1.0)
    fade = fade * fade * (3.0 - 2.0 * fade)
    return x, y, (height * fade).astype(np.float32)


def build_near_ground(material) -> None:
    """カメラ周辺 160 m の地面を実際に起伏させる。曇天では面の傾きだけが質感になる。"""
    import numpy as np

    n = NEAR_GROUND_VERTS
    x, y, height = tidal_heightfield(NEAR_GROUND_SIZE_M, n)
    # 水は低い所を水位まで満たす: 頂点は水位で切り、属性には元の高さ（= 深さの情報）を残す
    surface = np.maximum(height, PUDDLE_LEVEL_M)
    verts = np.stack([x.ravel(), y.ravel(), surface.ravel()], axis=1)
    idx = np.arange(n * n).reshape(n, n)
    faces = np.stack([idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()], axis=1)
    mesh = bpy.data.meshes.new("NearFlat")
    mesh.from_pydata(verts.tolist(), [], faces.tolist())
    mesh.update()
    for poly in mesh.polygons:
        poly.use_smooth = True
    attr = mesh.attributes.new(HEIGHT_ATTRIBUTE, "FLOAT", "POINT")
    attr.data.foreach_set("value", height.ravel().tolist())
    obj = bpy.data.objects.new("NearFlat", mesh)
    bpy.context.scene.collection.objects.link(obj)
    mesh.materials.append(material)


def build_far_plane(size_m: float, hole_m: float) -> bpy.types.Object:
    """中央に穴の開いた遠景の平面。穴には起伏のある近景メッシュがはまる。"""
    h, o = size_m / 2, hole_m / 2
    verts = [(-h, -h, 0), (h, -h, 0), (h, h, 0), (-h, h, 0), (-o, -o, 0), (o, -o, 0), (o, o, 0), (-o, o, 0)]
    faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh = bpy.data.meshes.new("TidalFlat")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    obj = bpy.data.objects.new("TidalFlat", mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def build_ground(shot: Shot, base: Path) -> None:
    # 近景メッシュの外周は高さ 0 に収束するので、穴の縁は継ぎ目なくつながる
    ground = build_far_plane(GROUND_SIZE_M, NEAR_GROUND_SIZE_M * (NEAR_GROUND_FADE_END_M / (NEAR_GROUND_SIZE_M / 2)))
    material = bpy.data.materials.new("WetSand")
    material.use_nodes = True
    nodes, links = material.node_tree.nodes, material.node_tree.links
    nodes.clear()

    coord = nodes.new("ShaderNodeTexCoord")
    mapping = nodes.new("ShaderNodeMapping")
    scale = 1.0 / GROUND_TEXTURE_TILE_M
    mapping.inputs["Scale"].default_value = (scale, scale, scale)
    links.new(coord.outputs["Object"], mapping.inputs["Vector"])

    diff_a, rough_a, nor_a = _sand_layer(nodes, links, base, "damp_beach_sand_02", mapping.outputs["Vector"])
    diff_b, rough_b, nor_b = _sand_layer(nodes, links, base, "damp_beach_sand", mapping.outputs["Vector"])

    # 大きなノイズで二組を混ぜてタイル感を消す
    blend_noise = nodes.new("ShaderNodeTexNoise")
    blend_noise.inputs["Scale"].default_value = 0.05
    blend_noise.inputs["Detail"].default_value = 3.0
    links.new(coord.outputs["Object"], blend_noise.inputs["Vector"])

    def mix(a, b, fac, data_type="RGBA"):
        node = nodes.new("ShaderNodeMix")
        node.data_type = data_type
        links.new(fac, node.inputs["Factor"])
        # ShaderNodeMix のソケット: float は入力 2/3・出力 0、color は入力 6/7・出力 2
        links.new(a, node.inputs[6] if data_type == "RGBA" else node.inputs[2])
        links.new(b, node.inputs[7] if data_type == "RGBA" else node.inputs[3])
        return node.outputs[2] if data_type == "RGBA" else node.outputs[0]

    diff = mix(diff_a, diff_b, blend_noise.outputs["Fac"])
    rough = mix(rough_a, rough_b, blend_noise.outputs["Fac"])
    normal_color = mix(nor_a, nor_b, blend_noise.outputs["Fac"])

    # 浅い水たまり: 高さ属性が低い所。粗さを鏡面近くまで下げ、法線を平らに戻す
    height_attr = nodes.new("ShaderNodeAttribute")
    height_attr.attribute_name = HEIGHT_ATTRIBUTE
    puddle_ramp = nodes.new("ShaderNodeMapRange")
    puddle_ramp.inputs["From Min"].default_value = PUDDLE_LEVEL_M + PUDDLE_FEATHER_M
    puddle_ramp.inputs["From Max"].default_value = PUDDLE_LEVEL_M - PUDDLE_FEATHER_M
    links.new(height_attr.outputs["Fac"], puddle_ramp.inputs["Value"])
    puddle = puddle_ramp.outputs["Result"]

    # 低い所ほど濡れて暗い
    wet_ramp = nodes.new("ShaderNodeMapRange")
    wet_ramp.inputs["From Min"].default_value = -0.08
    wet_ramp.inputs["From Max"].default_value = 0.08
    wet_ramp.inputs["To Min"].default_value = 0.55
    wet_ramp.inputs["To Max"].default_value = 1.15
    links.new(height_attr.outputs["Fac"], wet_ramp.inputs["Value"])

    rough_scaled = nodes.new("ShaderNodeMath")
    rough_scaled.operation = "MULTIPLY"
    rough_scaled.inputs[1].default_value = SAND_ROUGHNESS_SCALE
    links.new(rough, rough_scaled.inputs[0])
    puddle_rough = nodes.new("ShaderNodeValue")
    puddle_rough.outputs[0].default_value = PUDDLE_ROUGHNESS
    final_rough = mix(rough_scaled.outputs[0], puddle_rough.outputs[0], puddle, "FLOAT")

    flat_normal = nodes.new("ShaderNodeRGB")
    flat_normal.outputs[0].default_value = (0.5, 0.5, 1.0, 1.0)
    final_normal_color = mix(normal_color, flat_normal.outputs[0], puddle)
    normal_map = nodes.new("ShaderNodeNormalMap")
    normal_map.inputs["Strength"].default_value = 1.0
    links.new(final_normal_color, normal_map.inputs["Color"])

    darken = nodes.new("ShaderNodeMix")
    darken.data_type = "RGBA"
    darken.blend_type = "MULTIPLY"
    darken.inputs["Factor"].default_value = 1.0
    links.new(diff, darken.inputs[6])
    darken.inputs[7].default_value = (0.38, 0.40, 0.42, 1.0)  # 濡れた泥は暗く、わずかに冷たい

    wet_tone = nodes.new("ShaderNodeMix")
    wet_tone.data_type = "RGBA"
    wet_tone.blend_type = "MULTIPLY"
    wet_tone.inputs["Factor"].default_value = 1.0
    links.new(darken.outputs[2], wet_tone.inputs[6])
    links.new(wet_ramp.outputs["Result"], wet_tone.inputs[7])
    # 水たまりの底は暗く見える。拡散が消えて鏡面だけが残るので、空が明るく映る
    puddle_dark = nodes.new("ShaderNodeValue")
    puddle_dark.outputs[0].default_value = PUDDLE_DARKEN
    puddle_dark_fac = nodes.new("ShaderNodeMapRange")
    puddle_dark_fac.inputs["To Min"].default_value = 1.0
    puddle_dark_fac.inputs["To Max"].default_value = PUDDLE_DARKEN
    links.new(puddle, puddle_dark_fac.inputs["Value"])
    base_final = nodes.new("ShaderNodeMix")
    base_final.data_type = "RGBA"
    base_final.blend_type = "MULTIPLY"
    base_final.inputs["Factor"].default_value = 1.0
    links.new(wet_tone.outputs[2], base_final.inputs[6])
    links.new(puddle_dark_fac.outputs["Result"], base_final.inputs[7])

    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["IOR"].default_value = WATER_IOR
    links.new(base_final.outputs[2], bsdf.inputs["Base Color"])
    links.new(final_rough, bsdf.inputs["Roughness"])
    links.new(normal_map.outputs["Normal"], bsdf.inputs["Normal"])
    output = nodes.new("ShaderNodeOutputMaterial")
    links.new(bsdf.outputs["BSDF"], output.inputs["Surface"])
    ground.data.materials.append(material)
    build_near_ground(material)


# ----------------------------------------------------------------- 人物
def append_rig(shot: Shot, base: Path) -> bpy.types.Object:
    blend_path = base / shot.subject.model
    if not blend_path.exists():
        raise FileNotFoundError(f"subject model not found: {blend_path}")
    with bpy.data.libraries.load(str(blend_path), link=False) as (src, dst):
        if RIG_COLLECTION not in src.collections:
            raise RuntimeError(f"{RIG_COLLECTION} not in {blend_path}; found {src.collections}")
        dst.collections = [RIG_COLLECTION]
    collection = dst.collections[0]
    bpy.context.scene.collection.children.link(collection)
    for obj in collection.all_objects:
        if obj.name.startswith("WGT-"):
            obj.hide_render = True
    rig = bpy.data.objects[RIG_OBJECT]
    rig.location = Vector(shot.subject.position)
    rig.scale = (shot.subject.scale,) * 3
    return rig


def animate_turn(shot: Shot, rig: bpy.types.Object) -> None:
    """身体はオブジェクトの Z 回転、頭と首はボーンで先行させる。毎フレーム焼き込む。"""
    facing = math.radians(shot.subject.facing_deg + (180.0 if RIG_FORWARD_IS_MINUS_Y else 0.0))
    turn = shot.subject.turn
    head = rig.pose.bones[HEAD_BONE]
    neck = rig.pose.bones[NECK_BONE]
    for bone in (head, neck):
        bone.rotation_mode = "XYZ"
    for frame in range(1, shot.frame_count + 1):
        t_s = (frame - 1) / shot.fps
        body_angle, head_lead = 0.0, 0.0
        if turn is not None:
            duration = turn.end_s - turn.start_s
            body_t = smoothstep((t_s - turn.start_s) / duration)
            head_t = smoothstep((t_s - turn.start_s + HEAD_LEAD_S) / duration)
            body_angle = math.radians(turn.angle_deg) * body_t
            head_lead = math.radians(turn.angle_deg) * (head_t - body_t) * HEAD_LEAD_FRACTION
        rig.rotation_euler = (0.0, 0.0, facing + body_angle)
        rig.keyframe_insert("rotation_euler", frame=frame)
        # 頭の骨は Y 軸が骨の長さ方向（上向き）なので、見回す回転は局所 Y
        head.rotation_euler = (0.0, head_lead * 0.65, 0.0)
        neck.rotation_euler = (0.0, head_lead * 0.35, 0.0)
        head.keyframe_insert("rotation_euler", frame=frame)
        neck.keyframe_insert("rotation_euler", frame=frame)


def _hand_height(rig, side: str) -> float:
    bpy.context.view_layer.update()
    return (rig.matrix_world @ rig.pose.bones[f"FK-Hand.{side}"].head).z


def pose_arms_down(rig: bpy.types.Object) -> dict:
    """T ポーズを立ち姿にする。上腕を回す軸は手の高さが最も下がるものを試して選ぶ。"""
    props = rig.pose.bones[IKFK_BONE]
    props["ik_arm_left"] = 0.0
    props["ik_arm_right"] = 0.0
    chosen = {}
    for side in ("L", "R"):
        upper = rig.pose.bones[f"FK-Upperarm.{side}"]
        fore = rig.pose.bones[f"FK-Forearm.{side}"]
        upper.rotation_mode = fore.rotation_mode = "XYZ"
        best = None
        for axis in range(3):
            for sign in (1.0, -1.0):
                rotation = [0.0, 0.0, 0.0]
                rotation[axis] = sign * math.radians(ARM_DOWN_DEG)
                upper.rotation_euler = rotation
                height = _hand_height(rig, side)
                if best is None or height < best[0]:
                    best = (height, axis, sign)
        _, axis, sign = best
        rotation = [0.0, 0.0, 0.0]
        rotation[axis] = sign * math.radians(ARM_DOWN_DEG)
        upper.rotation_euler = rotation
        bend = [0.0, 0.0, 0.0]
        bend[axis] = sign * math.radians(FOREARM_BEND_DEG)
        fore.rotation_euler = bend
        for bone in (upper, fore):
            bone.keyframe_insert("rotation_euler", frame=1)
        chosen[side] = {"axis": "XYZ"[axis], "sign": sign, "hand_z": round(_hand_height(rig, side), 3)}
    return chosen


def subject_direction_report(rig: bpy.types.Object, frame: int) -> dict:
    """検証用: 指定フレームで鼻が向く方向（世界座標）を返す。"""
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    head = rig.matrix_world @ rig.pose.bones[HEAD_BONE].head
    nose = rig.matrix_world @ rig.pose.bones["CTR-Nose_Bottom"].head
    direction = (nose - head).normalized()
    return {"frame": frame, "nose_dir": [round(v, 3) for v in direction]}


# ----------------------------------------------------------------- 小道具（奥行きの層）
def _wood_material():
    material = bpy.data.materials.new("WeatheredWood")
    material.use_nodes = True
    bsdf = material.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (0.08, 0.07, 0.06, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.85
    return material


def build_props(shot: Shot) -> None:
    """JSON の props: 杭の列（中景）と砂州（遠景）。引きの画に三層の奥行きを作る。"""
    wood = _wood_material()
    for prop in shot.atmosphere.get("props", []):
        if prop["type"] == "stakes":
            start, end = Vector(prop["start"]), Vector(prop["end"])
            for i in range(int(prop["count"])):
                t = i / max(1, prop["count"] - 1)
                pos = lerp(start, end, t)
                bpy.ops.mesh.primitive_cylinder_add(
                    radius=STAKE_RADIUS_M, depth=STAKE_HEIGHT_M,
                    location=(pos.x, pos.y, STAKE_HEIGHT_M / 2 - 0.1 * (i % 3)),
                )
                stake = bpy.context.active_object
                stake.rotation_euler = (math.radians(3.0 * ((i * 7) % 5 - 2)), math.radians(2.0 * ((i * 3) % 3 - 1)), 0)
                stake.data.materials.append(wood)
        elif prop["type"] == "sandbar":
            bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=16, location=(*prop["center"], -SANDBAR_HEIGHT_M * 0.4))
            bar = bpy.context.active_object
            bar.scale = (prop["length_m"] / 2, prop["width_m"] / 2, SANDBAR_HEIGHT_M)
            bar.data.materials.append(bpy.data.materials["WetSand"])
            bpy.ops.object.shade_smooth()


# ----------------------------------------------------------------- カメラ
def handheld_offset(t_s: float, amplitude: float, frequency_hz: float, seed_phase: float) -> float:
    total = 0.0
    for harmonic, weight in HANDHELD_HARMONICS:
        total += weight * math.sin(2.0 * math.pi * frequency_hz * harmonic * t_s + seed_phase * harmonic)
    return amplitude * total / sum(w for _, w in HANDHELD_HARMONICS)


def build_camera(shot: Shot, rig: bpy.types.Object) -> bpy.types.Object:
    spec = shot.camera
    sensor = SENSORS[spec.sensor]
    cam_data = bpy.data.cameras.new("PhysicalCamera")
    cam_data.sensor_fit = "HORIZONTAL"
    cam_data.sensor_width = sensor.width_mm
    cam_data.sensor_height = sensor.height_mm
    cam_data.lens = spec.focal_mm
    cam_data.clip_end = 20000.0
    cam_data.dof.use_dof = True
    cam_data.dof.aperture_fstop = spec.f_number
    cam_data.dof.aperture_blades = 8
    cam_data.dof.focus_object = rig
    cam_data.dof.focus_subtarget = HEAD_BONE

    camera = bpy.data.objects.new("Camera", cam_data)
    bpy.context.scene.collection.objects.link(camera)
    bpy.context.scene.camera = camera
    target = bpy.data.objects.new("LookTarget", None)
    bpy.context.scene.collection.objects.link(target)
    track = camera.constraints.new("TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    start_pos, end_pos = Vector(spec.start.position), Vector(spec.end.position)
    start_look, end_look = Vector(spec.start.look_at), Vector(spec.end.look_at)
    hh = spec.handheld
    for frame in range(1, shot.frame_count + 1):
        t = (frame - 1) / max(1, shot.frame_count - 1)
        t_s = (frame - 1) / shot.fps
        eased = 0.8 * t + 0.2 * smoothstep(t)
        jitter = Vector((
            handheld_offset(t_s, hh.amplitude_m, hh.frequency_hz, 0.0),
            0.0,
            handheld_offset(t_s, hh.amplitude_m, hh.frequency_hz, 2.1),
        ))
        camera.location = lerp(start_pos, end_pos, eased) + jitter
        camera.keyframe_insert("location", frame=frame)
        look_jitter = Vector((
            handheld_offset(t_s, math.tan(math.radians(hh.amplitude_deg)) * 10.0, hh.frequency_hz, 4.2),
            0.0,
            handheld_offset(t_s, math.tan(math.radians(hh.amplitude_deg)) * 10.0, hh.frequency_hz, 1.3),
        ))
        target.location = lerp(start_look, end_look, eased) + look_jitter
        target.keyframe_insert("location", frame=frame)
    return camera


# ----------------------------------------------------------------- 組み立て
def build(shot: Shot, base: Path, out_dir: Path, samples: int | None) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.world = bpy.data.worlds.new("placeholder")
    gpus = configure_gpu()
    build_world(shot, base)
    configure_render(shot, out_dir, samples)
    build_ground(shot, base)
    build_props(shot)
    rig = append_rig(shot, base)
    if shot.subject.motion is not None:
        import blender_hair
        import blender_mocap
        arms = {"motion": blender_mocap.apply_motion(shot, rig, base)}
        arms["hair"] = blender_hair.apply_follow_through(rig, shot.frame_count, shot.fps)
    else:
        arms = pose_arms_down(rig)
        animate_turn(shot, rig)
    build_camera(shot, rig)
    out_dir.mkdir(parents=True, exist_ok=True)
    report = {
        "gpus": gpus,
        "frames": shot.frame_count,
        "resolution": list(shot.resolution),
        "samples": scene.cycles.samples,
        "arms": arms,
        "first": subject_direction_report(rig, 1),
        "last": subject_direction_report(rig, shot.frame_count),
    }
    bpy.ops.wm.save_as_mainfile(filepath=str(out_dir / "scene.blend"))
    return report


def diagnostics() -> dict:
    """素材が本当に読めているかを数値で返す。画を見る前にここを疑う。"""
    images = {img.name: {"size": list(img.size), "has_data": img.has_data} for img in bpy.data.images}
    meshes = {o.name: len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH" and not o.name.startswith(("WGT", "GEO", "Cylinder"))}
    invalid_links = {
        m.name: [f"{l.from_node.name}->{l.to_node.name}" for l in m.node_tree.links if not l.is_valid]
        for m in bpy.data.materials if m.node_tree
    }
    invalid_links = {k: v for k, v in invalid_links.items() if v}
    if invalid_links:
        raise RuntimeError(f"invalid shader links: {invalid_links}")
    return {"images_missing": [n for n, i in images.items() if not i["has_data"]], "meshes": meshes}


def main() -> None:
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("shot_json", type=Path)
    parser.add_argument("out_dir", type=Path)
    parser.add_argument("--frame", type=int, help="このフレームだけ描画する")
    parser.add_argument("--render", action="store_true", help="全フレームを描画する")
    parser.add_argument("--samples", type=int)
    parser.add_argument("--scale", type=int, default=100, help="解像度のパーセント（試写用）")
    ns = parser.parse_args(argv)

    shot = load_shot(ns.shot_json)
    base = ns.shot_json.resolve().parent.parent  # <project>/shots/x.json → <project>
    report = build(shot, base, ns.out_dir.resolve(), ns.samples)
    bpy.context.scene.render.resolution_percentage = ns.scale
    report["diagnostics"] = diagnostics()
    print("BUILD " + repr(report))
    if ns.frame is not None:
        bpy.context.scene.frame_set(ns.frame)
        bpy.context.scene.render.filepath = str(ns.out_dir.resolve() / "frames" / f"{ns.frame:04d}")
        bpy.ops.render.render(write_still=True)
    elif ns.render:
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()
