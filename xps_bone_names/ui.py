"""Blender preview, manual garment selection and export-copy operators."""

# Do not defer annotations here. Blender needs the actual RNA property objects.
from typing import Any, Set

import bpy
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, IntProperty, PointerProperty, StringProperty
from bpy.types import Context, Object, Operator, Panel, PropertyGroup, Scene, UILayout, UIList

from xps_bone_names.aliases import ALIASES, key
from xps_bone_names.planning import Bone, plan
from xps_bone_names.scene import create_copy, extract

GARMENTS = ("skirt", "skirt outer", "skirt inner", "coat", "cape", "ribbon")
FORWARD_AXES = [("AUTO", "自动", "")] + [(sign + axis, sign + axis, "骨架局部坐标") for axis in "XYZ" for sign in "+-"]


class XPN_PG_Item(PropertyGroup):
    """One preview row. An empty destination retains the source name."""

    src: StringProperty()
    dest: StringProperty(name="目标名", description="留空保留原名")
    note: StringProperty()
    warn: BoolProperty()


class XPN_PG_State(PropertyGroup):
    """Unsaved preview tied to the armature that supplied the bone list."""

    items: CollectionProperty(type=XPN_PG_Item)
    index: IntProperty(default=0)
    rig: PointerProperty(type=Object)
    scene_ref: PointerProperty(type=Scene)
    message: StringProperty()
    forward: EnumProperty(name="角色前方", items=FORWARD_AXES)
    prefix: EnumProperty(name="选中服装", items=[(label, label, "") for label in GARMENTS])
    extra: BoolProperty(name="手动指定前方", default=False)


class XPN_UL_Items(UIList):
    """Show original and proposed names next to each other."""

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
        """Flag rows needing review without preventing manual edits."""
        row = layout.split(factor=0.39)
        row.label(text=item.src, icon="QUESTION" if item.warn else "BONE_DATA")
        row.label(text=item.dest or item.src)


def _can_scan(context: Context) -> bool:
    rig = context.active_object
    return rig is not None and rig.type == "ARMATURE" and rig.mode in {"OBJECT", "POSE"}


def _current(context: Context) -> bool:
    state = context.window_manager.xpn
    return bool(
        _can_scan(context) and state.items and state.rig == context.active_object and state.scene_ref == context.scene
    )


def _fill(item: XPN_PG_Item, record: Bone, *, manual: bool = False) -> None:
    item.src = record["name"]
    item.dest = record["target"]
    item.note = record["reason"]
    item.warn = record["status"] == "review"
    if (
        not manual
        and item.warn
        and (not record["chain"] or any(flag in item.note for flag in ("异常", "不一致", "近中轴", "同向")))
    ):
        item.dest = ""


class XPN_OT_Scan(Operator):
    """Generate candidate names without changing any source objects."""

    bl_idname = "xpn.scan"
    bl_label = "预览骨名"
    bl_description = "按常用人体骨名和裙摆位置生成建议。重新预览会重置手工修改"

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
        state.rig = rig
        state.scene_ref = context.scene
        state.items.clear()
        state.index = 0
        state.message = " / ".join(result["summary"]["warnings"])
        for row in sorted(result["bones"], key=lambda r: (not bool(r["chain"]), r["target"] or "~", r["name"])):
            _fill(state.items.add(), row)
        return {"FINISHED"}


