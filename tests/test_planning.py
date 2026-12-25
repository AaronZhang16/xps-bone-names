"""Fast naming checks that require neither Blender nor a character file."""

from __future__ import annotations

import math
import unittest
from copy import deepcopy

from xps_bone_names.aliases import ALIASES, key
from xps_bone_names.planning import Bone, plan, suffix


def _skeleton() -> list[Bone]:
    return [
        {"name": "左足", "head": (0.1, 0, 0)},
        {"name": "右足", "head": (-0.1, 0, 0)},
        {"name": "首", "head": (0, 0, 1)},
    ]


def _chain(label: str, angle: float) -> list[Bone]:
    radians = math.radians(angle)
    x = 0.2 * math.sin(radians)
    y = -0.2 * math.cos(radians)
    return [
        {
            "name": label + str(index),
            "head": (x, y, -0.1 * index),
            "parent": label + str(index - 1) if index else "下半身",
            "weight": 2.0,
            "materials": {"スカート": 2.0},
        }
        for index in range(3)
    ]


class NamingTests(unittest.TestCase):
    """Verify public naming behavior independently of Blender UI state."""

    def test_aliases(self) -> None:
        """Normalize several author conventions to the same label."""
        for source in ("左ひじ", "肘.L", "Elbow_L", "LeftForeArm"):
            with self.subTest(source=source):
                self.assertEqual(ALIASES[key(source)], "arm left elbow")
        self.assertEqual(ALIASES[key("左人指１")], "arm left finger 2a")

    def test_mirrored_chains(self) -> None:
        """A missing right counterpart must not shift the next pair."""
        bones = _skeleton() + _chain("a", 15) + _chain("b", 35) + _chain("c", -35)
        original = deepcopy(bones)
        rows = {row["name"]: row for row in plan(bones, forward="-Y")["bones"]}
        self.assertEqual(bones, original)
        self.assertEqual(rows["a0"]["status"], "review")
        self.assertEqual(rows["a0"]["mirror"], "")
        self.assertEqual(rows["b1"]["target"], "skirt left front 2b")
        self.assertEqual(rows["c1"]["target"], "skirt right front 2b")
        self.assertEqual(rows["b1"]["mirror"], "c1")
        shuffled = plan(reversed(bones), forward="-Y")
        self.assertEqual(rows, {row["name"]: row for row in shuffled["bones"]})

    def test_incomplete_coordinates(self) -> None:
        """Do not infer a direction from a truncated hip position."""
        bones = _skeleton() + _chain("a", 30)
        bones[0]["head"] = (0.1, 0)
        result = plan(bones, forward="-Y")
        self.assertIn("XYZ", result["summary"]["warnings"][0])
        self.assertFalse(result["bones"][-1]["target"])

    def test_close_chains(self) -> None:
        """Mark both members of each close pair for review."""
        bones = _skeleton() + _chain("a", 30) + _chain("b", 32) + _chain("c", 34)
        rows = {row["name"]: row for row in plan(bones, forward="-Y")["bones"]}
        for name in ("a0", "b0", "c0"):
            self.assertIn("同向多链", rows[name]["reason"])

    def test_missing_front(self) -> None:
        """Abstain when the rig supplies no front reference."""
        result = plan(_skeleton() + _chain("a", 30))
        self.assertTrue(result["summary"]["warnings"])
        self.assertFalse(result["bones"][-1]["target"])

    def test_duplicate_alias(self) -> None:
        """Two source bones cannot claim a single canonical name."""
        result = plan([{"name": "左ひじ"}, {"name": "Elbow.L"}])
        self.assertEqual(result["summary"]["proposed"], 0)

    def test_segment_names(self) -> None:
        """Long chains use letter suffixes beyond z."""
        self.assertEqual([suffix(i) for i in (1, 26, 27, 28)], ["a", "z", "aa", "ab"])


if __name__ == "__main__":
    unittest.main()
