"""Blender preview, manual garment selection and export-copy operators."""

# Do not defer annotations here. Blender needs the actual RNA property objects.
from typing import Any, Set

import bpy
from bpy.app.handlers import persistent
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, IntProperty, PointerProperty, StringProperty
from bpy.types import Context, Object, Operator, Panel, PropertyGroup, Scene, UILayout, UIList

from xps_bone_names import bl_info, drag
from xps_bone_names.aliases import ALIASES, key
from xps_bone_names.categories import CATEGORIES, Bone, custom_category
from xps_bone_names.focus import focus_bone, restore_display
from xps_bone_names.i18n import explain, tr
from xps_bone_names.planning import plan
from xps_bone_names.scene import absolute_path, create_copy, extract, model_directory
from xps_bone_names.text_map import read_pair

CHAIN_TYPES = [(code, title, code) for code, title in CATEGORIES.items()] + [
    (
        "custom",
        tr("自定义", "Custom"),
        tr(
            "输入类别名，自动添加方向、链编号和节序号",
            "Enter a category. The add-on adds direction, chain number and segment letter",
        ),
    ),
    (
        "keep",
        tr("保留原名", "Keep Original Names"),
        tr("清除本链的命名建议", "Clear the proposed names for this chain"),
    ),
    (
        "auto",
        tr("恢复自动判断", "Restore Auto Detection"),
        tr("仅撤销本链的手动分类", "Reset only the category assigned to this chain"),
    ),
]
FORWARD_AXES = [("AUTO", tr("自动", "Auto"), "")] + [
    (sign + axis, sign + axis, tr("骨架局部坐标", "Armature-local axis")) for axis in "XYZ" for sign in "+-"
]


def _group(item: Any) -> str:
    """Use the editable target as the only source of naming status."""
    return "NAMED" if item.dest.strip() else "UNNAMED"


def _checkable(item: Any) -> bool:
    return bool(item.segment) and _group(item) == "UNNAMED"


def _checked(state: Any) -> list:
    if state.view != "UNNAMED":
        return []
    return [item for item in state.items if item.checked and _checkable(item)]


def _active(state: Any) -> bool:
    return 0 <= state.index < len(state.items) and _group(state.items[state.index]) == state.view


def _select_visible(state: Any, context: Context) -> None:
    """UIList uses unfiltered collection indices. Never keep an invisible selection."""
    drag.stop()
    if not _active(state):
        state.index = next((i for i, item in enumerate(state.items) if _group(item) == state.view), -1)


def _follow_selection(state: Any, context: Context) -> None:
    if 0 <= state.index < len(state.items):
        group = _group(state.items[state.index])
        if state.view != group:
            state.view = group


def _target_changed(item: Any, context: Context) -> None:
    state = item.id_data.xpn
    item.from_txt = False
    if item.checked and not _checkable(item):
        item.checked = False
    if 0 <= state.index < len(state.items) and item == state.items[state.index]:
        _follow_selection(state, context)


class XPN_PG_Item(PropertyGroup):
    """One preview row. An empty destination retains the source name."""

    src: StringProperty()
    parent: StringProperty()
    dest: StringProperty(
        name=tr("目标名", "Target Name"),
        description=tr("留空保留原名", "Leave blank to keep the original name"),
        update=_target_changed,
    )
    from_txt: BoolProperty()
    suggestion: StringProperty()
    segment: StringProperty()
    category: StringProperty()
    override: StringProperty()
    note: StringProperty()
    warn: BoolProperty()
    checked: BoolProperty()
    drag_checked: BoolProperty(
        name=tr("勾选骨链", "Check Chain"),
        description=tr(
            "向下拖到列表末行并停留可自动滚动，同一条链只需勾选一节",
            "Check one bone per chain. Drag down and hold at the last visible row to scroll",
        ),
        get=lambda item: item.checked,
        set=lambda item, value: setattr(item, "checked", value),
        update=drag.checkbox_changed,
    )


class XPN_PG_DisplayChange(PropertyGroup):
    """One reversible visibility setting for the preview rig."""

    field: StringProperty()
    previous: BoolProperty()


