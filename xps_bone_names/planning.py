"""Plan XPS bone names from rest-space geometry without changing the source rig."""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator, Set
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, Dict, NamedTuple, Sequence

from xps_bone_names.aliases import ALIASES, key

SKIRT = re.compile(r"スカート|裙|skirt", re.IGNORECASE)
SPECIAL = re.compile(r"捩|ねじ|捻|twist|^[左右](?:足|ひざ|膝|足首)d$|ik|補助|辅助|cancel|キャンセル|足先ex")
LEG_DRIVER = re.compile(r"^[左右](?:足|ひざ|膝|足首)d$")
UNCLASSIFIED = "未分类"
MIN_RADIUS = 0.035  # All distances are normalized by hip-to-neck height.
ZONE_LIMITS = (60, 120)
CENTER_ANGLE = 7

Vector = Sequence[float]
Bone = Dict[str, Any]
Bones = Dict[str, Bone]

if TYPE_CHECKING:
    # Blender 2.80 ships Python 3.7, which has no typing.TypedDict.
    from typing import TypedDict

    class NamingPlan(TypedDict):
        """Preview rows in input order, with frame details and warnings."""

        summary: dict[str, Any]
        bones: list[Bone]


class _Frame(NamedTuple):
    center: Vector
    left: Vector
    front: Vector
    up: Vector
    height: float


@dataclass
class _Chain:
    bones: list[Bone]
    angle: float
    radius: float
    height: float
    notes: list[str]

    @property
    def zone(self) -> str:
        angle = abs(self.angle)
        if angle < ZONE_LIMITS[0]:
            return "front"
        return "side" if angle < ZONE_LIMITS[1] else "back"

    @property
    def side(self) -> str:
        angle = abs(self.angle)
        if min(angle, 180 - angle) < CENTER_ANGLE:
            return "center"
        return "left" if self.angle > 0 else "right"


def _components(*vectors: Vector) -> Iterator[tuple[float, ...]]:
    """Reject incomplete coordinates before zip can silently truncate them."""
    if any(len(vector) != 3 for vector in vectors):
        raise ValueError("骨骼坐标必须包含 XYZ 三个分量")
    return zip(*vectors)


def _dot(first: Vector, second: Vector) -> float:
    return sum(x * y for x, y in _components(first, second))


def _subtract(first: Vector, second: Vector) -> Vector:
    return tuple(x - y for x, y in _components(first, second))


def _scale(vector: Vector, factor: float) -> Vector:
    return tuple(x * factor for x in vector)


def _length(vector: Vector) -> float:
    return math.sqrt(_dot(vector, vector))


def _mean(vectors: Sequence[Vector]) -> Vector:
    return tuple(sum(column) / len(vectors) for column in _components(*vectors))


def _unit(vector: Vector) -> Vector:
    length = _length(vector)
    if length < 1e-8:
        raise ValueError("关键点重合，无法建立角色坐标系")
    return _scale(vector, 1 / length)


def _project_off(vector: Vector, axis: Vector) -> Vector:
    return _subtract(vector, _scale(axis, _dot(vector, axis)))


