"""Synthetic MMD-style rig with eight unnamed three-segment skirt chains."""

from math import cos, radians, sin
from typing import Tuple

import bpy
from bpy.types import Object

Point = Tuple[float, float, float]
ANGLES = (0, 35, 75, 135, 180, 225, 285, 325)
CHAINS = len(ANGLES)


def _point(angle: int, height: int) -> Point:
    """Return a point at one of four rings from waistband to hem."""
    radius = 0.185 + 0.055 * height
    return radius * sin(radians(angle)), -radius * cos(radians(angle)), 1.0 - 0.16 * height


def _make_rig() -> Object:
    context = bpy.context
    bpy.ops.object.select_all(action="DESELECT")
    data = bpy.data.armatures.new("DemoRig")
    rig = bpy.data.objects.new("DemoRig", data)
    context.collection.objects.link(rig)
    rig.select_set(True)
    context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode="EDIT")

    def add(name: str, head: Point, tail: Point, parent: str = "", connected: bool = False) -> None:
        bone = data.edit_bones.new(name)
        bone.head, bone.tail = head, tail
        if parent:
            bone.parent = data.edit_bones[parent]
            bone.use_connect = connected

    add("全ての親", (0, 0, 0), (0, 0, 0.1))
    add("センター", (0, 0, 0.88), (0, 0, 1), "全ての親")
    add("下半身", (0, 0, 1), (0, 0, 0.91), "センター")
    add("上半身", (0, 0, 1), (0, 0, 1.24), "センター")
    add("上半身2", (0, 0, 1.24), (0, 0, 1.46), "上半身", True)
    add("首", (0, 0, 1.46), (0, 0, 1.54), "上半身2", True)
    add("頭", (0, 0, 1.54), (0, 0, 1.76), "首", True)
    for side, sign in (("左", 1), ("右", -1)):
        add(side + "目", (0.034 * sign, -0.085, 1.655), (0.034 * sign, -0.12, 1.655), "頭")
        parent = "上半身2"
        for name, start, end in (("肩", 0.04, 0.18), ("腕", 0.18, 0.47), ("ひじ", 0.47, 0.71), ("手首", 0.71, 0.82)):
            add(side + name, (start * sign, 0, 1.43), (end * sign, 0, 1.43), parent, name != "肩")
            parent = side + name
        x = 0.1 * sign
        add(side + "足", (x, 0, 0.92), (x, -0.02, 0.49), "下半身")
        add(side + "ひざ", (x, -0.02, 0.49), (x, 0, 0.08), side + "足", True)
        add(side + "足首", (x, 0, 0.08), (x, -0.13, 0.03), side + "ひざ", True)
        add(side + "つま先", (x, -0.13, 0.03), (x, -0.20, 0.03), side + "足首", True)

    for chain, angle in enumerate(ANGLES):
        parent = "下半身"
        for segment in range(3):
            name = f"q{chain:02d}_{segment}"
            add(name, _point(angle, segment), _point(angle, segment + 1), parent, segment > 0)
            parent = name
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def make_fixture() -> Tuple[Object, Object]:
    """Build a weighted skirt in a rotated, translated and scaled local frame."""
    rig = _make_rig()
    mesh = bpy.data.meshes.new("DemoCloth")
    vertices = [_point(angle, ring) for ring in range(4) for angle in ANGLES]
    faces = []
    for index in range(3 * CHAINS):
        neighbor = index + 1 if (index + 1) % CHAINS else index + 1 - CHAINS
        faces.append((index, index + CHAINS, neighbor + CHAINS, neighbor))
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    skirt = bpy.data.objects.new("DemoCloth", mesh)
    bpy.context.collection.objects.link(skirt)
    mesh.materials.append(bpy.data.materials.new("スカート"))
    for chain in range(CHAINS):
        for segment in range(3):
            group = skirt.vertex_groups.new(name=f"q{chain:02d}_{segment}")
            # Adjacent segments share the two middle rings.
            start = segment * CHAINS + chain
            group.add([start], 1.0 if segment == 0 else 0.5, "REPLACE")
            group.add([start + CHAINS], 1.0 if segment == 2 else 0.5, "REPLACE")
    skirt.parent = rig
    skirt.modifiers.new("DemoArmature", "ARMATURE").object = rig
    skirt.shape_key_add(name="Basis")
    skirt.shape_key_add(name="Shape1")
    rig.rotation_euler.z = radians(53)
    rig.location = (1, 2, 3)
    rig.scale = (0.52, 0.52, 0.52)
    bpy.context.view_layer.update()
    return rig, skirt
