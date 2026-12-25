"""Blender preview, manual garment selection and export-copy operators."""

# Do not defer annotations here. Blender needs the actual RNA property objects.
from typing import Any, Set

import bpy
from bpy.props import BoolProperty, CollectionProperty, EnumProperty, IntProperty, PointerProperty, StringProperty
from bpy.types import Context, Object, Operator, Panel, PropertyGroup, Scene, UILayout, UIList

from xps_bone_names.aliases import ALIASES, key
from xps_bone_names.categories import CATEGORIES, Bone
from xps_bone_names.planning import plan
from xps_bone_names.scene import create_copy, extract

CHAIN_TYPES = [(code, title, code) for code, title in CATEGORIES.items()] + [
    ("keep", "保留原名", "清除本链的命名建议"),
    ("auto", "恢复自动判断", "仅撤销本链的手动分类"),
]
FORWARD_AXES = [("AUTO", "自动", "")] + [(sign + axis, sign + axis, "骨架局部坐标") for axis in "XYZ" for sign in "+-"]


class XPN_PG_Item(PropertyGroup):
    """One preview row. An empty destination retains the source name."""

    src: StringProperty()
    parent: StringProperty()
    dest: StringProperty(name="目标名", description="留空保留原名")
    suggestion: StringProperty()
    segment: StringProperty()
    category: StringProperty()
    override: StringProperty()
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
    prefix: EnumProperty(name="骨链类别", items=CHAIN_TYPES)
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


def _fill(item: XPN_PG_Item, record: Bone) -> None:
    item.src = record["name"]
    item.parent = record["parent"]
    item.segment = record["segment"]
    item.category = record["category"]
    item.override = item.category if record["manual"] else ""
    item.note = record["reason"]
    item.warn = record["status"] == "review"
    # Uncertain body aliases (e.g. competing D bones) stay opt-in.
    item.suggestion = "" if item.warn and not record["chain"] else record["target"]
    item.dest = item.suggestion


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
    bl_label = "预览骨名"
    bl_description = "按人体别名、挂接位置和整链权重生成建议。重新预览会重置手工修改"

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
    """Change one or more entire chains, then re-number their peer groups."""

    bl_idname = "xpn.cloth"
    bl_label = "应用到整链"
    bl_description = "选一节即可改整链，到分叉处停止。保留其他链的手工改名"
    from_list: BoolProperty(default=False, options={"SKIP_SAVE"})

    @classmethod
    def poll(cls, context: Context) -> bool:
        return _current(context)

    def execute(self, context: Context) -> Set[str]:
        state = context.window_manager.xpn
        if not _same_hierarchy(state):
            self.report({"ERROR"}, "骨架层级已更改，请重新预览")
            return {"CANCELLED"}
        items = {item.src: item for item in state.items}
        if self.from_list or context.mode != "POSE":
            if not 0 <= state.index < len(state.items):
                return {"CANCELLED"}
            selected = {state.items[state.index].src}
        else:
            selected = {bone.name for bone in (context.selected_pose_bones or [])}
        roots = {items[name].segment for name in selected if name in items and items[name].segment}
        if not roots:
            self.report({"WARNING"}, "请选择一节附件骨，人体骨和传动骨不参与整链改类")
            return {"CANCELLED"}

        records = extract(context.active_object, context.scene)

        # Keep previous chain choices. Never promote an automatic guess to a body alias.
        overrides = {item.segment: item.override for item in state.items if item.override and item.segment not in roots}
        if state.prefix != "auto":
            overrides.update(dict.fromkeys(roots, state.prefix))
        for row in records:
            item = items[row["name"]]
            alias = item.dest.strip()
            if item.segment not in roots and alias != item.suggestion and key(alias) in ALIASES and not row["jp"]:
                row["jp"] = alias
        try:
            result = plan(records, forward=state.forward if state.extra else "AUTO", overrides=overrides)
        except (ValueError, RuntimeError) as error:
            self.report({"ERROR"}, str(error))
            return {"CANCELLED"}

        updated = 0
        for row in result["bones"]:
            item = items[row["name"]]
            changed = item.segment in roots
            edit = item.dest if not changed and item.dest != item.suggestion else None
            _fill(item, row)
            if edit is not None:
                item.dest = edit
            if changed and item.dest:
                updated += 1
        state.index = next(
            (i for i, item in enumerate(state.items) if item.src in selected and item.segment in roots), state.index
        )
        state.message = f"已更新 {len(roots)} 条链，建议改名 {updated} 根"
        if result["summary"]["warnings"]:
            state.message += " / " + " / ".join(result["summary"]["warnings"])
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
        if not _same_hierarchy(state):
            self.report({"ERROR"}, "骨架层级已更改，请重新预览")
            return {"CANCELLED"}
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
                category = CATEGORIES.get(item.category, "")
                if category:
                    layout.label(text=("手动分类  " if item.override else "自动分类  ") + category)
                layout.label(text=item.note)
            if state.message:
                layout.label(text=state.message)
            box = layout.box()
            box.prop(state, "prefix", text="类别")
            if context.mode == "POSE":
                box.operator("xpn.cloth", text="应用到姿态选中链").from_list = False
            box.operator("xpn.cloth", text="应用到列表当前链").from_list = True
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
