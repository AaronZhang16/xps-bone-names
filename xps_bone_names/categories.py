"""Split an armature into linear segments and classify them before numbering."""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from typing import Any, Dict

from xps_bone_names.aliases import ALIASES, key
from xps_bone_names.i18n import tr

Bone = Dict[str, Any]
Bones = Dict[str, Bone]

UNCLASSIFIED = "未分类"
MAX_NAME_BYTES = 63  # Blender 2.80 bone and vertex group names, excluding the terminator.
CATEGORIES = {
    "skirt": tr("裙摆", "Skirt"),
    "skirt outer": tr("外层裙摆", "Outer Skirt"),
    "skirt inner": tr("内层裙摆", "Inner Skirt"),
    "tail": tr("尾巴", "Tail"),
    "head ribbon": tr("头部飘带", "Head Ribbon"),
    "arm ribbon": tr("手臂飘带", "Arm Ribbon"),
    "hair": tr("头发", "Hair"),
    "ear": tr("耳朵", "Ear"),
    "ornament": tr("挂饰", "Ornament"),
    "ribbon": tr("其他飘带", "Other Ribbon"),
    "coat": tr("外套", "Coat"),
    "cape": tr("披风", "Cape"),
    "wing": tr("翅膀", "Wing"),
}
PANELS = {"skirt", "skirt outer", "skirt inner", "coat", "cape"}

# Evaluate specific words before more general substrings (earring, ponytail).
JEWEL = re.compile(r"耳[环環飾饰]|earring|ピアス|イヤリング")
EAR = re.compile(r"耳|みみ|ミミ|^(?:left|right|[lr])?ears?(?:[lr]|\d|$)")
HAIR = re.compile(r"髪|髮|头发|頭發|前发|后发|後髮|发丝|马尾|馬尾|ツインテ|ポニテ|ponytail|pigtail|twintail|hair|bangs")
TAIL = re.compile(r"尾|しっぽ|シッポ|テール|^(?:left|right|[lr])?tail|foxtail|cattail")
RIBBON = re.compile(r"飘带|飄帶|丝带|緞帶|リボン|ribbon|streamer|armtape|^带\d*$|^帶\d*$")
HEAD_DECOR = re.compile(r"头饰|頭飾|髪飾|发饰|髮飾|hairac|hairpin|headband|headdress")
ORNAMENT = re.compile(r"挂饰|掛飾|装饰|飾り|ペンダント|pendant|ornament|backorn|jade|jewel|tassel|charm|accessory")
SKIRT = re.compile(r"スカート|裙|skirt")
BACK_PANEL = re.compile(r"(?:后|後|back|rear)q\d")
HELPER = re.compile(r"錘|锤|ダミー|dummy|end$|tip$|先$|rigidbody|^mmd(?:helper|shadow)")


def custom_category(value: str) -> str:
    """Normalize one accessory prefix. Directions and numbering come from the planner."""
    if ":" in value or any(not char.isprintable() and not char.isspace() for char in value):
        raise ValueError(
            tr("自定义类别不能包含冒号或控制字符", "Remove colons and control characters from the custom category")
        )
    name = " ".join(value.split()).lower()
    if not name:
        raise ValueError(tr("请输入自定义类别", "Enter a custom category"))
    if name in {"keep", "auto", "custom"}:
        raise ValueError(tr("自定义类别不能使用保留字 ", "Reserved category name  ") + name)
    if name in CATEGORIES:
        raise ValueError(
            tr("已有该类别，请直接选择「{}」", "Choose the existing category “{}” instead").format(CATEGORIES[name])
        )
    if re.search(r"\b(left|right|center)\b", name):
        raise ValueError(
            tr(
                "方向由插件自动添加，请从类别名中去掉 left、right 或 center",
                "Remove left, right or center. Direction is added automatically",
            )
        )
    return name


@dataclass
class Segment:
    """The list contains only bones that will participate in sequential numbering."""

    bones: list[Bone]
    category: str
    region: str
    manual: bool


def _labels(bone: Bone) -> list[str]:
    return [key(name) for name in (bone["name"], bone.get("jp"), bone.get("en")) if name]


def _attachment(first: Bone, rows: Bones) -> str:
    """Follow intermediate helpers to the nearest known attachment, not the scene root."""
    parent = first.get("parent", "")
    seen = set()
    while parent and parent not in seen:
        seen.add(parent)
        node = rows.get(parent, {"name": parent})
        for label in _labels(node):
            canonical = ALIASES.get(label, label)
            if canonical.startswith("head ") or label in ("頭", "头", "head", "neck"):
                return "head"
            if canonical.startswith("arm ") or label in ("upperarm", "wrist", "arm"):
                return "arm"
            if canonical.startswith("leg ") or label in ("leg", "thigh"):
                return "leg"
            if canonical in ("pelvis", "root hips", "腰", "hip", "waist"):
                return "hips"
            if canonical.startswith("spine") or label in ("torso", "胸"):
                return "torso"
        parent = node.get("parent", "")
    return ""