def _frame(known: Bones, forward: str) -> _Frame:
    """Find character axes from hips or shoulders, then resolve the front sign."""

    def position(name: str) -> Vector:
        if name not in known:
            raise ValueError("缺少唯一的 " + name)
        head: Vector = known[name]["head"]
        return head

    if "leg left thigh" in known and "leg right thigh" in known:
        left, right = position("leg left thigh"), position("leg right thigh")
        center = _mean([left, right])
    else:
        center = position("pelvis")
        left, right = position("arm left shoulder 2"), position("arm right shoulder 2")

    top = position("head neck lower" if "head neck lower" in known else "head neck upper")
    height = _length(_subtract(top, center))
    up = _unit(_subtract(top, center))
    lateral = _unit(_project_off(_subtract(left, right), up))
    for pattern in ("arm {} shoulder 2", "head eyeball {}"):
        left_name, right_name = pattern.format("left"), pattern.format("right")
        if left_name in known and right_name in known:
            span = _subtract(position(left_name), position(right_name))
            if _length(span) > 1e-7 and _dot(_unit(span), lateral) < 0.45:
                raise ValueError("髋部、肩部或眼睛左右标记冲突，需复核")

    def project(vector: Vector) -> Vector:
        return _project_off(_project_off(vector, up), lateral)

    if forward != "AUTO":
        sign = 1 if forward[0] == "+" else -1
        front = project(tuple(sign if forward[1] == axis else 0 for axis in "XYZ"))
        if _length(front) < 0.5:
            raise ValueError("指定前方与骨架正面不符")
        return _Frame(center, lateral, _unit(front), up, height)

    offsets = []
    for side in ("left", "right"):
        ankle, toes = f"leg {side} ankle", f"leg {side} toes"
        if ankle in known and toes in known:
            offsets.append(project(_subtract(position(toes), position(ankle))))
    if {"head eyeball left", "head eyeball right", "head neck upper"} <= known.keys():
        eyes = _mean([position("head eyeball left"), position("head eyeball right")])
        offsets.append(project(_subtract(eyes, position("head neck upper"))))

    cues = [_unit(vector) for vector in offsets if _length(vector) > height * 0.015]
    if not cues or any(_dot(cue, cues[0]) < 0 for cue in cues):
        raise ValueError("脚尖与眼部朝向缺失或冲突，请指定骨架局部前方")
    return _Frame(center, lateral, _unit(_mean(cues)), up, height)


def _body_matches(rows: Bones) -> Bones:
    """Reserve uncertain or duplicate body matches for manual review."""
    candidates: dict[str, list[Bone]] = defaultdict(list)
    has_leg_driver = False
    for name, row in rows.items():
        localized = [name, row.get("jp", "")]
        if any(LEG_DRIVER.search(key(label)) for label in localized):
            has_leg_driver = True
        tokens = {key(label) for label in [*localized, row.get("en", "")] if label}
        options = {ALIASES[token] for token in tokens if token in ALIASES}
        if any(SPECIAL.search(token) for token in tokens):
            row["reason"] = "IK、D 骨、扭转或辅助骨，复核传动"
        elif len(options) > 1:
            row["reason"] = "名称证据冲突"
        elif options:
            candidates[options.pop()].append(row)

    known = {}
    for target, matches in candidates.items():
        if len(matches) > 1:
            for row in matches:
                row["reason"] = "人体候选重复 " + target
            continue
        row = matches[0]
        known[target] = row
        row.update(target=target, status="candidate", reason="人体别名")
        if has_leg_driver and target.startswith("leg "):
            row.update(status="review", reason="存在 D 链，复核实际权重")
    return known


def _is_skirt(row: Bone) -> bool:
    labels = (row["name"], row.get("jp", ""), row.get("en", ""))
    if any(SKIRT.search(label) for label in labels):
        return True
    weights: dict[str, float] = row.get("materials", {})
    skirt_weight = sum(weight for name, weight in weights.items() if SKIRT.search(name))
    return skirt_weight / max(sum(weights.values()), 1e-8) >= 0.65


def _chains(cloth: Bones) -> Iterator[list[Bone]]:
    """Split branches at common hubs without assigning the hub to either chain."""
    children: dict[str, list[str]] = defaultdict(list)
    for name, row in cloth.items():
        children[row["parent"]].append(name)
    roots = sorted(name for name, row in cloth.items() if row["parent"] not in cloth)
    for name in roots:
        chain = [cloth[name]]
        while len(children[name]) == 1:
            name = children[name][0]
            chain.append(cloth[name])
        if children[name]:
            for row in chain:
                row["reason"] = "分叉或公共父骨，复核"
            roots.extend(sorted(children[name]))
        else:
            yield chain


