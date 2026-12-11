"""Hair, strand and scarf follow-through for the Rain rig (runs inside Blender, after the body animation exists).

Each chain bone, root first: pass A samples where its tail would be if rigidly attached (the current animation,
including the chain bones already processed); the spring in spring_chain.py lets a mass trail that target;
pass B rotates the bone from the rigid direction onto the mass direction and keys it (quaternion).
"""
from __future__ import annotations

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Quaternion

sys.path.insert(0, str(Path(__file__).resolve().parent))
from retarget_math import align_rotation  # noqa: E402
from spring_chain import SpringParams, droop, simulate_point  # noqa: E402

CHAINS: dict[str, list[str]] = {
    "ponytail": ["FK-Hair_Ponytail1", "FK-Hair_Ponytail2", "FK-Hair_Ponytail3", "FK-Hair_Ponytail4"],
    "strand": ["FK-Hair_Strand1", "FK-Hair_Strand2"],
    "scarf": ["FK-Scarf1", "FK-Scarf2", "FK-Scarf3"],
}
PARAMS: dict[str, SpringParams] = {
    "ponytail": SpringParams(stiffness=200.0, damping=11.0, gravity=1.2),
    "strand": SpringParams(stiffness=220.0, damping=12.0, gravity=1.0),
    "scarf": SpringParams(stiffness=120.0, damping=10.0, gravity=2.0),
}
# Rain's hair is modelled sticking out; rotate each segment's rest target toward the ground so it hangs.
DROOP_DEG: dict[str, float] = {"ponytail": 70.0, "strand": 35.0, "scarf": 25.0}


def _world_head_tail(rig: bpy.types.Object, name: str) -> tuple[np.ndarray, np.ndarray]:
    pb = rig.pose.bones[name]
    return np.array(rig.matrix_world @ pb.head), np.array(rig.matrix_world @ pb.tail)


def _sample_rigid(rig: bpy.types.Object, name: str, frames: range, droop_deg: float) -> tuple[np.ndarray, np.ndarray]:
    scene = bpy.context.scene
    heads, tails = [], []
    for frame in frames:
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        head, tail = _world_head_tail(rig, name)
        heads.append(head)
        tails.append(head + droop(tail - head, droop_deg))
    return np.array(heads), np.array(tails)


def _key_bone(rig: bpy.types.Object, name: str, frames: range, masses: np.ndarray) -> float:
    """Rotate the bone toward each frame's mass position and key it. Returns the max deflection in degrees."""
    scene = bpy.context.scene
    pb = rig.pose.bones[name]
    pb.rotation_mode = "QUATERNION"
    rig_inv = rig.matrix_world.inverted()
    max_deg = 0.0
    for frame, mass in zip(frames, masses):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        head, tail = _world_head_tail(rig, name)
        rigid_dir, new_dir = tail - head, mass - head
        w, x, y, z = align_rotation(rigid_dir, new_dir)
        align = Quaternion((w, x, y, z))
        max_deg = max(max_deg, np.degrees(align.angle))
        rot_w = align.to_matrix() @ (rig.matrix_world @ pb.matrix).to_3x3()
        pb.matrix = rig_inv @ Matrix.LocRotScale(head.tolist(), rot_w, None)
        bpy.context.view_layer.update()
        pb.location = (0.0, 0.0, 0.0)
        pb.keyframe_insert("rotation_quaternion", frame=frame)
    return round(float(max_deg), 1)


def apply_follow_through(rig: bpy.types.Object, frame_count: int, fps: int) -> dict:
    frames = range(1, frame_count + 1)
    report: dict[str, dict] = {}
    for chain, bones in CHAINS.items():
        missing = [b for b in bones if b not in rig.pose.bones]
        if missing:
            raise RuntimeError(f"rig lacks {chain} bones {missing}")
        params = PARAMS[chain]
        for name in bones:
            heads, tails = _sample_rigid(rig, name, frames, DROOP_DEG[chain])
            length = float(np.linalg.norm(tails[0] - heads[0]))
            masses = simulate_point(tails, heads, length, 1.0 / fps, params)
            report[name] = {"max_deflection_deg": _key_bone(rig, name, frames, masses)}
    return report
