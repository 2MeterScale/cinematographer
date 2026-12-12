"""Drive the Rain (CloudRig) rig from a CMU BVH clip. Runs inside Blender (imported by blender_build.py).

Pass 1 samples the imported BVH skeleton (world rotations, hips position) at each shot frame's clip time.
Pass 2 writes the pose onto Rain's FK controls, parents first, as keyframes. Rest poses differ (CMU legs splay
20 deg, Rain's arms sweep back 27 deg), so every bone first gets the minimal rotation that aligns Rain's rest
direction with the source's rest direction; after that the source's world rotation is copied exactly.
Outside the clip window the pose is held with a small sway and breath (a moving hold, never frozen).
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "cinematographer-camera" / "scripts"))
from retarget_math import CMU_TO_RAIN, align_rotation, clip_frame_for_time  # noqa: E402
try:
    from shot_spec import MotionSpec, Shot  # noqa: E402
except ImportError as exc:
    raise SystemExit(
        f"{exc}: install cinematographer-camera in the same skills/ folder as cinematographer-acting"
    ) from exc

IKFK_BONE = "Properties_IKFK"
IKFK_OFF = ("ik_spine", "ik_arm_left", "ik_arm_right", "ik_leg_left", "ik_leg_right")
HIPS_BONE = "MSTR-Hips"
CHEST_BONE = "FK-Chest"
FOOT_BONES = ("DEF-Toe.L", "DEF-Toe.R", "DEF-Foot.L", "DEF-Foot.R")
NOSE_BONE, HEAD_BONE = "CTR-Nose_Bottom", "FK-Head"
BVH_FPS = 120.0
SWAY_HZ = (0.23, 0.17)
BREATH_HZ = 0.27
CAMERA_DIR_RIG_LOCAL = Vector((0.0, -1.0, 0.0))  # the camera sits on -Y


def import_clip(path: Path, scene: bpy.types.Scene) -> bpy.types.Object:
    before = set(bpy.data.objects)
    fps = scene.render.fps
    bpy.ops.import_anim.bvh(filepath=str(path), global_scale=1.0, rotate_mode="NATIVE",
                            update_scene_fps=False, use_fps_scale=False, frame_start=1)
    scene.render.fps = fps
    arm = next(o for o in set(bpy.data.objects) - before if o.type == "ARMATURE")
    arm.hide_render = True  # hide_viewport would stop depsgraph evaluation in background mode
    return arm


def _bone_dir_world(obj: bpy.types.Object, name: str) -> Vector:
    bone = obj.data.bones[name]
    return (obj.matrix_world.to_3x3() @ (bone.tail_local - bone.head_local)).normalized()


def _rest_world_rot(obj: bpy.types.Object, name: str) -> Matrix:
    return (obj.matrix_world @ obj.data.bones[name].matrix_local).to_3x3()


def _align_matrix(from_dir: Vector, to_dir: Vector) -> Matrix:
    w, x, y, z = align_rotation(np.array(from_dir), np.array(to_dir))
    return Quaternion((w, x, y, z)).to_matrix()


def clip_time_for_frame(frame: int, shot: Shot, motion: MotionSpec) -> float:
    shot_t = (frame - 1) / shot.fps
    clip_f = clip_frame_for_time(shot_t, motion.clip_in_s - motion.shot_start_s * motion.speed, BVH_FPS, motion.speed)
    clip_t = clip_f / BVH_FPS
    return min(max(clip_t, motion.clip_in_s), motion.clip_out_s)


def sample_source(src: bpy.types.Object, shot: Shot, motion: MotionSpec, bone_map: dict[str, str]) -> list[dict]:
    """Pass 1: world rotation per mapped source bone and the hips position, per shot frame."""
    scene = bpy.context.scene
    samples = []
    for frame in range(1, shot.frame_count + 1):
        clip_frame = 1.0 + clip_time_for_frame(frame, shot, motion) * BVH_FPS
        scene.frame_set(int(clip_frame), subframe=clip_frame - int(clip_frame))
        bpy.context.view_layer.update()
        rots = {s: (src.matrix_world @ src.pose.bones[s].matrix).to_3x3() for s in bone_map.values()}
        hips = src.matrix_world @ src.pose.bones[bone_map[HIPS_BONE]].head
        samples.append({"frame": frame, "rots": rots, "hips": hips.copy()})
    return samples


def _parents_first(src: bpy.types.Object, bone_map: dict[str, str]) -> list[str]:
    """Order target bones by the SOURCE hierarchy depth. Rain's FK controls hang off helper bones (hinges,
    parents with constraints) that follow the hips, so sorting by Rain's own depth would write thighs
    before the hips they depend on."""
    return sorted(bone_map, key=lambda t: len(src.data.bones[bone_map[t]].parent_recursive))


ALIGN_MAX_DEG = 45.0


def _rest_align(rig: bpy.types.Object, src: bpy.types.Object, target: str, source: str) -> Matrix:
    """Minimal rotation taking the target's rest direction onto the source's, but only when the two rest
    directions roughly agree (limbs, spine). For bones whose direction convention differs (hips point up on
    Rain and toward a child on the BVH, feet point down vs forward) the minimal rotation picks an arbitrary
    twist, so those copy the source's rotation change onto their own rest unchanged."""
    t_dir, s_dir = _bone_dir_world(rig, target), _bone_dir_world(src, source)
    if math.degrees(t_dir.angle(s_dir)) > ALIGN_MAX_DEG:
        return Matrix.Identity(3)
    return _align_matrix(t_dir, s_dir)