class XPN_PG_State(PropertyGroup):
    """Unsaved preview tied to the armature that supplied the bone list."""

    items: CollectionProperty(type=XPN_PG_Item)
    display_changes: CollectionProperty(type=XPN_PG_DisplayChange)
    index: IntProperty(default=-1, update=_follow_selection)
    view: EnumProperty(
        name=tr("命名状态", "Naming Status"),
        items=[
            ("NAMED", tr("已命名", "Named"), tr("目标名已填写", "A target name is set")),
            (
                "UNNAMED",
                tr("未命名", "Unnamed"),
                tr("目标名为空，导出时保留原名", "No target name. Export keeps the original name"),
            ),
        ],
        default="NAMED",
        update=_select_visible,
    )
    rig: PointerProperty(type=Object)
    scene_ref: PointerProperty(type=Scene)
    message: StringProperty()
    forward: EnumProperty(name=tr("角色前方", "Forward Axis"), items=FORWARD_AXES)
    prefix: EnumProperty(name=tr("骨链类别", "Chain Category"), items=CHAIN_TYPES)
    custom_prefix: StringProperty(
        name=tr("自定义类别", "Custom Category"),
        description=tr(
            "只填类别名，例如 aura flare，方向和编号由插件生成",
            "Enter a category such as aura flare. Direction and numbering are automatic",
        ),
    )
    extra: BoolProperty(name=tr("手动指定前方", "Set Forward Axis"), default=False)
    output_dir: StringProperty(
        name=tr("模型原目录", "Model Folder"),
        subtype="DIR_PATH",
        description=tr("生成副本时在此写入两份 TXT", "Save the two TXT files here when creating the export copy"),
    )
    show_txt: BoolProperty(name=tr("从 TXT 导入骨名", "Import Names from TXT"))
    before_path: StringProperty(
        name=tr("转换前", "Before"),
        subtype="FILE_PATH",
        description=tr("每行一个原骨名", "One original bone name per line"),
    )
    after_path: StringProperty(
        name=tr("转换后", "After"),
        subtype="FILE_PATH",
        description=tr("每行一个对应的新骨名", "One matching target name per line"),
    )


class XPN_UL_Items(UIList):
    """Show original and proposed names next to each other."""

    def draw_filter(self, context: Context, layout: UILayout) -> None:
        """Replace Blender's default filter controls, which can invert the selected group."""
        layout.label(text=tr("按住复选框拖至末行可自动下滚", "Hold at the last checkbox to scroll"), icon="INFO")

    def filter_items(self, context: Context, data: Any, propname: str) -> Any:
        """Filter the single source collection without mutating export order or indices."""
        view = data.view
        visible = self.bitflag_filter_item
        return [visible if _group(item) == view else 0 for item in getattr(data, propname)], []

    def draw_item(
        self,
        context: Context,
        layout: UILayout,
        data: Any,
        item: XPN_PG_Item,
        icon: int,
        active_data: Any,
        active_propname: str,
        index: int = 0,
        flt_flag: int = 0,
    ) -> None:
        """Only explicit name clicks change the pose selection, including repeat clicks."""
        if _group(item) == "NAMED":
            split = layout.split(factor=0.42)
            left = split.row()
            left.alignment = "LEFT"
            left.operator("xpn.focus", text=item.src, icon="CHECKBOX_HLT", translate=False, emboss=False).index = index
            right = split.row()
            right.alignment = "LEFT"
            right.operator("xpn.focus", text=item.dest.strip(), translate=False, emboss=False).index = index
        else:
            drag.record_row(context, index)
            row = layout.row(align=True)
            check = row.row(align=True)
            check.enabled = _checkable(item)
            check.prop(item, "drag_checked", text="")
            label = row.row()
            label.alignment = "LEFT"
            label.operator("xpn.focus", text=item.src, icon="QUESTION", translate=False, emboss=False).index = index


def _can_scan(context: Context) -> bool:
    rig = context.active_object
    return rig is not None and rig.type == "ARMATURE" and rig.mode in {"OBJECT", "POSE"}


def _current(context: Context) -> bool:
    state = context.window_manager.xpn
    return bool(
        _can_scan(context) and state.items and state.rig == context.active_object and state.scene_ref == context.scene
    )


