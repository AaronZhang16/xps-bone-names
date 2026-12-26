"""Exercise the Blender operators against the working tree or a ZIP after --."""

from __future__ import annotations

import sys
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import Mock, patch

import bpy
from bpy.types import Object
from mathutils import Vector


def _expected(chinese: str, english: str) -> str:
    return english if import_module("xps_bone_names").LANGUAGE == "en" else chinese


def _check_language(state: bpy.types.PropertyGroup) -> None:
    addon = import_module("xps_bone_names")
    assert addon.LANGUAGE in {"zh_CN", "en"}
    assert addon.ui.XPN_OT_Scan.bl_label == _expected("预览骨名", "Preview Bone Names")
    assert addon.ui.XPN_OT_Build.bl_label == _expected("生成导出副本", "Create Export Copy")
    assert addon.ui.XPN_OT_LoadTxt.bl_label == _expected("导入 TXT 到预览", "Load TXT into Preview")
    assert state.bl_rna.properties["output_dir"].name == _expected("模型原目录", "Model Folder")
    assert state.bl_rna.properties["view"].enum_items["UNNAMED"].name == _expected("未命名", "Unnamed")
    rows = {item.src: item for item in state.items}
    assert rows["左腕"].note == _expected("人体别名", "Body bone alias")
    assert rows["q01_0"].note.startswith(_expected("裙摆材质", "Skirt material"))
    print("PASS localized operators, properties, categories and preview notes", addon.LANGUAGE)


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


def _check_view(view: str, count: int, selected: str = "") -> None:
    """Exercise UIList callbacks with real RNA rows and a recording layout in background mode."""
    ui = import_module("xps_bone_names.ui")
    context = bpy.context
    state = context.window_manager.xpn
    assert state.view == view
    listing = SimpleNamespace(bitflag_filter_item=1)
    flags, order = ui.XPN_UL_Items.filter_items(listing, context, state, "items")
    named = view == "NAMED"
    assert not order and sum(flags) == count, (view, sum(flags), count)
    assert flags == [int(bool(row.dest.strip()) == named) for row in state.items]
    if not count:
        assert state.index == -1
        return
    assert 0 <= state.index < len(flags) and flags[state.index]
    item = state.items[state.index]
    if selected:
        assert item.src == selected
    layout = Mock()
    ui.XPN_UL_Items.draw_item(listing, context, layout, state, item, 0, state, "index", state.index)
    icon = "CHECKBOX_HLT" if named else "QUESTION"
    row = layout.split.return_value if named else layout.row.return_value
    button = row.row.return_value.operator
    button.assert_any_call("xpn.focus", text=item.src, icon=icon, translate=False, emboss=False)
    assert button.return_value.index == state.index
    if named:
        button.assert_any_call("xpn.focus", text=item.dest.strip(), translate=False, emboss=False)
    else:
        row.row.return_value.prop.assert_called_once_with(item, "drag_checked", text="")