class XPN_OT_Cloth(Operator):
    """Update just the selected chains while retaining other manual edits."""

    bl_idname = "xpn.cloth"
    bl_label = "给选中链编号"
    bl_description = "同时选中该服装左右两侧的完整骨链，按位置分配配对的名称。保留选区外的修改"

    @classmethod
    def poll(cls, context: Context) -> bool:
        """Allow a garment override only in the previewed rig's Pose mode."""
        return _current(context) and context.active_object.mode == "POSE"

    def execute(self, context: Context) -> Set[str]:
        """Number a complete set of selected garment chains."""
        state = context.window_manager.xpn
        selected = {bone.name for bone in (context.selected_pose_bones or [])}
        if not selected:
            self.report({"WARNING"}, "请在姿态模式选中整组服装骨链")
            return {"CANCELLED"}
        records = extract(context.active_object, context.scene)
        items = {item.src: item for item in state.items}
        if set(items) != {row["name"] for row in records}:
            self.report({"ERROR"}, "骨架已更改，请重新预览")
            return {"CANCELLED"}

        # A manually assigned body alias can supply a missing reference point.
        for row in records:
            alias = items[row["name"]].dest.strip()
            if key(alias) in ALIASES and row["name"] not in selected and not row["jp"]:
                row["jp"] = alias
        result = plan(records, selected, state.forward if state.extra else "AUTO", state.prefix)
        updates = [row for row in result["bones"] if row["name"] in selected and row["chain"]]
        for row in updates:
            _fill(items[row["name"]], row, manual=True)
        warnings = " / ".join(result["summary"]["warnings"])
        state.message = warnings or f"已命名 {len(updates)}/{len(selected)} 根选中骨"
        if updates:
            state.index = next(i for i, item in enumerate(state.items) if item.src in selected)
        return {"FINISHED"}


class XPN_OT_Build(Operator):
    """Create a static export scene using the edited preview."""

    bl_idname = "xpn.build"
    bl_label = "生成导出副本"
    bl_description = "在新场景复制静止骨架和绑定网格，写入预览名称并同步顶点组，原场景保留"
    bl_options = {"REGISTER", "UNDO"}

    @classmethod
    def poll(cls, context: Context) -> bool:
        """Only use a preview belonging to the current scene and rig."""
        return _current(context)

    def execute(self, context: Context) -> Set[str]:
        """Select the new export objects on success."""
        state = context.window_manager.xpn
        rig = context.active_object
        changes = {item.src: " ".join(item.dest.split()).lower() or item.src for item in state.items}
        try:
            output = create_copy(context.scene, rig, changes)
        except (ValueError, RuntimeError, KeyError) as error:
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}
        if rig.mode == "POSE":
            bpy.ops.object.mode_set(mode="OBJECT")
        context.window.scene = output
        count = sum(old != new for old, new in changes.items())
        self.report({"INFO"}, f"副本中已改名 {count} 根，请使用 XPS 导出器导出所选对象")
        return {"FINISHED"}


class XPN_PT_Names(Panel):
    """Main sidebar panel for the XPS workflow."""

    bl_label = "XPS 骨骼命名"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "XPS Names"

    def draw(self, context: Context) -> None:
        """Show the current preview and the operators available in this mode."""
        state = context.window_manager.xpn
        layout = self.layout
        if not _can_scan(context):
            layout.label(text="请选中骨架")
            return
        layout.operator("xpn.scan", icon="VIEWZOOM")
        if _current(context):
            changed = sum(bool(item.dest and item.dest != item.src) for item in state.items)
            layout.label(text=f"改名 {changed} 根，保留 {len(state.items) - changed} 根")
            layout.template_list("XPN_UL_Items", "", state, "items", state, "index", rows=8)
            if 0 <= state.index < len(state.items):
                item = state.items[state.index]
                layout.prop(item, "dest")
                layout.label(text=item.note)
            if state.message:
                layout.label(text=state.message)
            if context.mode == "POSE":
                row = layout.row(align=True)
                row.prop(state, "prefix", text="")
                row.operator("xpn.cloth")
            else:
                layout.label(text="姿态模式可手选服装链")
            layout.operator("xpn.build", icon="DUPLICATE")
        layout.prop(state, "extra")
        if state.extra:
            layout.prop(state, "forward")


_CLASSES = (XPN_PG_Item, XPN_PG_State, XPN_UL_Items, XPN_OT_Scan, XPN_OT_Cloth, XPN_OT_Build, XPN_PT_Names)


def register() -> None:
    """Register Blender classes and transient preview data."""
    for cls in _CLASSES:
        bpy.utils.register_class(cls)
    bpy.types.WindowManager.xpn = PointerProperty(type=XPN_PG_State, options={"SKIP_SAVE"})


def unregister() -> None:
    """Remove preview data before unregistering property group types."""
    del bpy.types.WindowManager.xpn
    for cls in reversed(_CLASSES):
        bpy.utils.unregister_class(cls)