def _suggestion(record: Bone) -> str:
    # Uncertain body aliases (e.g. competing D bones) stay opt-in.
    return "" if record["status"] == "review" and not record["chain"] else record["target"]


def _export_name(source: str, dest: str, from_txt: bool = False) -> str:
    if from_txt:
        return dest or source
    return " ".join(dest.split()).lower() or source


def _fill(item: XPN_PG_Item, record: Bone, dest: str) -> None:
    item.src = record["name"]
    item.parent = record["parent"]
    item.segment = record["segment"]
    item.category = record["category"]
    item.override = item.category if record["manual"] else ""
    item.note = explain(record["reason"])
    item.warn = record["status"] == "review"
    item.suggestion = _suggestion(record)
    item.dest = dest


def _same_hierarchy(state: XPN_PG_State) -> bool:
    """A reparent can split a chain without changing any bone names."""
    bones = state.rig.data.bones
    if len(state.items) != len(bones):
        return False
    for item in state.items:
        bone = bones.get(item.src)
        if bone is None or (bone.parent.name if bone.parent else "") != item.parent:
            return False
    return True


class XPN_OT_Scan(Operator):
    """Generate candidate names without changing any source objects."""

    bl_idname = "xpn.scan"
    bl_label = tr("预览骨名", "Preview Bone Names")
    bl_description = tr(
        "按人体别名、挂接位置和整链权重生成建议。重新预览会重置手工修改",
        "Suggest names from aliases, attachment points and weights. Previewing again clears edits",
    )

    @classmethod
    def poll(cls, context: Context) -> bool:
        """Require an active rig outside Edit mode."""
        return _can_scan(context)

    def execute(self, context: Context) -> Set[str]:
        """Replace the preview after a successful scan."""
        state = context.window_manager.xpn
        rig = context.active_object
        try:
            result = plan(extract(rig, context.scene), forward=state.forward if state.extra else "AUTO")
        except (ValueError, RuntimeError) as error:
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}
        drag.clear()
        restore_display(state)
        if state.rig != rig or state.scene_ref != context.scene:
            state.output_dir = model_directory(rig, context.scene)
            state.before_path = state.after_path = ""
        state.rig = rig
        state.scene_ref = context.scene
        state.items.clear()
        state.index = -1
        state.message = " / ".join(result["summary"]["warnings"])
        for row in sorted(result["bones"], key=lambda r: (not bool(r["chain"]), r["target"] or "~", r["name"])):
            _fill(state.items.add(), row, _suggestion(row))
        state.index = next((i for i, item in enumerate(state.items) if _group(item) == "NAMED"), 0)
        return {"FINISHED"}


class XPN_OT_LoadTxt(Operator):
    """Replace the preview only after the complete mapping has passed validation."""

    bl_idname = "xpn.load_txt"
    bl_label = tr("导入 TXT 到预览", "Load TXT into Preview")
    bl_description = tr(
        "按行配对并核对全部原骨名，成功后替换当前预览和手工修改，保留原模型",
        "Match names by line and verify every source bone before replacing the preview and edits",
    )

    @classmethod
    def poll(cls, context: Context) -> bool:
        return _current(context)

    def execute(self, context: Context) -> Set[str]:
        state = context.window_manager.xpn
        try:
            if not state.before_path or not state.after_path:
                raise ValueError(tr("请选择转换前和转换后两份 TXT 文件", "Choose both the Before and After TXT files"))
            changes = read_pair(
                absolute_path(state.before_path), absolute_path(state.after_path), state.rig.data.bones.keys()
            )
            if not _same_hierarchy(state):
                raise ValueError(
                    tr("骨架层级已更改，请重新预览", "The armature hierarchy changed. Preview the names again")
                )
        except (OSError, ValueError) as error:
            self.report({"ERROR"}, tr("未导入 TXT  {}", "TXT import failed. {}").format(error))
            return {"CANCELLED"}

        drag.stop()
        state.index = -1
        for item in state.items:
            item.checked = False
            item.override = ""
            target = changes[item.src]
            item.dest = target if target != item.src else ""
            item.from_txt = True
        state.index = next((i for i, item in enumerate(state.items) if _group(item) == "NAMED"), 0)
        state.message = tr("已导入 TXT，共 {} 根骨骼", "Bones loaded from TXT  {}").format(len(changes))
        return {"FINISHED"}