def _check_focus(rig: Object) -> None:
    """Test the source rig in both groups, including a hidden joint behind a mesh."""
    context = bpy.context
    state = context.window_manager.xpn
    indices = {row.src: i for i, row in enumerate(state.items)}
    arm = rig.data
    joint = rig.pose.bones["q01_2"]
    bone = joint.bone
    owner = joint if hasattr(joint, "hide") else bone
    initial = {b.name: b.matrix_local.copy() for b in arm.bones}
    rig.show_in_front = False
    bone.hide_select = True
    owner.hide = True
    if hasattr(arm, "layers"):
        bone.layers = [i == 31 for i in range(32)]
    else:
        previous = list(bone.collections)
        for collection in previous:
            collection.unassign(bone)
        hidden = arm.collections.new("Hidden")
        hidden.assign(bone)
        hidden.is_visible = False

    state.view = "UNNAMED"
    state.items[indices[joint.name]].checked = True
    assert context.mode == "OBJECT"
    for name in (joint.name, "頭", "頭", joint.name):
        assert bpy.ops.xpn.focus(index=indices[name]) == {"FINISHED"}
        assert context.mode == "POSE" and context.active_object == rig
        assert context.active_pose_bone == rig.pose.bones[name]
        assert context.selected_pose_bones == [rig.pose.bones[name]]
        assert rig.pose.bones[name] in context.visible_pose_bones
        assert state.index == indices[name] and rig.show_in_front
        assert state.items[indices[joint.name]].checked
        assert owner.hide == (name != joint.name)
        assert bone.hide_select
    assert bpy.ops.xpn.restore_display() == {"FINISHED"}
    assert not state.display_changes and not rig.show_in_front and owner.hide
    assert all(b.matrix_local == initial[b.name] for b in arm.bones)
    if hasattr(arm, "layers"):
        assert not arm.layers[31]
        bone.layers = [i == 0 for i in range(32)]
    else:
        assert not hidden.is_visible
        for collection in previous:
            collection.assign(bone)
        arm.collections.remove(hidden)
    owner.hide = False
    bone.hide_select = False
    bpy.ops.object.mode_set(mode="OBJECT")
    assert bpy.ops.xpn.scan() == {"FINISHED"}
    assert not any(row.checked for row in state.items)
    print("PASS original bone focus, repeated clicks, check isolation and temporary visibility restoration")


def _check_drag(state: bpy.types.PropertyGroup) -> None:
    """Drive timer events against real rows. Supply the window coordinates missing in background mode."""
    drag = import_module("xps_bone_names.drag")
    state.view = "UNNAMED"
    indices = [i for i, item in enumerate(state.items) if not item.dest]
    state.items[indices.pop(8)].dest = "already named"
    state.items[indices[9]].segment = ""  # A disabled row must not interrupt scrolling.
    region = SimpleNamespace(as_pointer=lambda: 7, view2d=SimpleNamespace(region_to_view=lambda x, y: (x, y)))
    ctx = SimpleNamespace(
        window=bpy.context.window,
        window_manager=bpy.context.window_manager,
        preferences=SimpleNamespace(system=SimpleNamespace(dpi=72, pixel_size=1)),
        region=region,
    )

    def draw(first: int) -> None:
        drag.begin_list(ctx)
        for index in indices[first : first + 8]:
            drag.record_row(ctx, index)

    def event(y: int, time: float, start: int = -1, value: str = "PRESS") -> set[str]:
        mouse = SimpleNamespace(mouse_x=40, mouse_y=y, type="LEFTMOUSE", value=value)
        with patch.object(drag, "monotonic", return_value=time):
            return drag.XPN_OT_DragTick.invoke(SimpleNamespace(start=start), ctx, mouse)

    try:
        draw(0)
        origin = state.items[indices[2]]
        origin.drag_checked = True
        assert origin.checked
        assert event(300, 0, indices[2]) == {"FINISHED"}
        assert bpy.app.timers.is_registered(drag._drag)
        for i in indices[3:8]:
            state.items[i].drag_checked = True
        event(200, 0.1)
        event(200, 0.2)
        assert not state.items[indices[8]].checked
        event(200, 0.4)
        assert state.index == indices[8] and state.items[indices[8]].checked
        event(200, 0.5)  # No redraw yet.
        assert state.index == indices[8]
        draw(1)
        event(200, 0.6)
        assert state.index == indices[9] and not state.items[indices[9]].checked
        draw(2)
        event(240, 0.7)  # Leaving the edge stops scrolling.
        event(240, 1.0)
        assert state.index == indices[9]
        event(200, 1.1)
        event(200, 1.4)
        assert state.index == indices[10] and state.items[indices[10]].checked
        draw(3)
        assert event(200, 1.5, value="RELEASE") == {"CANCELLED"}
        assert not state.items[indices[11]].checked
        drag.stop()
        draw(0)
        state.items[indices[7]].drag_checked = False
        event(200, 2, indices[7])
        event(200, 2.5)
        assert state.items[indices[8]].checked  # A stationary click alone is not a drag.
        event(190, 2.6)
        event(190, 2.9)
        assert not state.items[indices[8]].checked
        previous = drag._drag
        state.view = "NAMED"
        assert drag._drag is None and not bpy.app.timers.is_registered(previous)
    finally:
        drag.clear()
        assert bpy.ops.xpn.scan() == {"FINISHED"}
    print("PASS simulated edge drag, redraw, pause, release, deselection and filtered rows")


