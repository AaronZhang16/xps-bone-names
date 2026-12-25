"""Exercise the Blender operators against the working tree or a ZIP after --."""

from __future__ import annotations

import sys
from importlib import import_module
from pathlib import Path

import bpy
from bpy.types import Object
from mathutils import Vector


def _weights(mesh: Object) -> list[list[tuple[int, float]]]:
    return [[(group.group, group.weight) for group in vertex.groups] for vertex in mesh.data.vertices]


def _positions(mesh: Object) -> list[Vector]:
    bpy.context.view_layer.update()
    evaluated = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    return [vertex.co.copy() for vertex in evaluated.data.vertices]


def _check_export(source: Object, cloth: Object, prefix: str) -> tuple[Object, Object]:
    assert bpy.ops.xpn.build() == {"FINISHED"}
    rig = bpy.context.active_object
    mesh = next(obj for obj in bpy.context.selected_objects if obj.type == "MESH")
    assert rig.data != source.data and mesh.data != cloth.data
    assert mesh.data.shape_keys and mesh.data.shape_keys != cloth.data.shape_keys
    assert mesh.modifiers[0].object == rig
    assert _weights(mesh) == _weights(cloth)
    assert max(abs(value) for row in (mesh.matrix_world - cloth.matrix_world) for value in row) < 1e-5
    bones = rig.data.bones
    assert bones["arm left elbow"].parent.name == "arm left shoulder 2"
    assert bones[f"{prefix} left front 1b"].parent.name == f"{prefix} left front 1a"
    assert "左腕" in source.data.bones
    zones = (
        "center front",
        "left front",
        "left side",
        "left back",
        "center back",
        "right back",
        "right side",
        "right front",
    )
    for chain, zone in enumerate(zones):
        for segment, letter in enumerate("abc"):
            original = cloth.vertex_groups[f"q{chain:02d}_{segment}"]
            name = f"{prefix} {zone} 1{letter}"
            assert mesh.vertex_groups[original.index].name == name and name in bones
    return rig, mesh


def _check_deformation(rig: Object, mesh: Object) -> None:
    before = _positions(mesh)
    root = rig.pose.bones["skirt left front 1a"]
    root.rotation_mode = "XYZ"
    root.rotation_euler[0] = 0.36
    after = _positions(mesh)
    for side in ("left", "right"):
        group = mesh.vertex_groups[f"skirt {side} front 1c"]
        indices = [v.index for v in mesh.data.vertices if any(g.group == group.index for g in v.groups)]
        shifts = [(after[i] - before[i]).length for i in indices]
        assert shifts
        if side == "left":
            assert min(shifts) > 0.01, "Left hem did not follow its chain"
        else:
            assert max(shifts) < 1e-5, "Left root also moved the right hem"


def _run(rig: Object, skirt: Object) -> None:
    context = bpy.context
    scene = context.scene
    state = context.window_manager.xpn
    assert bpy.ops.xpn.scan() == {"FINISHED"}
    _check_deformation(*_check_export(rig, skirt, "skirt"))
    print("PASS automatic names, copy isolation, weights, hierarchy and one-sided deformation")

    context.window.scene = scene
    context.view_layer.objects.active = rig
    skirt.data.materials[0].name = "etc"
    assert bpy.ops.xpn.scan() == {"FINISHED"}
    rows = {item.src: item for item in state.items}
    assert not rows["q01_0"].dest
    rows["頭"].dest = "test head"
    bpy.ops.object.mode_set(mode="POSE")
    # Blender 5.0 moved selection state from Bone to PoseBone.
    bones = rig.pose.bones if bpy.app.version >= (5, 0, 0) else rig.data.bones
    for bone in bones:
        bone.select = bone.name == "q04_1"
    state.prefix = "tail"
    assert bpy.ops.xpn.cloth() == {"FINISHED"}
    assert [rows[f"q04_{n}"].dest for n in range(3)] == ["tail 1a", "tail 1b", "tail 1c"]
    assert not rows["q03_1"].dest and not rows["q05_1"].dest

    def apply_from_list(name: str, category: str) -> None:
        state.index = next(i for i, item in enumerate(state.items) if item.src == name)
        state.prefix = category
        assert bpy.ops.xpn.cloth(from_list=True) == {"FINISHED"}

    apply_from_list("q01_2", "arm ribbon")
    assert rows["q01_0"].dest == "arm left ribbon 1a"
    assert rows["q04_1"].dest == "tail 1b"
    apply_from_list("q04_0", "keep")
    assert not rows["q04_1"].dest and rows["q04_1"].override == "keep"
    apply_from_list("q01_1", "auto")
    assert not rows["q01_0"].dest and not rows["q01_0"].override
    assert rows["頭"].dest == "test head"
    print("PASS single-bone classification, list override, keep, reset and independent edits")

    for bone in bones:
        bone.select = bone.name.startswith("q")
    state.prefix = "coat"
    assert bpy.ops.xpn.cloth() == {"FINISHED"}
    copy, _ = _check_export(rig, skirt, "coat")
    assert "test head" in copy.data.bones
    print("PASS manual chain selection and edited names")

    context.window.scene = scene
    context.view_layer.objects.active = rig
    assert bpy.ops.xpn.scan() == {"FINISHED"}
    next(row for row in state.items if row.src == "左腕").dest = "arm right shoulder 2"
    scene_count = len(bpy.data.scenes)
    print("Checking collision handling. A duplicate-name error is expected.", flush=True)
    try:
        result = bpy.ops.xpn.build()
    except RuntimeError as error:
        # Blender turns an operator's ERROR report into an exception in Python.
        assert "重复" in str(error), str(error)
    else:
        assert result == {"CANCELLED"}
    assert len(bpy.data.scenes) == scene_count and context.scene == scene
    print("PASS rejected duplicate names without creating a scene")

    assert bpy.ops.xpn.scan() == {"FINISHED"}
    state.index = next(i for i, item in enumerate(state.items) if item.src == "q01_1")
    bpy.ops.object.mode_set(mode="EDIT")
    edit_bones = rig.data.edit_bones
    edit_bones["q01_1"].use_connect = False
    edit_bones["q01_1"].parent = edit_bones["下半身"]
    bpy.ops.object.mode_set(mode="OBJECT")
    print("Checking a stale preview. Two hierarchy errors are expected.", flush=True)
    for operator in (bpy.ops.xpn.cloth, bpy.ops.xpn.build):
        try:
            result = operator()
        except RuntimeError as error:
            assert "层级" in str(error), str(error)
        else:
            assert result == {"CANCELLED"}
    assert len(bpy.data.scenes) == scene_count and context.scene == scene
    print("PASS rejected stale preview after reparenting")


def main() -> None:
    """Load the add-on in memory without installing it or saving preferences."""
    if not __debug__:
        raise RuntimeError("This test requires Python assertions")
    if not bpy.app.background or "--factory-startup" not in sys.argv:
        raise RuntimeError("Run with blender --background --factory-startup")
    directory = Path(__file__).resolve().parent
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    source = Path(args[0]).resolve(strict=True) if args else directory.parent
    sys.path[:0] = [str(source), str(directory)]
    addon = import_module("xps_bone_names")
    assert source in Path(addon.__file__).parents, "Loaded a different installation"
    addon.register()
    try:
        _run(*import_module("fixture").make_fixture())
    finally:
        addon.unregister()


if __name__ == "__main__":
    main()