class XPN_OT_Focus(Operator):
    """Select a source bone in the viewport independently of batch checkboxes."""

    bl_idname = "xpn.focus"
    bl_label = tr("定位骨骼", "Highlight Bone")
    bl_description = tr(
        "进入姿态模式并高亮这一根原骨骼，保留列表勾选",
        "Select and highlight this source bone in Pose Mode without changing the checked rows",
    )
    bl_options = {"INTERNAL"}
    index: IntProperty(default=-1, options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context: Context) -> bool:
        return _current(context)

    def execute(self, context: Context) -> Set[str]:
        state = context.window_manager.xpn
        if not 0 <= self.index < len(state.items):
            return {"CANCELLED"}
        state.index = self.index
        try:
            focus_bone(state, context, state.items[self.index].src)
        except (ValueError, RuntimeError, AttributeError, TypeError) as error:
            restore_display(state)
            self.report({"WARNING"}, str(error))
            return {"CANCELLED"}
        if context.area and context.area.type == "VIEW_3D":
            overlay = context.space_data.overlay
            if not overlay.show_overlays or not overlay.show_bones:
                self.report(
                    {"WARNING"},
                    tr(
                        "骨骼已选中，请在视图叠加层中启用骨骼显示",
                        "Bone selected. Enable Bones in the viewport overlays",
                    ),
                )
        return {"FINISHED"}


class XPN_OT_RestoreDisplay(Operator):
    """End temporary display overrides while leaving the preview intact."""

    bl_idname = "xpn.restore_display"
    bl_label = tr("恢复骨架显示", "Restore Armature Display")
    bl_description = tr(
        "还原定位时临时改变的骨骼可见性和在前面显示设置",
        "Restore bone visibility and In Front settings after highlighting",
    )

    def execute(self, context: Context) -> Set[str]:
        restore_display(context.window_manager.xpn)
        return {"FINISHED"}


class XPN_OT_CheckAll(Operator):
    """Mark only unnamed attachment rows. Never include aliases or control bones."""

    bl_idname = "xpn.check_all"
    bl_label = tr("批量勾选", "Check Multiple Bones")
    bl_description = tr(
        "全选或清空未命名列表中可指定类别的骨骼", "Check or clear all eligible bones in the Unnamed list"
    )
    value: BoolProperty(default=True, options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context: Context) -> bool:
        return _current(context) and context.window_manager.xpn.view == "UNNAMED"

    def execute(self, context: Context) -> Set[str]:
        drag.stop()
        for item in context.window_manager.xpn.items:
            item.checked = self.value and _checkable(item)
        return {"FINISHED"}