def _check_batch(state: bpy.types.PropertyGroup) -> None:
    """A checked batch uses whole chains, never the active row as a fallback."""
    rows = {item.src: item for item in state.items}
    previous_prefix = state.prefix
    state.prefix = "cape"
    state.view = "UNNAMED"
    assert bpy.ops.xpn.check_all(value=True) == {"FINISHED"}
    assert {name for name, row in rows.items() if row.checked} == {name for name in rows if name.startswith("q")}
    assert bpy.ops.xpn.check_all(value=False) == {"FINISHED"}
    assert not any(row.checked for row in state.items)
    assert bpy.ops.xpn.cloth(from_checked=True) == {"CANCELLED"}
    assert all(not row.dest for name, row in rows.items() if name.startswith("q"))

    rows["q04_1"].checked = True
    rows["q04_1"].dest = "custom ribbon"
    assert not rows["q04_1"].checked
    rows["頭"].dest = "custom head"
    state.view = "UNNAMED"
    rows["q01_0"].checked = True
    state.view = "NAMED"
    assert bpy.ops.xpn.cloth(from_checked=True) == {"CANCELLED"}
    assert not rows["q01_0"].dest

    state.view = "UNNAMED"
    state.index = next(i for i, item in enumerate(state.items) if item.src == "q03_0")
    for name in ("q01_0", "q01_2", "q07_1"):
        rows[name].checked = True
    layout = Mock()
    ui = import_module("xps_bone_names.ui")
    ui.XPN_PT_Names.draw(SimpleNamespace(layout=layout), bpy.context)
    button = layout.box.return_value.operator
    button.assert_called_once_with(
        "xpn.cloth",
        text=_expected("应用到勾选项（3 根 / 2 条链）", "Apply to Checked (3 bones / 2 chains)"),
        icon="CHECKBOX_HLT",
    )
    assert button.return_value.from_checked is True
    assert bpy.ops.xpn.cloth(from_checked=True) == {"FINISHED"}
    assert state.view == "NAMED"
    assert not any(row.checked for row in state.items)
    for chain, side in (("q01", "left"), ("q07", "right")):
        for index, letter in enumerate("abc"):
            assert rows[f"{chain}_{index}"].dest == f"cape {side} front 1{letter}"
    assert not rows["q03_0"].dest
    assert rows["q04_1"].dest == "custom ribbon" and rows["頭"].dest == "custom head"
    assert sum(bool(row.dest) for row in state.items) == 32
    state.prefix = previous_prefix
    assert bpy.ops.xpn.scan() == {"FINISHED"}
    print("PASS batch selection, empty and hidden batches, paired chains and independent edits")


