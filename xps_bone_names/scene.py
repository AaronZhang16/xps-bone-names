"""Read an MMD rest skeleton and build a separate scene for the XPS exporter."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from pathlib import Path
from typing import Any
from uuid import uuid4

import bpy
from bpy.types import Bone, Object, Scene, VertexGroup
from mathutils import Vector

from xps_bone_names.i18n import tr
from xps_bone_names.text_map import validate_targets, write_pair

WEIGHT_EPSILON = 1e-6


def _bound_meshes(scene: Scene, rig: Object) -> list[Object]:
    return [
        obj
        for obj in scene.objects
        if obj.type == "MESH" and any(mod.type == "ARMATURE" and mod.object == rig for mod in obj.modifiers)
    ]


def absolute_path(value: str, library: Any = None) -> Path:
    """Never resolve an unsaved Blender-relative path against the working directory."""
    if value.startswith("//") and not (library or bpy.data.filepath):
        raise ValueError(tr("工程尚未保存，请选择绝对路径", "Choose an absolute path for an unsaved project"))
    path = Path(bpy.path.abspath(value, library=library))
    if not path.is_absolute():
        raise ValueError(tr("请选择完整的文件或目录路径", "Choose a full file or folder path"))
    return path


def _texture_directories(material: Any) -> Iterable[Path]:
    """Newer MMD Tools records PMX-relative texture names on the imported materials."""
    mmd = getattr(material, "mmd_material", None)
    if not mmd or not material.node_tree:
        return
    for kind, field in (
        ("base", "texture_rel_path"),
        ("sphere", "sphere_texture_rel_path"),
        ("toon", "toon_texture_rel_path"),
    ):
        relative = Path(getattr(mmd, field, "").replace("\\", "/"))
        node = material.node_tree.nodes.get("mmd_" + kind + "_tex")
        image = getattr(node, "image", None)
        if not image or not relative.parts or relative.is_absolute() or ".." in relative.parts:
            continue
        try:
            path = absolute_path(image.filepath, image.library)
        except ValueError:
            continue
        if len(path.parts) > len(relative.parts):
            parent = path.parents[len(relative.parts) - 1]
            if parent / relative == path:
                yield parent


def model_directory(rig: Object, scene: Scene) -> str:
    """Return a model-specific directory or let the user choose if it is uncertain."""
    obj = rig
    while obj:
        folder = obj.get("import_folder")
        if isinstance(folder, str) and folder:
            try:
                path = absolute_path(folder, obj.library)
                if path.is_dir():
                    return str(path)
            except (ValueError, OSError):
                pass
        obj = obj.parent

    # A shared texture directory alone is not evidence of the original model location.
    if not rig.parent:
        return ""
    materials = {slot.material for mesh in _bound_meshes(scene, rig) for slot in mesh.material_slots if slot.material}
    folders = {path for material in materials for path in _texture_directories(material)}
    if len(folders) == 1:
        directory = folders.pop()
        stem = rig.parent.name
        try:
            if Path(stem).name == stem and any((directory / (stem + ext)).is_file() for ext in (".pmx", ".pmd")):
                return str(directory)
        except OSError:
            # An unavailable texture share must not prevent the bone preview.
            return ""
    return ""


def _material_names(mesh: Object) -> dict[int, set[str]]:
    """Collect material votes for vertices shared by several faces."""
    slots = [slot.material.name if slot.material else "" for slot in mesh.material_slots]
    single = {slots[0] if len(slots) == 1 else ""}
    names: dict[int, set[str]] = defaultdict(set)
    if len(slots) > 1:
        for face in mesh.data.polygons:
            if face.material_index < len(slots):
                for index in face.vertices:
                    names[index].add(slots[face.material_index])
    return defaultdict(lambda: single, names)


def extract(rig: Object, scene: Scene) -> list[dict[str, Any]]:
    """Collect aliases, rest coordinates and direct weight evidence in armature space."""
    records: dict[str, dict[str, Any]] = {}
    for index, bone in enumerate(rig.data.bones):
        pose = rig.pose.bones.get(bone.name)
        metadata = getattr(pose, "mmd_bone", None)
        records[bone.name] = {
            "index": index,
            "name": bone.name,
            "jp": getattr(metadata, "name_j", ""),
            "en": getattr(metadata, "name_e", ""),
            "parent": bone.parent.name if bone.parent else "",
            "head": list(bone.head_local),
            "tail": list(bone.tail_local),
            "weight": 0.0,
            "centroid": None,
            "materials": {},
            "deform": bone.use_deform,
            "constraints": [constraint.type for constraint in pose.constraints] if pose else [],
        }

    weighted_positions: dict[str, Vector] = defaultdict(lambda: Vector((0, 0, 0)))
    inverse = rig.matrix_world.inverted()
    for mesh in _bound_meshes(scene, rig):
        groups = {group.index: group.name for group in mesh.vertex_groups if group.name in records}
        if not groups:
            continue
        transform = inverse @ mesh.matrix_world
        labels = _material_names(mesh)
        for vertex in mesh.data.vertices:
            position = transform @ vertex.co
            names = labels[vertex.index]
            for assignment in vertex.groups:
                name = groups.get(assignment.group)
                if not name or assignment.weight <= WEIGHT_EPSILON:
                    continue
                record = records[name]
                record["weight"] += assignment.weight
                weighted_positions[name] += position * assignment.weight
                votes = record["materials"]
                for material in names:
                    votes[material] = votes.get(material, 0) + assignment.weight / len(names)
    for name, position in weighted_positions.items():
        record = records[name]
        record["centroid"] = list(position / record["weight"])
    return list(records.values())


def _validate(rig: Object, meshes: list[Object], changes: dict[str, str]) -> None:
    if not meshes:
        raise ValueError(tr("未找到通过骨架修改器绑定的网格", "No mesh uses this armature in an Armature modifier"))
    if set(changes) != set(rig.data.bones.keys()):
        raise ValueError(tr("骨骼列表已变化，请重新预览", "The bone list changed. Preview the names again"))
    seen = validate_targets(changes)
    for mesh in meshes:
        for group in mesh.vertex_groups:
            if group.name not in changes and group.name.casefold() in seen:
                raise ValueError(
                    tr("{} 顶点组冲突  {}", "{} has a conflicting vertex group  {}").format(mesh.name, group.name)
                )


def _rename(items: Iterable[Bone | VertexGroup], changes: dict[str, str]) -> None:
    # Temporary names allow two bones to swap names without Blender adding .001.
    pending = [(item, changes[item.name]) for item in items if item.name in changes and changes[item.name] != item.name]
    for item, _ in pending:
        item.name = "tmp" + uuid4().hex
    for item, target in pending:
        item.name = target
        if item.name != target:
            raise ValueError(tr("名称冲突或过长  {}", "Name already used or too long  {}").format(target))


def _prepare_mesh(source: Object, copy: Object, rig: Object, changes: dict[str, str]) -> None:
    copy.parent = rig
    copy.matrix_parent_inverse = rig.matrix_world.inverted()
    copy.matrix_basis = source.matrix_world.copy()
    if copy.data.shape_keys:
        if copy.data.shape_keys == source.data.shape_keys:
            raise ValueError(
                tr("无法独立复制形态键  {}", "Could not make independent shape keys for {}").format(source.name)
            )
        copy.data.shape_keys.animation_data_clear()
    for index, slot in enumerate(source.material_slots):
        if slot.link == "OBJECT":
            copy.material_slots[index].link = "OBJECT"
            copy.material_slots[index].material = slot.material

    if not copy.vertex_groups:
        for group in source.vertex_groups:
            copy.vertex_groups.new(name=group.name)
    if copy.vertex_groups.keys() != source.vertex_groups.keys():
        raise ValueError(tr("顶点组复制失败  {}", "Could not copy vertex groups for {}").format(source.name))
    _rename(copy.vertex_groups, changes)
    if copy.vertex_groups.keys() != [changes.get(group.name, group.name) for group in source.vertex_groups]:
        raise ValueError(tr("顶点组命名检查失败  {}", "Vertex group names do not match on {}").format(source.name))
    copy.modifiers.new("Armature", "ARMATURE").object = rig


def create_copy(scene: Scene, rig: Object, changes: dict[str, str], directory: Path) -> tuple[Scene, Path, Path]:
    """Build and select an export copy, cleaning up partial copies on error.

    Args:
        scene: Source scene containing the selected armature.
        rig: Armature whose rest pose and hierarchy should be copied.
        changes: One target per original bone, including unchanged names.
        directory: Original model folder for the two text files.

    Returns:
        The new scene with the copied rig and meshes selected, then the two file paths.
    """
    meshes = _bound_meshes(scene, rig)
    _validate(rig, meshes, changes)
    output = bpy.data.scenes.new("XPS Export")
    objects: list[Object] = []
    blocks = []

    def duplicate(source: Object, pool: Any) -> Object:
        data = source.data.copy()
        blocks.append((pool, data))
        data.animation_data_clear()
        obj = bpy.data.objects.new(source.name + " XPS", data)
        objects.append(obj)
        output.collection.objects.link(obj)
        return obj

    try:
        armature = duplicate(rig, bpy.data.armatures)
        armature.matrix_world = rig.matrix_world.copy()
        armature.show_in_front = True
        armature.data.pose_position = "POSE"
        _rename(armature.data.bones, changes)
        for bone in rig.data.bones:
            copied = armature.data.bones[changes[bone.name]]
            expected_parent = changes[bone.parent.name] if bone.parent else ""
            if (copied.parent.name if copied.parent else "") != expected_parent:
                raise ValueError(tr("父骨检查失败  {}", "Parent bone mismatch for {}").format(bone.name))
        for mesh in meshes:
            _prepare_mesh(mesh, duplicate(mesh, bpy.data.meshes), armature, changes)
        layer = output.view_layers[0]
        layer.update()
        for obj in objects:
            obj.select_set(True, view_layer=layer)
        layer.objects.active = armature
        # The UI sorts by suggestion. The text files always follow the original rig.
        ordered = {bone.name: changes[bone.name] for bone in rig.data.bones}
        before, after = write_pair(directory, ordered)
        return output, before, after
    except Exception:
        bpy.data.scenes.remove(output)
        for obj in objects:
            bpy.data.objects.remove(obj, do_unlink=True)
        for pool, block in blocks:
            if block.users == 0:
                pool.remove(block)
        raise