class XPN_OT_Cloth(Operator):
    """Change one or more entire chains, then re-number their peer groups."""

    bl_idname = "xpn.cloth"
    bl_label = tr("应用到整链", "Apply to Entire Chain")
    bl_description = tr(
        "选一节即可改整链，到分叉处停止。保留其他链的手工改名",
        "Set the category up to the next branch. Keep manual names on other chains",
    )
    from_list: BoolProperty(default=False, options={"SKIP_SAVE"})
    from_checked: BoolProperty(default=False, options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context: Context) -> bool:
        return _current(context)

    def execute(self, context: Context) -> Set[str]:
        state = context.window_manager.xpn
        if not _same_hierarchy(state):
            self.report(
                {"ERROR"}, tr("骨架层级已更改，请重新预览", "The armature hierarchy changed. Preview the names again")
            )
            return {"CANCELLED"}
        items = {item.src: item for item in state.items}
        if self.from_checked:
            selected = {item.src for item in _checked(state)}
            if not selected:
                self.report({"WARNING"}, tr("请在未命名列表勾选要处理的骨链", "Check a chain in the Unnamed list"))
                return {"CANCELLED"}
        elif self.from_list or context.mode != "POSE":
            if not _active(state):
                return {"CANCELLED"}
            selected = {state.items[state.index].src}
        else:
            # Pose mode can include several armatures with identical source bone names.
            selected = {bone.name for bone in (context.selected_pose_bones_from_active_object or [])}
        roots = {items[name].segment for name in selected if name in items and items[name].segment}
        if not roots:
            self.report(
                {"WARNING"},
                tr(
                    "请选择一节附件骨，人体骨和传动骨不参与整链改类",
                    "Select an accessory bone. Body and control bones cannot be assigned a chain category",
                ),
            )
            return {"CANCELLED"}

        category = state.prefix
        if category == "custom":
            try:
                category = custom_category(state.custom_prefix)
            except ValueError as error:
                self.report({"WARNING"}, str(error))
                return {"CANCELLED"}
        records = extract(context.active_object, context.scene)

        # Keep previous chain choices. Never promote an automatic guess to a body alias.
        overrides = {item.segment: item.override for item in state.items if item.override and item.segment not in roots}
        if category != "auto":
            overrides.update(dict.fromkeys(roots, category))
        for row in records:
            item = items[row["name"]]
            alias = item.dest.strip()
            if (
                not item.from_txt
                and item.segment not in roots
                and alias != item.suggestion
                and key(alias) in ALIASES
                and not row["jp"]
            ):
                row["jp"] = alias
        try:
            result = plan(records, forward=state.forward if state.extra else "AUTO", overrides=overrides)
        except (ValueError, RuntimeError) as error:
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}

        # Stage the entire batch so a collision cannot clear checks or overwrite edits.
        updates = []
        seen = set()
        renamed = set()
        for row in result["bones"]:
            item = items[row["name"]]
            changed = item.segment in roots
            if changed and row["manual"] and row["chain"] and not row["target"]:
                self.report({"WARNING"}, explain(row["reason"]))
                return {"CANCELLED"}
            keep_edit = not changed and (item.from_txt or item.dest != item.suggestion)
            dest = item.dest if keep_edit else _suggestion(row)
            name = _export_name(item.src, dest, item.from_txt and not changed).casefold()
            if name != _export_name(item.src, item.dest, item.from_txt).casefold():
                renamed.add(name)
            if name in seen and name in renamed:
                self.report(
                    {"WARNING"},
                    tr(
                        "目标名重复，请修改类别或已有目标名  ",
                        "Duplicate target name. Change the category or existing name  ",
                    )
                    + name,
                )
                return {"CANCELLED"}
            seen.add(name)
            if changed or not item.from_txt:
                updates.append((item, row, dest, changed))

        for item, row, dest, changed in updates:
            _fill(item, row, dest)
            if changed:
                item.checked = False
        # If the selected joint is a zero-weight bridge, focus a named sibling in its chain.
        affected = [(i, item) for i, item in enumerate(state.items) if item.segment in roots]
        if affected:
            eligible = [(i, item) for i, item in affected if _group(item) == "NAMED"] or affected
            if not any(i == state.index and item.src in selected for i, item in eligible):
                state.index = next((i for i, item in eligible if item.src in selected), eligible[0][0])
        state.message = tr("已更新 {} 条链", "Chains updated  {}").format(len(roots))
        if result["summary"]["warnings"]:
            state.message += " / " + " / ".join(result["summary"]["warnings"])
        return {"FINISHED"}