def _check_categories(rig: Object, skirt: Object) -> None:
    """Exercise new category controls, persistence and vertex group names in the export copy."""
    context = bpy.context
    scene = context.scene
    state = context.window_manager.xpn
    rows = {row.src: row for row in state.items}
    codes = state.bl_rna.properties["prefix"].enum_items
    assert codes["wing"].name == _expected("翅膀", "Wing") and codes["custom"].name == _expected("自定义", "Custom")
    state.view = "UNNAMED"
    state.prefix = "wing"
    rows["q01_1"].checked = rows["q07_1"].checked = True
    assert bpy.ops.xpn.cloth(from_checked=True) == {"FINISHED"}
    assert rows["q01_0"].dest == "wing left 1a" and rows["q07_2"].dest == "wing right 1c"
    state.view = "UNNAMED"
    rows["q02_1"].checked = rows["q06_1"].checked = True
    state.prefix = "custom"
    panel = Mock()
    import_module("xps_bone_names.ui").XPN_PT_Names.draw(SimpleNamespace(layout=panel), context)
    panel.box.return_value.prop.assert_any_call(state, "custom_prefix")
    for invalid in ("  ", "keep", "bad:label"):
        state.custom_prefix = invalid
        assert bpy.ops.xpn.cloth(from_checked=True) == {"CANCELLED"}
        assert rows["q02_1"].checked and rows["q06_1"].checked and not rows["q02_1"].dest
    state.custom_prefix = "  Aura   Flare "
    rows["頭"].dest = "AURA  Flare Left 1A"
    assert bpy.ops.xpn.cloth(from_checked=True) == {"CANCELLED"}
    assert rows["頭"].dest == "AURA  Flare Left 1A" and rows["q02_1"].checked and not rows["q02_1"].dest
    rows["頭"].dest = rows["頭"].suggestion
    assert bpy.ops.xpn.cloth(from_checked=True) == {"FINISHED"}
    state.index = next(i for i, item in enumerate(state.items) if item.src == "q04_2")
    state.custom_prefix = "流光"
    assert bpy.ops.xpn.cloth(from_list=True) == {"FINISHED"}
    assert rows["q02_1"].category == "aura flare" and rows["q04_0"].dest == "流光 center 1a"
    assert rows["q06_1"].dest == "aura flare right 1b" and rows["q01_1"].dest == "wing left 1b"
    state.prefix = "auto"
    assert bpy.ops.xpn.cloth(from_list=True) == {"FINISHED"}
    assert not rows["q04_0"].dest and not rows["q04_0"].override
    assert bpy.ops.xpn.build() == {"FINISHED"}
    copy = context.active_object
    mesh = next(obj for obj in context.selected_objects if obj.type == "MESH")
    for name in ("wing left 1a", "wing right 1c", "aura flare left 1c", "aura flare right 1b", "q04_0"):
        assert name in copy.data.bones and name in mesh.vertex_groups
    assert "q01_0" in rig.data.bones and "q01_0" in skirt.vertex_groups and _weights(mesh) == _weights(skirt)
    context.window.scene = scene
    context.view_layer.objects.active = rig
    state.prefix, state.custom_prefix = "skirt", ""
    assert bpy.ops.xpn.scan() == {"FINISHED"}
    print("PASS wings, custom input, rejected values, independent chains, reset and export groups")


def _reject(operator, message: str) -> None:
    try:
        result = operator()
    except RuntimeError as error:
        # Some versions surface operator ERROR reports as Python exceptions.
        assert message in str(error), str(error)
    else:
        assert result == {"CANCELLED"}