def _set_fk(rig: bpy.types.Object) -> None:
    props = rig.pose.bones[IKFK_BONE]
    for key in IKFK_OFF:
        props[key] = 0.0
        props.keyframe_insert(f'["{key}"]', frame=1)


def _hold_offsets(frame: int, shot: Shot, motion: MotionSpec) -> tuple[Vector, float]:
    t = (frame - 1) / shot.fps
    sway = Vector((math.sin(2 * math.pi * SWAY_HZ[0] * t), 0.6 * math.sin(2 * math.pi * SWAY_HZ[1] * t + 1.0), 0.0))
    breath = motion.hold_breath_deg * math.sin(2 * math.pi * BREATH_HZ * t)
    return sway * motion.hold_sway_m, breath


def write_pose(rig: bpy.types.Object, src: bpy.types.Object, samples: list[dict], shot: Shot, motion: MotionSpec,
               bone_map: dict[str, str]) -> dict:
    """Pass 2: keyframe Rain's FK controls from the samples."""
    scene = bpy.context.scene
    order = _parents_first(src, bone_map)
    align = {t: _rest_align(rig, src, t, s) for t, s in bone_map.items()}
    t_rest = {t: _rest_world_rot(rig, t) for t in bone_map}
    s_rest_inv = {s: _rest_world_rot(src, s).inverted() for s in bone_map.values()}
    # The BVH root has no rest offset (head_local is the origin), so the standing pose at clip-in is the reference.
    s_hips_rest = samples[0]["hips"]
    t_hips_rest = rig.matrix_world @ rig.data.bones[HIPS_BONE].head_local
    if s_hips_rest.z <= 0:
        raise RuntimeError(f"source hips at clip-in is at z={s_hips_rest.z:.3f}; expected a standing pose")
    ratio = t_hips_rest.z / s_hips_rest.z
    rig_inv = rig.matrix_world.inverted()
    _set_fk(rig)
    for target in order:  # no rig driver reads these bones' Euler angles (checked on Rain v3.3); quaternions never wrap
        rig.pose.bones[target].rotation_mode = "QUATERNION"
    # Frame 1 is written twice: the first pass lands before the IK->FK switch has propagated through the drivers.
    for sample in list(samples) + [samples[0]]:
        frame = sample["frame"]
        scene.frame_set(frame)
        sway, breath = _hold_offsets(frame, shot, motion)
        for target in order:
            source = bone_map[target]
            rot_w = sample["rots"][source] @ s_rest_inv[source] @ align[target] @ t_rest[target]
            if target == CHEST_BONE:
                rot_w = rot_w @ Matrix.Rotation(math.radians(breath), 3, "X")
            if target == HEAD_BONE and motion.head_pitch_deg:
                rot_w = rot_w @ Matrix.Rotation(math.radians(-motion.head_pitch_deg), 3, "X")
            pb = rig.pose.bones[target]
            if target == HIPS_BONE:
                pos_w = t_hips_rest + (sample["hips"] - s_hips_rest) * ratio + sway
            else:
                pos_w = rig.matrix_world @ pb.matrix.translation
            pb.matrix = rig_inv @ Matrix.LocRotScale(pos_w, rot_w, None)
            bpy.context.view_layer.update()
            if target != HIPS_BONE:
                pb.location = (0.0, 0.0, 0.0)
            else:
                pb.keyframe_insert("location", frame=frame)
            pb.keyframe_insert("rotation_quaternion", frame=frame)
    aligned = [t for t, m in align.items() if m != Matrix.Identity(3)]
    return {"bones": len(order), "hips_scale": round(ratio, 4), "aligned": aligned,
            "identity_align": [t for t in align if t not in aligned]}