def _locate(bones: list[Bone], frame: _Frame, prefix: str) -> _Chain | None:
    """Assign a direction once per chain, even if its lower segments cross zones."""
    pivot = _subtract(_mean([bone["head"] for bone in bones[:2]]), frame.center)
    x, y = _dot(pivot, frame.left), _dot(pivot, frame.front)
    radius = math.hypot(x, y) / frame.height
    notes = []
    centroids = [bone["centroid"] for bone in bones[:2] if bone.get("centroid") is not None]
    if centroids:
        offset = _subtract(_mean(centroids), frame.center)
        wx, wy = _dot(offset, frame.left), _dot(offset, frame.front)
        weighted_radius = math.hypot(wx, wy)
        if radius < MIN_RADIUS:
            x, y = wx, wy
            radius = weighted_radius / frame.height
            notes.append("近中轴，改用权重中心")
        elif (
            weighted_radius > MIN_RADIUS * frame.height and x * wx + y * wy < 0.87 * math.hypot(x, y) * weighted_radius
        ):
            notes.append("权重与骨位方向不一致")
    if radius < MIN_RADIUS:
        for bone in bones:
            bone["reason"] = "距中轴太近，方位未知"
        return None

    angle = math.degrees(math.atan2(x, y))
    if any(abs(abs(angle) - limit) < 2 for limit in (CENTER_ANGLE, *ZONE_LIMITS, 180 - CENTER_ANGLE)):
        notes.append("角度接近分界")
    if len(bones) == 1:
        notes.append("单节或链不完整")
    elif _dot(_subtract(bones[0]["head"], bones[-1]["head"]), frame.up) < 0.02 * frame.height:
        notes.append("非下垂链")
    height = _dot(pivot, frame.up) / frame.height
    if prefix.startswith("skirt") and not -0.55 <= height <= 0.5:
        notes.append("根部高度异常")
    return _Chain(bones, angle, radius, height, notes)


def _match_cost(left: _Chain, right: _Chain) -> float:
    angle = abs(abs(left.angle) - abs(right.angle))
    radius = abs(left.radius - right.radius) / max(left.radius, right.radius)
    height = abs(left.height - right.height)
    if angle >= 16 or radius >= 0.45 or height >= 0.20:
        return math.inf
    return angle / 10 + radius * 3 + height * 4 + 0.2 * abs(len(left.bones) - len(right.bones))


def _align(left: list[_Chain], right: list[_Chain]) -> list[list[_Chain]]:
    """Match in angular order. Skipping one chain costs one slot on its side."""
    costs = {(0, 0): 0.0}
    previous: dict[tuple[int, int], tuple[int, int]] = {}
    for i in range(len(left) + 1):
        for j in range(len(right) + 1):
            if not (i or j):
                continue
            choices = []
            if i:
                choices.append((costs[i - 1, j] + 1, (i - 1, j)))
            if j:
                choices.append((costs[i, j - 1] + 1, (i, j - 1)))
            if i and j:
                cost = _match_cost(left[i - 1], right[j - 1])
                if cost < 2:
                    choices.append((costs[i - 1, j - 1] + cost, (i - 1, j - 1)))
            costs[i, j], previous[i, j] = min(choices)

    pairs = []
    i, j = len(left), len(right)
    while i or j:
        start_left, start_right = previous[i, j]
        pairs.append(left[start_left:i] + right[start_right:j])
        i, j = start_left, start_right
    return list(reversed(pairs))


def suffix(index: int) -> str:
    """Convert a one-based segment number to a, b, ..., z, aa, ab, ... ."""
    label = ""
    while index > 0:
        index, remainder = divmod(index - 1, 26)
        label = chr(ord("a") + remainder) + label
    return label


def _name_pair(pair: list[_Chain], number: int, prefix: str) -> None:
    for chain in pair:
        notes = chain.notes.copy()
        if len(pair) == 1 and chain.side != "center":
            notes.append("无可靠镜像")
        if len(pair) == 2 and len(pair[0].bones) != len(pair[1].bones):
            notes.append("两侧节数不同")
        base = f"{prefix} {chain.side} {chain.zone} {number}"
        for depth, bone in enumerate(chain.bones, 1):
            issues = notes if bone.get("weight") else [*notes, "无直接权重"]
            bone.update(
                target=base + suffix(depth),
                chain=base,
                depth=depth,
                angle=round(chain.angle, 2),
                status="review" if issues else "candidate",
                reason=" / ".join([bone["reason"], *issues]),
            )