def _check_txt(rig: Object, folder: Path) -> None:
    """Exercise complete preview replacement, failures and copy-only renaming."""
    context = bpy.context
    scene = context.scene
    state = context.window_manager.xpn
    names = rig.data.bones.keys()
    before = folder / "bones_before.txt"
    after = folder / "bones_after.txt"
    assert before.read_text(encoding="utf-8").splitlines() == names
    assert len(after.read_text(encoding="utf-8").splitlines()) == len(names)
    state.before_path, state.after_path = str(before), str(after)
    assert bpy.ops.xpn.load_txt() == {"FINISHED"}
    rows = {item.src: item for item in state.items}
    assert [rows[name].dest or name for name in names] == after.read_text(encoding="utf-8").splitlines()
    rows["頭"].dest = "keep this edit"
    original = after.read_bytes()
    state.before_path, state.after_path = str(folder / "old.txt"), str(folder / "new.txt")
    old, new = Path(state.before_path), Path(state.after_path)
    old.write_bytes(before.read_bytes())
    new.write_text("just one name\n", encoding="utf-8")
    _reject(bpy.ops.xpn.load_txt, _expected("数量不一致", "Bone count mismatch"))
    old.write_text("just one bone\n", encoding="utf-8")
    _reject(bpy.ops.xpn.load_txt, _expected("数量不一致", "Bone count mismatch"))
    old.write_bytes(before.read_bytes())
    new.write_text("duplicate\n" * len(names), encoding="utf-8")
    _reject(bpy.ops.xpn.load_txt, _expected("目标名重复", "Duplicate target name"))
    assert rows["頭"].dest == "keep this edit"

    # Both files may be reordered together. Swaps must work regardless of Blender's collection order.
    targets = dict(zip(names, names))
    targets.update({"q01_0": "q02_0", "q02_0": "q01_0", "q03_1": "Ribbon  LEFT 1B"})
    old.write_bytes("\r\n".join(reversed(names)).encode("utf-8-sig"))
    new.write_bytes("\r\n".join(targets[name] for name in reversed(names)).encode("utf-8-sig"))
    assert bpy.ops.xpn.load_txt() == {"FINISHED"}
    _check_view("NAMED", 3)
    assert not rows["頭"].dest and rows["q03_1"].dest == targets["q03_1"]
    state.index = next(i for i, item in enumerate(state.items) if item.src == "q04_1")
    state.prefix = "tail"
    assert bpy.ops.xpn.cloth(from_list=True) == {"FINISHED"}
    for i, letter in enumerate("abc"):
        targets[f"q04_{i}"] = "tail 1" + letter
    rows["頭"].dest = "Manual Head"
    targets["頭"] = "manual head"

    scene_count = len(bpy.data.scenes)
    with patch("xps_bone_names.scene.write_pair", side_effect=PermissionError("test")):
        _reject(bpy.ops.xpn.build, _expected("无法写入 TXT", "Cannot write TXT files"))
    state.output_dir = ""
    _reject(bpy.ops.xpn.build, _expected("请选择模型原目录", "Choose the model folder"))
    # A missing importer path prompts for the model directory in interactive use.
    ui = import_module("xps_bone_names.ui")
    selector = Mock(xpn=state)
    operator = Mock()
    assert ui.XPN_OT_Build.invoke(operator, SimpleNamespace(window_manager=selector), None) == {"RUNNING_MODAL"}
    selector.fileselect_add.assert_called_once_with(operator)
    assert len(bpy.data.scenes) == scene_count and context.scene == scene
    assert bpy.ops.xpn.build(directory=str(folder)) == {"FINISHED"}
    assert state.output_dir == str(folder)
    assert context.active_object.data.bones.keys() == list(targets.values())
    mesh = next(obj for obj in context.selected_objects if obj.type == "MESH")
    assert "Ribbon  LEFT 1B" in mesh.vertex_groups and "q03_1" not in mesh.vertex_groups
    assert rig.data.bones.keys() == names and after.read_bytes() == original
    assert (folder / "bones_001_before.txt").read_bytes() == before.read_bytes()
    latest = folder / "bones_001_after.txt"
    assert latest.read_text(encoding="utf-8").splitlines() == list(targets.values())
    context.window.scene = scene
    context.view_layer.objects.active = rig
    state.prefix = "skirt"
    print("PASS TXT round trip, invalid inputs, swaps, exact case, chain edits and failed write cleanup")


def _run(rig: Object, skirt: Object) -> None:
    with TemporaryDirectory() as directory:
        folder = Path(directory) / "模型 目录"
        folder.mkdir()
        rig.name = "测试骨架 アーマチュア"
        rig["import_folder"] = str(folder)
        try:
            _run_checks(rig, skirt, folder)
        finally:
            del rig["import_folder"]