def _nose_dir_local(rig: bpy.types.Object, frame: int) -> Vector:
    bpy.context.scene.frame_set(frame)
    bpy.context.view_layer.update()
    head = rig.pose.bones[HEAD_BONE].head
    nose = rig.pose.bones[NOSE_BONE].head
    d = nose - head
    d.z = 0.0
    return d.normalized()


def face_camera_at_end(rig: bpy.types.Object, shot: Shot) -> float:
    """Yaw the rig object so the nose points at the camera (-Y) on the last frame."""
    d = _nose_dir_local(rig, shot.frame_count)
    current = math.atan2(d.y, d.x)
    wanted = math.atan2(CAMERA_DIR_RIG_LOCAL.y, CAMERA_DIR_RIG_LOCAL.x)
    yaw = wanted - current
    rig.rotation_euler = (0.0, 0.0, yaw)
    bpy.context.view_layer.update()
    return math.degrees(yaw)


def fit_to_ground(rig: bpy.types.Object, shot: Shot, sink_m: float) -> float:
    """Lower/raise the rig so the lowest foot point over the shot sits sink_m below z=0."""
    lowest = math.inf
    for frame in range(1, shot.frame_count + 1, 2):
        bpy.context.scene.frame_set(frame)
        bpy.context.view_layer.update()
        for name in FOOT_BONES:
            pb = rig.pose.bones[name]
            lowest = min(lowest, (rig.matrix_world @ pb.tail).z, (rig.matrix_world @ pb.head).z)
    offset = -sink_m - lowest
    rig.location.z += offset
    bpy.context.view_layer.update()
    return round(offset, 4)


FACE_PROPS_BONE, EYE_TARGET_BONE, EYE_PARENT_PROP = "Properties_Face", "TGT-Eyes", "eye_target_parents"


def parent_eye_target_to_head(rig: bpy.types.Object) -> str:
    """Rain's eye target defaults to a root-level parent, so once the body turns the eyes roll toward where
    the front used to be (the render shows only the whites). Pick the Armature-constraint slot whose
    target bone is the head so the gaze travels with it."""
    tgt = rig.pose.bones[EYE_TARGET_BONE]
    armature = next(c for c in tgt.constraints if c.type == "ARMATURE")
    for index, target in enumerate(armature.targets):
        if "head" in (target.subtarget or "").lower():
            rig.pose.bones[FACE_PROPS_BONE][EYE_PARENT_PROP] = index
            return target.subtarget
    raise RuntimeError(f"no head slot on {EYE_TARGET_BONE}: {[t.subtarget for t in armature.targets]}")


def apply_motion(shot: Shot, rig: bpy.types.Object, base: Path) -> dict:
    motion = shot.subject.motion
    if motion is None:
        raise ValueError("shot has no subject.motion")
    bvh = base / motion.bvh
    if not bvh.exists():
        raise FileNotFoundError(f"mocap clip not found: {bvh}")
    src = import_clip(bvh, bpy.context.scene)
    missing = [s for s in CMU_TO_RAIN.values() if s not in src.pose.bones]
    if missing:
        raise RuntimeError(f"source skeleton lacks bones {missing}")
    samples = sample_source(src, shot, motion, CMU_TO_RAIN)
    report = write_pose(rig, src, samples, shot, motion, CMU_TO_RAIN)
    report["eye_target_parent"] = parent_eye_target_to_head(rig)
    hips_track = [round((s["hips"].z - samples[0]["hips"].z) * report["hips_scale"], 3) for s in samples[::24]]
    report["hips_dz_per_s"] = hips_track
    bpy.data.objects.remove(src, do_unlink=True)
    report["yaw_deg"] = round(face_camera_at_end(rig, shot), 1) if motion.face_camera_at_end else 0.0
    report["ground_offset_m"] = fit_to_ground(rig, shot, motion.ground_sink_m)
    report["clip_window_frames"] = [
        next((f for f in range(1, shot.frame_count + 1) if clip_time_for_frame(f, shot, motion) > motion.clip_in_s), None),
        next((f for f in range(1, shot.frame_count + 1) if clip_time_for_frame(f, shot, motion) >= motion.clip_out_s), None),
    ]
    return report
