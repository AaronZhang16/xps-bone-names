"""Continue a native checkbox drag when the pointer rests on the last visible row."""

from dataclasses import dataclass, field
from time import monotonic
from typing import Any, Dict, List, Optional, Set

import bpy
from bpy.types import Context, Event, Operator

from xps_bone_names.i18n import tr

_drag: Optional["_Drag"] = None

INTERVAL = 0.10
EDGE_DELAY = 0.22

# UIList only calls draw_item for rows in the current scroll window. Keep original
# collection indices, not RNA objects, so a redraw or a rescan cannot dangle them.
_visible: Dict[int, List[int]] = {}


def begin_list(context: Context) -> None:
    if context.region:
        _visible[context.region.as_pointer()] = []


def record_row(context: Context, index: int) -> None:
    if context.region and context.region.as_pointer() in _visible:
        _visible[context.region.as_pointer()].append(index)


def _row_height(context: Context) -> float:
    """Convert one Blender UI unit to window pixels, including sidebar zoom."""
    system = context.preferences.system
    unit = int(18 * (system.dpi or 72) / 72 + 0.5) + 2 * system.pixel_size
    view = context.region.view2d
    span = abs(view.region_to_view(0, 100)[1] - view.region_to_view(0, 0)[1])
    return unit * 100 / (span or 100)


@dataclass
class _Drag:
    window: int
    region: int
    checked: bool
    x: int
    y: int
    height: float
    rows_below: int
    edge_since: Optional[float] = None
    last_row: int = -1
    started: float = field(default_factory=monotonic)
    stalled: int = 0

    def __call__(self) -> Optional[float]:
        """Probe button state even if Blender's native drag consumed the release."""
        global _drag
        if _drag is not self:
            return None
        window = next((w for w in bpy.context.window_manager.windows if w.as_pointer() == self.window), None)
        if window and monotonic() - self.started < 120:
            operator = bpy.ops.xpn.drag_tick
            if hasattr(bpy.context, "temp_override"):
                with bpy.context.temp_override(window=window):
                    result = operator("INVOKE_DEFAULT", start=-1)
            else:
                result = operator({"window": window}, "INVOKE_DEFAULT", start=-1)
            if "FINISHED" in result:
                return INTERVAL
        _drag = None
        return None

    def at_edge(self, x: int, y: int, now: float) -> bool:
        """A stationary click on the bottom checkbox must not start a drag."""
        distance = (self.y - y) / self.height
        if (
            abs(x - self.x) > 2 * self.height
            or not max(0.3, self.rows_below - 0.5) <= distance <= self.rows_below + 1.2
        ):
            self.edge_since = None
            return False
        if self.edge_since is None:
            self.edge_since = now
        return now - self.edge_since >= EDGE_DELAY

    def advance(self, state: Any, bottom: int) -> bool:
        """Scroll by changing the active item. Wait for a redraw before advancing again."""
        if bottom == self.last_row:
            self.stalled += 1
            return self.stalled < 10
        self.stalled = 0
        for index in range(bottom + 1, len(state.items)):
            row = state.items[index]
            if row.dest.strip():
                continue
            if row.segment:
                row.checked = self.checked
            state.index = index
            self.last_row = bottom
            return True
        return False


def stop() -> None:
    global _drag
    if _drag is not None and bpy.app.timers.is_registered(_drag):
        bpy.app.timers.unregister(_drag)
    _drag = None


def clear() -> None:
    stop()
    _visible.clear()


def checkbox_changed(item: Any, context: Context) -> None:
    """Only the UI proxy calls this. Programmatic selection never starts a timer."""
    if bpy.app.background or not context.region or context.region.type != "UI" or not context.window:
        return
    state = context.window_manager.xpn
    visible = _visible.get(context.region.as_pointer(), [])
    if state.view != "UNNAMED" or not visible:
        return
    if (
        _drag
        and _drag.region == context.region.as_pointer()
        and _drag.checked == item.checked
        and bpy.app.timers.is_registered(_drag)
    ):
        return
    for index in visible:
        if index < len(state.items) and state.items[index] == item:
            bpy.ops.xpn.drag_tick("INVOKE_DEFAULT", start=index)
            return


class XPN_OT_DragTick(Operator):
    """Read the current window event on each tick without intercepting native UI events."""

    bl_idname = "xpn.drag_tick"
    bl_label = tr("拖选自动滚动", "Auto-scroll While Dragging")
    bl_options = {"INTERNAL"}
    start: bpy.props.IntProperty(default=-1, options={"SKIP_SAVE"})

    def invoke(self, context: Context, event: Event) -> Set[str]:
        global _drag
        state = context.window_manager.xpn
        if event.type != "LEFTMOUSE" or event.value != "PRESS" or state.view != "UNNAMED":
            return {"CANCELLED"}
        if self.start >= 0:
            if not context.region or self.start >= len(state.items):
                return {"CANCELLED"}
            region = context.region.as_pointer()
            visible = _visible.get(region, [])
            if self.start not in visible:
                return {"CANCELLED"}
            stop()
            _drag = _Drag(
                context.window.as_pointer(),
                region,
                state.items[self.start].checked,
                event.mouse_x,
                event.mouse_y,
                _row_height(context),
                len(visible) - 1 - visible.index(self.start),
            )
            # Blender 2.80 defers timer removal. Use a distinct callable per drag.
            bpy.app.timers.register(_drag, first_interval=INTERVAL)
            return {"FINISHED"}

        drag = _drag
        if not drag or context.window.view_layer.objects.active != state.rig or context.window.scene != state.scene_ref:
            return {"CANCELLED"}
        visible = _visible.get(drag.region)
        if not visible or visible[-1] >= len(state.items):
            return {"CANCELLED"}
        at_edge = drag.at_edge(event.mouse_x, event.mouse_y, monotonic())
        # If the user previously scrolled away from the active item, prime Blender's
        # selection change so the first advance also scrolls when that item is next.
        if drag.edge_since is not None and state.index > visible[-1] and drag.last_row != visible[-1]:
            state.index = visible[-1]
        elif at_edge:
            if not drag.advance(state, visible[-1]):
                return {"CANCELLED"}
        else:
            return {"FINISHED"}
        for area in context.window.screen.areas:
            if area.type == "VIEW_3D":
                area.tag_redraw()
        return {"FINISHED"}