def _paths(rows: Bones) -> Iterator[list[Bone]]:
    """Stop at anatomical joints and forks. Physics weights must not create false forks."""
    available: Bones = {}
    for name, bone in rows.items():
        if bone["reason"] != UNCLASSIFIED:
            continue
        if not bone.get("weight") and any(HELPER.search(label) for label in _labels(bone)):
            bone["reason"] = "末端或物理辅助骨"
            continue
        available[name] = bone
    children: dict[str, list[str]] = defaultdict(list)
    for name, bone in available.items():
        children[bone.get("parent", "")].append(name)
    for name in sorted(available):
        parent = available[name].get("parent", "")
        if parent in available and len(children[parent]) == 1:
            continue
        path = [available[name]]
        while len(children[name]) == 1:
            name = children[name][0]
            path.append(available[name])
        yield path


def _infer(bones: list[Bone], region: str, repeated: set[str]) -> tuple[str, str]:
    """Use material mass across the entire chain, ignoring generic labels on their own."""
    votes: Counter[str] = Counter()
    for bone in bones:
        for label, mass in bone.get("materials", {}).items():
            votes[key(label)] += mass
    total = sum(votes.values())
    labels = [word for bone in bones for word in _labels(bone)]

    def named(pattern: re.Pattern[str]) -> bool:
        return any(pattern.search(word) for word in labels)

    def dominant(pattern: re.Pattern[str]) -> bool:
        return total > 0 and sum(mass for name, mass in votes.items() if pattern.search(name)) >= 0.5 * total

    if named(JEWEL) or dominant(JEWEL):
        return "ornament", "耳饰"
    if region in ("head", "") and (named(EAR) or dominant(EAR)):
        return "ear", "耳部名称或材质"
    if region in ("hips", "") and not (named(HAIR) or dominant(HAIR)) and (dominant(TAIL) or named(TAIL)):
        return "tail", "尾部材质或名称"
    if named(RIBBON) or dominant(RIBBON):
        kind = {"arm": "arm ribbon", "head": "head ribbon"}.get(region, "ribbon")
        return kind, "飘带材质或名称"
    if named(ORNAMENT) or dominant(ORNAMENT):
        return "ornament", "挂饰名称或材质"
    if region == "head":
        if dominant(HEAD_DECOR) or named(HEAD_DECOR):
            if len(bones) >= 5:
                return "head ribbon", "头饰材质长链，复核"
            return "ornament", "头部装饰"
        if named(HAIR) or dominant(HAIR):
            return "hair", "头发名称或材质"
        # A preprocessor may merge all material slots into a texture atlas.
        if len(bones) >= 5 and any(re.match(r"^(?:左|右|[lr])?td\d", word) for word in labels):
            return "head ribbon", "头部带状链，复核"
        if len(bones) >= 2 and any(re.match(r"^(?:左|右|[lr])?c?f\d", word) for word in labels):
            return "hair", "头部缩写链，复核"
        return "", "头部附件，类别待定"
    if region == "arm" and any(re.match(r"^(?:左|右|[lr])?wd\d", word) for word in labels):
        return "arm ribbon", "手臂带状链，复核"
    if region == "" and (named(HAIR) or dominant(HAIR)):
        return "hair", "头发名称或材质"
    if region in ("hips", "", "leg"):
        if dominant(SKIRT):
            return "skirt", "裙摆材质"
        if region == "hips" and len(bones) >= 2 and named(BACK_PANEL):
            return "skirt", "腰部后摆，复核"
        if named(SKIRT):
            # Reused English templates need independent support at the hips.
            trusted = any(SKIRT.search(label) and label not in repeated for label in labels)
            if not trusted and (region != "hips" or len(bones) < 2):
                return "", "重复裙名，缺少腰部依据"
            return "skirt", "裙摆名称" if trusted else "腰部重复裙名，复核"
    return "", UNCLASSIFIED


def classify(rows: Bones, overrides: Mapping[str, str]) -> list[Segment]:
    """Assign a stable segment ID even to unknown chains, so one click can reclassify them."""
    english = Counter(key(row["en"]) for row in rows.values() if row.get("en"))
    repeated = {label for label, count in english.items() if count > 1}
    result = []
    for path in _paths(rows):
        root = path[0]["name"]
        region = _attachment(path[0], rows)
        choices = set()
        for row in path:
            if row["name"] in overrides:
                choice = overrides[row["name"]]
                choices.add(choice if choice in CATEGORIES or choice == "keep" else custom_category(choice))
        if len(choices) > 1:
            raise ValueError(
                tr("同一条骨链指定了多个类别  ", "Multiple categories assigned to the same chain  ") + root
            )
        manual = bool(choices)
        # Bridges keep the path connected but do not consume deforming segment letters.
        weighted = [bone for bone in path if bone.get("weight", 1) > 0]
        active = weighted or path
        if manual:
            kind = choices.pop()
            reason = "手动指定"
        elif not weighted:
            kind, reason = "", "整链无直接权重，保留原名"
        else:
            kind, reason = _infer(active, region, repeated)
        for row in path:
            row.update(segment=root, category=kind, manual=manual, reason=reason)
            if row.get("weight") == 0 and active is not path:
                row["reason"] = "无直接权重，保留原名"
        # Keep long, unlabeled hip chains for a final geometry check in the character frame.
        if (kind and kind != "keep") or (not kind and region == "hips" and len(weighted) >= 6):
            result.append(Segment(active, kind, region, manual))
    return result
