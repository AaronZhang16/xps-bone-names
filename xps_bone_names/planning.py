"""Plan XPS bone names from rest-space geometry without changing the source rig."""

from __future__ import annotations

import math
import re
from collections import Counter, defaultdict
from collections.abc import Iterable, Iterator, Mapping, Set
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any, NamedTuple, Sequence

from xps_bone_names.aliases import ALIASES, key
from xps_bone_names.categories import MAX_NAME_BYTES, PANELS, UNCLASSIFIED, Bones, Segment, classify
from xps_bone_names.categories import Bone as Bone
from xps_bone_names.i18n import tr

SPECIAL = re.compile(r"捩|ねじ|捻|twist|^[左右](?:足|ひざ|膝|足首)d$|ik|補助|辅助|cancel|キャンセル|足先ex")
LEG_DRIVER = re.compile(r"^[左右](?:足|ひざ|膝|足首)d$")

MIN_RADIUS = 0.035  # All distances are normalized by hip-to-neck height.
ZONE_LIMITS = (60, 120)
CENTER_ANGLE = 7

Vector = Sequence[float]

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
    front_known: bool = True


@dataclass
class _Chain:
    bones: list[Bone]
    angle: float
    radius: float
    height: float
    notes: list[str]
    accessory_side: str = ""
    blocked: bool = False

    @property
    def zone(self) -> str:
        angle = abs(self.angle)
        if angle < ZONE_LIMITS[0]:
            return "front"
        return "side" if angle < ZONE_LIMITS[1] else "back"

    @property
    def side(self) -> str:
        if self.accessory_side:
            return self.accessory_side
        angle = abs(self.angle)
        if min(angle, 180 - angle) < CENTER_ANGLE:
            return "center"
        return "left" if self.angle > 0 else "right"


def _components(*vectors: Vector) -> Iterator[tuple[float, ...]]:
    """Reject incomplete coordinates before zip can silently truncate them."""
    if any(len(vector) != 3 for vector in vectors):
        raise ValueError(tr("骨骼坐标必须包含 XYZ 三个分量", "Bone coordinates must include all XYZ components"))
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
        raise ValueError(tr("关键点重合，无法建立角色坐标系", "Overlapping landmarks prevent axis detection"))
    return _scale(vector, 1 / length)


def _project_off(vector: Vector, axis: Vector) -> Vector:
    return _subtract(vector, _scale(axis, _dot(vector, axis)))


def _frame(known: Bones, forward: str) -> _Frame:
    """Find character axes from hips or shoulders, then resolve the front sign."""

    def position(name: str) -> Vector:
        if name not in known:
            raise ValueError(tr("缺少唯一的 ", "Missing or ambiguous bone  ") + name)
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
                raise ValueError(
                    tr(
                        "髋部、肩部或眼睛左右标记冲突，需复核",
                        "Check conflicting left and right labels on hips, shoulders or eyes",
                    )
                )

    def project(vector: Vector) -> Vector:
        return _project_off(_project_off(vector, up), lateral)

    if forward != "AUTO":
        sign = 1 if forward[0] == "+" else -1
        front = project(tuple(sign if forward[1] == axis else 0 for axis in "XYZ"))
        if _length(front) < 0.5:
            raise ValueError(tr("指定前方与骨架正面不符", "The forward axis conflicts with the armature orientation"))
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
        # Lateral pairing is still valid. Never guess a panel zone without a front cue.
        return _Frame(center, lateral, (0, 0, 0), up, height, False)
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


def _locate(bones: list[Bone], frame: _Frame, prefix: str) -> _Chain | None:
    """Assign a direction once per chain, even if its lower segments cross zones."""
    pivot = _subtract(_mean([bone["head"] for bone in bones[:2]]), frame.center)
    x, y = _dot(pivot, frame.left), _dot(pivot, frame.front)
    radius = math.hypot(x, y) / frame.height
    notes = []
    blocked = False
    centroids = [bone["centroid"] for bone in bones[:2] if bone.get("centroid") is not None]
    if centroids:
        offset = _subtract(_mean(centroids), frame.center)
        wx, wy = _dot(offset, frame.left), _dot(offset, frame.front)
        weighted_radius = math.hypot(wx, wy)
        if radius < MIN_RADIUS:
            x, y = wx, wy
            radius = weighted_radius / frame.height
            blocked = True
            notes.append("近中轴，改用权重中心")
        elif (
            weighted_radius > MIN_RADIUS * frame.height and x * wx + y * wy < 0.87 * math.hypot(x, y) * weighted_radius
        ):
            blocked = True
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
        blocked = True
        notes.append("根部高度异常")
    return _Chain(bones, angle, radius, height, notes, blocked=blocked)


