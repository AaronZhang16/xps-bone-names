"""Select a preview bone in Pose Mode and keep a record of temporary visibility changes."""

from __future__ import annotations

from typing import Any

import bpy
from bpy.types import Context, PoseBone

from xps_bone_names.i18n import tr


def _selection_owner(pose: PoseBone) -> Any:
    # Blender 5.0 moved pose selection from the armature data to the object.
    return pose if hasattr(pose, "select") else pose.bone


def _hide_owner(pose: PoseBone) -> Any:
    return pose if hasattr(pose, "hide") else pose.bone


def _change(state: Any, owner: Any, field: str, value: bool, name: str = "") -> None:
    """Store names rather than references that may become invalid across mode changes."""
    previous = getattr(owner, field)
    if previous != value:
        setattr(owner, field, value)
        entry = state.display_changes.add()
        entry.name = name
        entry.field = field
        entry.previous = previous


def restore_display(state: Any) -> None:
    """Restore only settings changed for the last clicked bone."""
    rig = state.rig
    if rig and rig.type == "ARMATURE":
        arm = rig.data
        for change in reversed(state.display_changes):
            if change.field == "layer":
                arm.layers[int(change.name)] = False
            elif change.field == "show_in_front":
                rig.show_in_front = change.previous
            elif change.field == "hide":
                pose = rig.pose.bones.get(change.name)
                if pose:
                    _hide_owner(pose).hide = change.previous
            else:
                collection = getattr(arm, "collections_all", arm.collections).get(change.name)
                if collection:
                    setattr(collection, change.field, change.previous)
    state.display_changes.clear()


def _reveal_layer(state: Any, context: Context, pose: PoseBone) -> None:
    """Reveal just one containing layer (2.80) or collection path (4.x and later)."""
    arm = state.rig.data
    bone = pose.bone
    if hasattr(arm, "layers"):
        if not any(member and visible for member, visible in zip(bone.layers, arm.layers)):
            index = next((i for i, member in enumerate(bone.layers) if member), None)
            if index is not None:
                arm.layers[index] = True
                change = state.display_changes.add()
                change.name = str(index)
                change.field = "layer"
        return

    if any(getattr(c, "is_visible_effectively", c.is_visible) for c in bone.collections):
        return
    solo = getattr(arm.collections, "is_solo_active", False)
    if bone.collections:
        collection = bone.collections[0]
        if solo:
            _change(state, collection, "is_solo", True, collection.name)
        else:
            while collection:
                _change(state, collection, "is_visible", True, collection.name)
                collection = getattr(collection, "parent", None)
    elif solo and pose not in (context.visible_pose_bones or []):
        # An unassigned bone cannot itself be put into a solo collection.
        for collection in arm.collections_all:
            if collection.is_solo:
                _change(state, collection, "is_solo", False, collection.name)


def focus_bone(state: Any, context: Context, name: str) -> None:
    """Make the original joint active without moving it or editing its rest position."""
    rig = state.rig
    if not rig.pose.bones.get(name):
        raise ValueError(tr("找不到原骨骼，请重新预览", "Source bone not found. Preview the names again"))
    if rig.mode == "OBJECT":
        rig.select_set(True)
        if bpy.ops.object.mode_set(mode="POSE") != {"FINISHED"}:
            raise RuntimeError(tr("无法进入姿态模式", "Could not enter Pose Mode"))
    restore_display(state)
    pose = rig.pose.bones[name]
    _change(state, rig, "show_in_front", True)
    _change(state, _hide_owner(pose), "hide", False, name)
    _reveal_layer(state, context, pose)
    for other in rig.pose.bones:
        owner = _selection_owner(other)
        if owner.select and other != pose:
            owner.select = False
    _selection_owner(pose).select = True
    rig.data.bones.active = pose.bone
    if context.screen:
        for area in context.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()