def _name_cloth(cloth: Bones, frame: _Frame, prefix: str) -> None:
    groups: dict[str, dict[str, list[_Chain]]] = defaultdict(lambda: defaultdict(list))
    for bones in _chains(cloth):
        chain = _locate(bones, frame, prefix)
        if chain:
            groups[chain.zone][chain.side].append(chain)

    for sides in groups.values():
        for bucket in sides.values():
            bucket.sort(key=lambda item: (abs(item.angle), item.radius, item.bones[0]["name"]))
            for first, second in zip(bucket, bucket[1:]):
                if abs(abs(first.angle) - abs(second.angle)) < 3:
                    first.notes.append("同向多链，检查层次")
                    second.notes.append("同向多链，检查层次")
        for number, pair in enumerate(_align(sides["left"], sides["right"]), 1):
            _name_pair(pair, number, prefix)
        for number, center in enumerate(sides["center"], 1):
            _name_pair([center], number, prefix)


def _resolve_targets(rows: Bones) -> int:
    """Drop conflicting targets before pairing names across the mirror plane."""
    counts = Counter(row["target"] for row in rows.values() if row["target"])
    for name, row in rows.items():
        target = row["target"]
        if not target:
            continue
        if counts[target] > 1 or (target in rows and not rows[target]["target"] and target != name):
            row.update(target="", status="review", reason="目标冲突 " + target)
    names = {row["target"]: name for name, row in rows.items() if row["target"]}
    for target, name in names.items():
        other = re.sub(r"\b(left|right)\b", lambda m: "left" if m.group() == "right" else "right", target)
        if target != other:
            rows[name]["mirror"] = names.get(other, "")
    return len(names)


def plan(
    records: Iterable[Bone],
    selected: Set[str] | None = None,
    forward: str = "AUTO",
    prefix: str = "skirt",
) -> NamingPlan:
    """Generate editable XPS names without modifying the input records.

    Args:
        records: Bones with unique source names, rest positions and parent names.
        selected: Explicit garment bones. None enables automatic skirt detection.
        forward: AUTO or a signed armature-local axis such as -Y.
        prefix: Garment name for this batch of chains.

    Returns:
        Summary and per-bone proposals. Ambiguous rows include a review reason.
    """
    rows = {
        record["name"]: {
            **record,
            "target": "",
            "status": "review",
            "reason": UNCLASSIFIED,
            "mirror": "",
            "angle": None,
            "chain": "",
            "depth": None,
        }
        for record in records
    }
    known = _body_matches(rows)
    cloth = {}
    for name, row in rows.items():
        if row["reason"] != UNCLASSIFIED:
            continue
        include = name in selected if selected is not None else _is_skirt(row)
        if include:
            cloth[name] = row
            row["reason"] = "选中" if selected is not None else "裙名或材质"

    warnings: list[str] = []
    summary: dict[str, Any] = {"schema": 1, "forward_setting": forward, "prefix": prefix, "warnings": warnings}
    if not cloth:
        warnings.append("选区内没有可处理的服装骨" if selected is not None else "未检测到裙摆，可手选完整骨链")
    else:
        try:
            frame = _frame(known, forward)
        except ValueError as error:
            warnings.append(str(error))
            for row in cloth.values():
                row["reason"] = str(error)
        else:
            summary["frame"] = {"center": frame.center, "left": frame.left, "front": frame.front, "up": frame.up}
            _name_cloth(cloth, frame, prefix)

    proposed = _resolve_targets(rows)
    summary.update(total=len(rows), proposed=proposed, review=sum(row["status"] == "review" for row in rows.values()))
    return {"summary": summary, "bones": list(rows.values())}