def _match_cost(left: _Chain, right: _Chain) -> float:
    angle = abs(abs(left.angle) - abs(right.angle))
    radius = abs(left.radius - right.radius) / max(left.radius, right.radius, 1e-8)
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
        if prefix in PANELS:
            base = f"{prefix} {chain.side} {chain.zone} {number}"
        elif prefix == "tail":
            base = f"tail {number}"
        elif prefix == "arm ribbon":
            base = f"arm {chain.side} ribbon {number}"
        else:
            base = f"{prefix} {chain.side} {number}"
        for depth, bone in enumerate(chain.bones, 1):
            issues = notes if bone.get("weight") else [*notes, "无直接权重"]
            target = base + suffix(depth)
            if len(target.encode("utf-8")) > MAX_NAME_BYTES:
                raise ValueError(
                    tr(
                        "生成的骨名超过 {} 字节，请缩短自定义类别",
                        "Generated name exceeds {} bytes. Shorten the custom category",
                    ).format(MAX_NAME_BYTES)
                )
            bone.update(
                target=target,
                chain=base,
                depth=depth,
                angle=round(chain.angle, 2),
                status="review" if issues or "复核" in bone["reason"] else "candidate",
                reason=" / ".join([bone["reason"], *issues]),
            )


def _accessory(segment: Segment, frame: _Frame | None) -> _Chain:
    """Use lateral displacement, not a pelvic angular zone, for attachments near the midline."""
    bones = segment.bones
    if frame is None:
        # A tail does not need a front direction. Use explicit side labels for other attachments.
        labels = [text.casefold() for text in (bones[0]["name"], bones[0].get("jp", ""))]
        side = "center"
        for label in labels:
            if label.startswith(("左", "left")) or label.endswith((".l", "_l", "left")):
                side = "left"
            if label.startswith(("右", "right")) or label.endswith((".r", "_r", "right")):
                side = "right"
        return _Chain(bones, 0, 1, 0, ["缺少坐标系，复核方向"], "center" if segment.category == "tail" else side)
    start = _mean([row["head"] for row in bones[:2]])
    pivot = _scale(_subtract(start, frame.center), 1 / frame.height)
    x, y = _dot(pivot, frame.left), _dot(pivot, frame.front)
    side = "center"
    if segment.category != "tail":
        if abs(x) < 0.009:
            average = _mean([row["head"] for row in bones])
            x = _dot(_subtract(average, frame.center), frame.left) / frame.height
        if segment.category == "wing" and abs(x) < 0.009:
            # A pair of single-joint wings can share a pivot on the spine.
            for point in (bones[-1].get("centroid"), bones[-1].get("tail")):
                if point is not None:
                    x = _dot(_subtract(point, frame.center), frame.left) / frame.height
                    if abs(x) >= 0.009:
                        break
        if abs(x) >= 0.009:
            side = "left" if x > 0 else "right"
    angle = math.degrees(math.atan2(x, y))
    return _Chain(bones, angle, math.hypot(x, y), _dot(pivot, frame.up), [], side)


def _trailing_tail(segment: Segment, frame: _Frame) -> bool:
    """Recover a strongly trailing midline chain when material names were lost."""
    if segment.manual or segment.region != "hips" or len(segment.bones) < 6:
        return False
    if segment.category not in ("", "skirt") or segment.bones[0]["reason"] == "裙摆材质":
        return False
    points = [_scale(_subtract(row["head"], frame.center), 1 / frame.height) for row in segment.bones]
    start = points[0]
    offsets = [-_dot(point, frame.front) for point in points]
    # Require a near-horizontal departure, then sustained motion away from the back.
    return (
        abs(_dot(start, frame.left)) < 0.06
        and abs(_dot(start, frame.up)) < 0.35
        and offsets[0] > 0.04
        and offsets[2] - offsets[0] > abs(_dot(_subtract(points[2], start), frame.up))
        and offsets[-1] - offsets[0] > 0.35
        and max(abs(_dot(point, frame.left)) for point in points) < 0.18
    )