class XPN_OT_Build(Operator):
    """Create a static export scene using the edited preview."""

    bl_idname = "xpn.build"
    bl_label = tr("生成导出副本", "Create Export Copy")
    bl_description = tr(
        "在新场景复制骨架和网格，改名并同步顶点组，将转换前后的两份 TXT 写入模型原目录",
        "Copy the armature and meshes to a new scene, rename bones and vertex groups, and save both TXT files",
    )
    bl_options = {"UNDO"}
    directory: StringProperty(
        name=tr("模型原目录", "Model Folder"), subtype="DIR_PATH", options={"HIDDEN", "SKIP_SAVE"}
    )
    filter_folder: BoolProperty(default=True, options={"HIDDEN", "SKIP_SAVE"})

    @classmethod
    def poll(cls, context: Context) -> bool:
        """Only use a preview belonging to the current scene and rig."""
        return _current(context)

    def invoke(self, context: Context, event: Any) -> Set[str]:
        if context.window_manager.xpn.output_dir:
            return self.execute(context)
        context.window_manager.fileselect_add(self)
        return {"RUNNING_MODAL"}

    def execute(self, context: Context) -> Set[str]:
        """Select the new export objects on success."""
        state = context.window_manager.xpn
        if not _current(context) or not _same_hierarchy(state):
            self.report(
                {"ERROR"}, tr("骨架层级已更改，请重新预览", "The armature hierarchy changed. Preview the names again")
            )
            return {"CANCELLED"}
        rig = context.active_object
        changes = {item.src: _export_name(item.src, item.dest, item.from_txt) for item in state.items}
        try:
            if not (self.directory or state.output_dir):
                raise ValueError(
                    tr("请选择模型原目录，用于保存两份 TXT", "Choose the model folder to save both TXT files")
                )
            directory = absolute_path(self.directory or state.output_dir)
            if not directory.is_dir():
                raise ValueError(
                    tr("找不到模型原目录，请重新选择  {}", "Model folder not found. Choose another folder  {}").format(
                        directory
                    )
                )
            state.output_dir = str(directory)
            restore_display(state)
            output, before, after = create_copy(context.scene, rig, changes, directory)
        except OSError as error:
            self.report(
                {"ERROR"},
                tr(
                    "无法写入 TXT，请检查目录和写入权限  {}",
                    "Cannot write TXT files. Check the folder and permissions  {}",
                ).format(error),
            )
            return {"CANCELLED"}
        except (ValueError, RuntimeError, KeyError) as error:
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}
        if rig.mode == "POSE":
            bpy.ops.object.mode_set(mode="OBJECT")
        context.window.scene = output
        count = sum(old != new for old, new in changes.items())
        self.report(
            {"INFO"},
            tr(
                "副本中已改名 {} 根，已保存 {} 和 {}。请用 XPS 导出器导出所选对象",
                "Renamed {} in the copy. Saved {} and {}. Use an XPS exporter for the selection",
            ).format(count, before.name, after.name),
        )
        return {"FINISHED"}