def _run_checks(rig: Object, skirt: Object, folder: Path) -> None:
    context = bpy.context
    scene = context.scene
    state = context.window_manager.xpn
    assert bpy.ops.xpn.scan() == {"FINISHED"}
    _check_language(state)
    assert state.output_dir and Path(state.output_dir) == folder
    _check_view("NAMED", 49)
    state.view = "UNNAMED"
    _check_view("UNNAMED", 0)
    assert bpy.ops.xpn.cloth(from_list=True) == {"CANCELLED"}
    state.view = "NAMED"
    _check_view("NAMED", 49)
    _check_deformation(*_check_export(rig, skirt, "skirt"))
    print("PASS automatic names, copy isolation, weights, hierarchy and one-sided deformation")

    context.window.scene = scene
    context.view_layer.objects.active = rig
    _check_txt(rig, folder)
    skirt.data.materials[0].name = "etc"
    assert bpy.ops.xpn.scan() == {"FINISHED"}
    _check_focus(rig)
    _check_drag(state)
    _check_batch(state)
    _check_categories(rig, skirt)
    rows = {item.src: item for item in state.items}
    assert not rows["q01_0"].dest
    _check_view("NAMED", 25)
    state.view = "UNNAMED"
    _check_view("UNNAMED", 24)
    current = state.items[state.index]
    current.dest = "custom ribbon"
    _check_view("NAMED", 26, current.src)
    current.dest = "   "
    _check_view("UNNAMED", 24, current.src)
    current.dest = ""
    rows["頭"].dest = "test head"
    bpy.ops.object.mode_set(mode="POSE")
    # Blender 5.0 moved selection state from Bone to PoseBone.
    bones = rig.pose.bones if bpy.app.version >= (5, 0, 0) else rig.data.bones
    for bone in bones:
        bone.select = bone.name == "q04_1"
    state.prefix = "tail"
    assert bpy.ops.xpn.cloth() == {"FINISHED"}
    _check_view("NAMED", 28, "q04_1")
    assert [rows[f"q04_{n}"].dest for n in range(3)] == ["tail 1a", "tail 1b", "tail 1c"]
    assert not rows["q03_1"].dest and not rows["q05_1"].dest

    def apply_from_list(name: str, category: str) -> None:
        state.index = next(i for i, item in enumerate(state.items) if item.src == name)
        state.prefix = category
        assert bpy.ops.xpn.cloth(from_list=True) == {"FINISHED"}

    state.view = "UNNAMED"
    _check_view("UNNAMED", 21)
    apply_from_list("q01_2", "arm ribbon")
    assert rows["q01_2"].warn  # No mirror, but the manually assigned name is usable.
    _check_view("NAMED", 31, "q01_2")
    assert rows["q01_0"].dest == "arm left ribbon 1a"
    assert rows["q04_1"].dest == "tail 1b"
    apply_from_list("q04_0", "keep")
    _check_view("UNNAMED", 21, "q04_0")
    assert not rows["q04_1"].dest and rows["q04_1"].override == "keep"
    apply_from_list("q01_1", "auto")
    _check_view("UNNAMED", 24, "q01_1")
    assert not rows["q01_0"].dest and not rows["q01_0"].override
    assert rows["頭"].dest == "test head"
    print("PASS filtered rows, selection, count and icons after manual edits, category, keep and reset")
    print("PASS single-bone classification, list override, keep, reset and independent edits")

    for bone in bones:
        bone.select = bone.name.startswith("q")
    state.prefix = "coat"
    assert bpy.ops.xpn.cloth() == {"FINISHED"}
    _check_view("NAMED", 49)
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
        assert _expected("重复", "Duplicate target name") in str(error), str(error)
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
            assert _expected("层级", "hierarchy") in str(error), str(error)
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
    if source.suffix == ".zip":
        assert source.stem.endswith("-" + addon.LANGUAGE), "The archive and interface languages differ"
    addon.register()
    try:
        _run(*import_module("fixture").make_fixture())
    finally:
        addon.unregister()


if __name__ == "__main__":
    main()
