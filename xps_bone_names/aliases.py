"""XPS body names and the Japanese, Chinese and English labels they match."""

from __future__ import annotations

import re
import unicodedata

# Add synonyms to the right. Canonical XPS names also match themselves.
BODY_NAMES = {
    "root ground": ("全ての親", "全親", "全母", "root", "motherbone"),
    "root hips": ("センター", "中心", "center", "centre", "hips"),
    "pelvis": ("下半身", "lower body", "骨盆"),
    "spine lower": ("上半身", "upper body", "上半身1"),
    "spine upper": ("上半身2", "upper body 2", "chest"),
    "head neck lower": ("首", "脖子", "neck"),
    "head neck upper": ("頭", "头", "head"),
}

PAIRED_NAMES = {
    "arm {side} shoulder 1": ("肩", "shoulder", "clavicle"),
    "arm {side} shoulder 2": ("腕", "上臂", "arm", "upperarm"),
    "arm {side} elbow": ("ひじ", "肘", "elbow", "forearm", "lowerarm"),
    "arm {side} wrist": ("手首", "手腕", "wrist", "hand"),
    "leg {side} thigh": ("足", "大腿", "leg", "thigh", "upperleg"),
    "leg {side} knee": ("ひざ", "膝", "膝盖", "knee", "calf", "lowerleg", "shin"),
    "leg {side} ankle": ("足首", "脚踝", "ankle", "foot"),
    "leg {side} toes": ("つま先", "爪先", "脚尖", "toe", "toes"),
    "head eyeball {side}": ("目", "眼", "eye", "eyeball"),
}

# English thumb numbering varies between rigs. Avoid assuming the first segment.
FINGER_NAMES = {
    1: ("親指", "拇指"),
    2: ("人指", "人差指", "人差し指", "食指", "index"),
    3: ("中指", "middle"),
    4: ("薬指", "无名指", "ring"),
    5: ("小指", "little", "pinky"),
}


def key(name: str) -> str:
    """Normalize character width, case and separators for lookup only."""
    return re.sub(r"[\s._-]+", "", unicodedata.normalize("NFKC", name).casefold())


def _build_aliases() -> dict[str, str]:
    aliases: dict[str, str] = {}

    def add(target: str, *names: str) -> None:
        for name in (target, *names):
            aliases[key(name)] = target

    for target, labels in BODY_NAMES.items():
        add(target, *labels)

    for side, marker, short in (("left", "左", "l"), ("right", "右", "r")):
        for template, labels in PAIRED_NAMES.items():
            for label in labels:
                add(
                    template.format(side=side),
                    marker + label,
                    label + short,
                    side + label,
                    label + side,
                    short + label,
                )

        for finger, labels in FINGER_NAMES.items():
            first = 0 if finger == 1 else 1
            for index, segment in enumerate("abc", start=first):
                for label in labels:
                    stem = f"{label}{index}"
                    add(f"arm {side} finger {finger}{segment}", marker + stem, stem + short, side + stem)

    return aliases


ALIASES = _build_aliases()