class XPN_PT_Names(Panel):
    """Main sidebar panel for the XPS workflow."""

    bl_label = tr("XPS 骨骼命名  ", "XPS Bone Names  ") + ".".join(map(str, bl_info["version"]))
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "XPS Names"

    def draw(self, context: Context) -> None:
        """Show the current preview and the operators available in this mode."""
        state = context.window_manager.xpn
        layout = self.layout
        drag.begin_list(context)
        if state.display_changes:
            layout.operator("xpn.restore_display", icon="LOOP_BACK")
        if not _can_scan(context):
            layout.label(text=tr("请选中骨架", "Select an armature"))
            return
        layout.operator("xpn.scan", icon="VIEWZOOM")
        if _current(context):
            named = sum(_group(item) == "NAMED" for item in state.items)
            unnamed = len(state.items) - named
            tabs = layout.row(align=True)
            tabs.prop_enum(state, "view", "NAMED", text=tr("已命名 {}", "Named {}").format(named), icon="CHECKBOX_HLT")
            tabs.prop_enum(
                state, "view", "UNNAMED", text=tr("未命名 {}", "Unnamed {}").format(unnamed), icon="QUESTION"
            )
            checked = _checked(state)
            if state.view == "UNNAMED" and unnamed:
                controls = layout.row(align=True)
                controls.operator("xpn.check_all", text=tr("全选可分类项", "Check All Eligible")).value = True
                controls.operator("xpn.check_all", text=tr("清空勾选", "Clear Checks")).value = False
            if (named if state.view == "NAMED" else unnamed) > 0:
                layout.template_list("XPN_UL_Items", state.view, state, "items", state, "index", rows=8, sort_lock=True)
            else:
                layout.label(text=tr("该组暂无骨骼", "No bones in this group"), icon="INFO")
            if _active(state):
                item = state.items[state.index]
                layout.prop(item, "dest")
                category = CATEGORIES.get(item.category, "")
                if item.from_txt:
                    layout.label(
                        text=tr("TXT 指定目标名", "Target name from TXT")
                        if item.dest
                        else tr("TXT 保留原名", "TXT keeps the original name")
                    )
                elif category:
                    layout.label(
                        text=(
                            tr("手动分类  ", "Manual category  ")
                            if item.override
                            else tr("自动分类  ", "Detected category  ")
                        )
                        + category
                    )
                elif item.override and item.override != "keep":
                    layout.label(text=tr("自定义分类  ", "Custom category  ") + item.category)
                if not item.from_txt:
                    if item.dest != item.suggestion:
                        layout.label(
                            text=tr("手动输入目标名", "Manually edited target name")
                            if item.dest.strip()
                            else tr("已清空目标名，保留原名", "Target cleared. Original name kept")
                        )
                    elif item.override == "keep":
                        layout.label(text=tr("已指定保留原名", "Keeping original names"))
                    else:
                        layout.label(text=item.note, icon="INFO" if item.warn else "NONE")
                if state.view == "UNNAMED" and not item.segment:
                    layout.label(
                        text=tr("此骨骼仅支持直接填写目标名", "Edit this bone by entering a target name"), icon="INFO"
                    )
            if state.message:
                layout.label(text=state.message)
            box = layout.box()
            box.prop(state, "prefix", text=tr("类别", "Category"), translate=False)
            if state.prefix == "custom":
                box.prop(state, "custom_prefix")
                box.label(text=tr("只填类别名，方向和编号自动添加", "Direction and numbers are automatic"), icon="INFO")
            if checked:
                chains = {item.segment for item in checked}
                existing = sum(item.segment in chains and _group(item) == "NAMED" for item in state.items)
                if existing:
                    box.label(
                        text=tr("整链更新将包含 {} 根已命名骨骼", "Already named bones affected  {}").format(existing),
                        icon="INFO",
                    )
                text = tr(
                    f"应用到勾选项（{len(checked)} 根 / {len(chains)} 条链）",
                    f"Apply to Checked ({len(checked)} {'bone' if len(checked) == 1 else 'bones'} / "
                    f"{len(chains)} {'chain' if len(chains) == 1 else 'chains'})",
                )
                box.operator("xpn.cloth", text=text, icon="CHECKBOX_HLT").from_checked = True
            else:
                current = box.row()
                current.enabled = _active(state) and bool(state.items[state.index].segment)
                current.operator("xpn.cloth", text=tr("应用到列表当前链", "Apply to Current Chain")).from_list = True
                if context.mode == "POSE":
                    box.operator(
                        "xpn.cloth", text=tr("应用到姿态选中链", "Apply to Selected Pose Chains")
                    ).from_list = False
            box = layout.box()
            box.prop(state, "show_txt", icon="TRIA_DOWN" if state.show_txt else "TRIA_RIGHT", emboss=False)
            if state.show_txt:
                box.prop(state, "before_path")
                box.prop(state, "after_path")
                box.label(text=tr("导入成功会替换当前预览", "Loading replaces the current preview"), icon="INFO")
                box.operator("xpn.load_txt", icon="IMPORT")
            layout.prop(state, "output_dir")
            if not state.output_dir:
                layout.label(text=tr("生成副本时请选择模型原目录", "Choose a model folder when prompted"), icon="INFO")
            layout.operator("xpn.build", icon="DUPLICATE")
        layout.prop(state, "extra")
        if state.extra:
            layout.prop(state, "forward")


_CLASSES = (
    XPN_PG_Item,
    XPN_PG_DisplayChange,
    XPN_PG_State,
    XPN_UL_Items,
    drag.XPN_OT_DragTick,
    XPN_OT_Scan,
    XPN_OT_LoadTxt,
    XPN_OT_Focus,
    XPN_OT_RestoreDisplay,
    XPN_OT_CheckAll,
    XPN_OT_Cloth,
    XPN_OT_Build,
    XPN_PT_Names,
)


@persistent
def _restore_before_save(_filepath: Any) -> None:
    """Avoid saving temporary visibility changes to the user's original file."""
    state = bpy.context.window_manager.xpn
    if state.display_changes:
        restore_display(state)


def register() -> None:
    """Register Blender classes and transient preview data."""
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.WindowManager.xpn = PointerProperty(type=XPN_PG_State, options={"SKIP_SAVE"})
    bpy.app.handlers.save_pre.append(_restore_before_save)


def unregister() -> None:
    """Remove preview data before unregistering property group types."""
    drag.clear()
    bpy.app.handlers.save_pre.remove(_restore_before_save)
    _restore_before_save(None)
    del bpy.types.WindowManager.xpn
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