def _name_segments(segments: list[Segment], frame: _Frame | None) -> None:
    """Reserve numbering slots only for surviving candidates in the same class and zone."""
    groups: dict[tuple[str, str], dict[str, list[_Chain]]] = defaultdict(lambda: defaultdict(list))
    for segment in segments:
        kind = segment.category
        if frame and frame.front_known and _trailing_tail(segment, frame):
            kind = "tail"
            for bone in segment.bones:
                bone.update(category=kind, reason="腰后中轴长链向后延伸，复核")
        if not kind:
            continue
        if kind in PANELS:
            if frame is None or not frame.front_known:
                continue
            chain = _locate(segment.bones, frame, kind)
            if chain is None:
                continue
            if not segment.manual and chain.blocked:
                for bone in chain.bones:
                    bone["reason"] = " / ".join(chain.notes)
                continue
            groups[kind, chain.zone][chain.side].append(chain)
        else:
            accessory = _accessory(segment, frame)
            groups[kind, ""][accessory.side].append(accessory)

    for (kind, _zone), sides in groups.items():
        for bucket in sides.values():
            if kind not in PANELS:
                # Long streamers precede short ties. Quantization stabilizes mirror order.
                bucket.sort(
                    key=lambda c: (
                        -len(c.bones),
                        -round(c.height, 4),
                        round(c.radius, 4),
                        round(abs(c.angle), 2),
                        c.bones[0]["name"],
                    )
                )
                continue
            bucket.sort(key=lambda item: (abs(item.angle), item.radius, item.bones[0]["name"]))
            for first, second in zip(bucket, bucket[1:]):
                if abs(abs(first.angle) - abs(second.angle)) < 3:
                    first.blocked = second.blocked = True
                    first.notes.append("同向多链，检查层次")
                    second.notes.append("同向多链，检查层次")
            keep = []
            for panel in bucket:
                if panel.blocked and not panel.bones[0]["manual"]:
                    for bone in panel.bones:
                        bone["reason"] = "同向多链，检查层次"
                else:
                    keep.append(panel)
            bucket[:] = keep
        for number, pair in enumerate(_align(sides["left"], sides["right"]), 1):
            _name_pair(pair, number, kind)
        for number, center in enumerate(sides["center"], 1):
            _name_pair([center], number, kind)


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
    overrides: Mapping[str, str] | None = None,
) -> NamingPlan:
    """Generate editable XPS names without modifying the input records.

    Args:
        records: Bones with unique source names, rest positions and parent names.
        selected: Each selected bone designates its entire linear chain.
        forward: AUTO or a signed armature-local axis such as -Y.
        prefix: Built-in category or custom accessory prefix for selected chains.
        overrides: Per-chain category overrides keyed by any member, including "keep".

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
            "segment": "",
            "category": "",
            "manual": False,
            "depth": None,
        }
        for record in records
    }
    known = _body_matches(rows)
    choices = dict(overrides or {})
    if selected:
        choices.update(dict.fromkeys(selected, prefix))
    segments = classify(rows, choices)
    warnings: list[str] = []
    summary: dict[str, Any] = {"schema": 2, "forward_setting": forward, "prefix": prefix, "warnings": warnings}
    if segments:
        frame = None
        try:
            frame = _frame(known, forward)
        except ValueError as error:
            warnings.append(str(error))
        else:
            summary["frame"] = {"center": frame.center, "left": frame.left, "front": frame.front, "up": frame.up}
            if not frame.front_known and any(s.category in PANELS for s in segments):
                warnings.append(
                    tr(
                        "脚尖与眼部朝向缺失或冲突，请指定骨架局部前方",
                        "Cannot infer forward from toes or eyes. Set the forward axis",
                    )
                )
        if warnings:
            for segment in segments:
                if segment.category in PANELS:
                    for bone in segment.bones:
                        bone["reason"] = warnings[0]
        _name_segments(segments, frame)
    else:
        warnings.append(
            tr(
                "未识别附件，可在姿态模式选一节指定整链类别",
                "No accessories detected. Select a bone in Pose Mode to classify its chain",
            )
        )
    proposed = _resolve_targets(rows)
    summary["categories"] = dict(Counter(row["category"] for row in rows.values() if row["chain"] and row["target"]))
    summary.update(total=len(rows), proposed=proposed, review=sum(row["status"] == "review" for row in rows.values()))
    return {"summary": summary, "bones": list(rows.values())}
