"""Regression tests for attachment-aware accessory names, using synthetic bones only."""

from __future__ import annotations

import unittest
from copy import deepcopy

from xps_bone_names import planning as pl
from xps_bone_names.categories import custom_category


def _body() -> list[pl.Bone]:
    return [
        {"name": "下半身", "parent": "", "head": (0, 0, 0)},
        {"name": "左足", "parent": "下半身", "head": (0.1, 0, 0)},
        {"name": "右足", "parent": "下半身", "head": (-0.1, 0, 0)},
        {"name": "上半身", "parent": "下半身", "head": (0, 0, 0.2)},
        {"name": "上半身2", "parent": "上半身", "head": (0, 0, 0.65)},
        {"name": "首", "parent": "上半身2", "head": (0, 0, 1)},
        {"name": "頭", "parent": "首", "head": (0, 0, 1.1)},
        {"name": "左腕", "parent": "上半身2", "head": (0.35, 0, 0.9)},
        {"name": "右腕", "parent": "上半身2", "head": (-0.35, 0, 0.9)},
    ]


def _chain(label: str, parent: str, root: tuple[float, float, float], material: str, count: int = 3) -> list[pl.Bone]:
    x, y, z = root
    return [
        {
            "name": f"{label}{index}",
            "parent": f"{label}{index - 1}" if index else parent,
            "head": (x, y, z - 0.075 * index),
            "weight": 2.0,
            "materials": {material: 2.0},
        }
        for index in range(count)
    ]


def _rows(records: list[pl.Bone], **options: object) -> dict[str, pl.Bone]:
    result = pl.plan(records, forward="-Y", **options)
    return {row["name"]: row for row in result["bones"]}


class CategoryTests(unittest.TestCase):
    """Test classes and chain names, independent of the preview UI."""

    def test_manual_wings_and_custom_pairs(self) -> None:
        """Pairs in different categories have independent numbers and mirror links."""
        records = _body()
        overrides = {}
        for marker, sign in (("L", 1), ("R", -1)):
            for group, category in (("A", "wing"), ("B", "  Aura   Flare "), ("C", "飘羽")):
                records += _chain(marker + group, "上半身2", (0.23 * sign, 0.14, 0.8), "etc")
                overrides[marker + group + "1"] = category
        rows = _rows(records, overrides=overrides)
        for group, prefix in (("A", "wing"), ("B", "aura flare"), ("C", "飘羽")):
            for n, suffix in enumerate("abc"):
                left, right = f"L{group}{n}", f"R{group}{n}"
                self.assertEqual(rows[left]["target"], f"{prefix} left 1{suffix}")
                self.assertEqual(rows[right]["target"], f"{prefix} right 1{suffix}")
                self.assertEqual(rows[left]["mirror"], right)
                self.assertEqual(rows[right]["mirror"], left)
        self.assertEqual(rows, _rows(list(reversed(records)), overrides=overrides))

    def test_custom_validation_and_byte_limit(self) -> None:
        """Check the complete UTF-8 target before the preview can be modified."""
        for invalid in (" ", "keep", "AUTO", "custom", "Wing", "left cuff", "x:y", "a\x00b"):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                custom_category(invalid)
        records = _body() + _chain("X", "上半身2", (0, 0.1, 0.7), "etc")
        name = "羽" * 17 + "ab"
        rows = _rows(records, selected={"X1"}, prefix=name)
        self.assertEqual(rows["X0"]["target"], name + " center 1a")
        with self.assertRaisesRegex(ValueError, "63"):
            _rows(records, selected={"X1"}, prefix=name + "c")

    def test_single_bone_wings_can_share_a_pivot(self) -> None:
        records = _body()
        for label, sign in (("A", 1), ("B", -1)):
            bone = _chain(label, "上半身2", (0, 0.1, 0.7), "etc", count=1)[0]
            bone["tail"] = (0.4 * sign, 0.2, 0.9)
            records.append(bone)
        rows = _rows(records, selected={"A0", "B0"}, prefix="wing")
        self.assertEqual(rows["A0"]["target"], "wing left 1a")
        self.assertEqual(rows["B0"]["target"], "wing right 1a")

    def test_tail_ignores_duplicate_skirt_label(self) -> None:
        """A copied English name must not turn a tail into another skirt panel."""
        tail = _chain("A", "下半身", (0, 0.22, 0.05), "尾")
        skirt = _chain("B", "下半身", (0.1, -0.18, 0), "スカート")
        for bone in tail + skirt:
            bone["en"] = "Skirt_0_1"
        rows = _rows(_body() + tail + skirt)
        for index, letter in enumerate("abc"):
            self.assertEqual(rows[f"A{index}"]["category"], "tail")
            self.assertEqual(rows[f"A{index}"]["target"], f"tail 1{letter}")
            self.assertEqual(rows[f"B{index}"]["category"], "skirt")
            self.assertEqual(rows[f"B{index}"]["target"], f"skirt left front 1{letter}")

    def test_ribbon_attachment_and_numbering(self) -> None:
        """Paired ribbons at different attachments have independent numbering."""
        records = _body()
        for marker, sign in (("左", 1), ("右", -1)):
            records += _chain(marker + "Td", "頭", (0.16 * sign, 0.07, 1.25), "头饰2", count=10)
            records += _chain(marker + "X", marker + "腕", (0.39 * sign, -0.04, 0.9), "带")
        records += _chain("ribbon", "下半身", (0.18, 0.08, 0.05), "ribbon")
        rows = _rows(records)
        for marker, side in (("左", "left"), ("右", "right")):
            for index, letter in enumerate("abcdefghij"):
                row = rows[f"{marker}Td{index}"]
                self.assertEqual(row["category"], "head ribbon")
                self.assertEqual(row["target"], f"head ribbon {side} 1{letter}")
            self.assertEqual(rows[marker + "X0"]["category"], "arm ribbon")
            self.assertEqual(rows[marker + "X0"]["target"], f"arm {side} ribbon 1a")
        self.assertEqual(rows["ribbon0"]["category"], "ribbon")

    def test_mixed_head_and_torso_accessories(self) -> None:
        """Hair branches, named ears and a chest pendant can coexist."""
        records = _body() + _chain("pendant", "上半身2", (0, -0.16, 0.74), "装饰")
        records += _chain("H", "頭", (0, 0.12, 1.26), "髪", count=1)
        for marker, sign in (("左", 1), ("右", -1)):
            records += _chain(marker + "Y", "H0", (0.12 * sign, 0.13, 1.19), "髪")
            records += _chain(marker + "耳", "頭", (0.2 * sign, -0.01, 1.24), "耳", count=2)
        rows = _rows(records)
        self.assertEqual(rows["pendant0"]["category"], "ornament")
        for marker in ("左", "右"):
            for suffix, expected in (("Y2", "hair"), ("耳0", "ear")):
                row = rows[marker + suffix]
                self.assertEqual(row["category"], expected)
                self.assertTrue(row["target"])

    def test_override_middle_segment_only_changes_its_chain(self) -> None:
        """A single correction propagates both ways but stops at the parent."""
        records = _body() + _chain("Q", "下半身", (0, 0.22, 0.05), "M03")
        records += _chain("S", "下半身", (0.1, -0.18, 0), "skirt")
        original = deepcopy(records)
        before = _rows(records)
        self.assertFalse(before["Q1"]["target"])
        after = _rows(records, overrides={"Q1": "tail"})
        self.assertEqual(records, original)
        for index, letter in enumerate("abc"):
            self.assertEqual(after[f"Q{index}"]["target"], f"tail 1{letter}")
            self.assertEqual(after[f"Q{index}"]["category"], "tail")
        for name in before:
            if not name.startswith("Q"):
                self.assertEqual(after[name]["target"], before[name]["target"], name)

    def test_body_names_win_over_materials(self) -> None:
        """Garment skin weights on ordinary joints do not rename those joints."""
        records = _body()
        for bone in records:
            bone.update(weight=1.0, materials={"裙": 1.0})
        rows = _rows(records)
        self.assertEqual(rows["左腕"]["target"], "arm left shoulder 2")
        self.assertEqual(rows["下半身"]["target"], "pelvis")
        self.assertEqual(rows["頭"]["target"], "head neck upper")

    def test_missing_forward_keeps_attachment_sides(self) -> None:
        """A missing front cue blocks skirt zones, not head or arm pairing."""
        records = _body() + _chain("A", "左腕", (0.32, -0.01, 0.88), "带")
        records += _chain("B", "下半身", (0.1, -0.2, 0), "skirt")
        rows = {r["name"]: r for r in pl.plan(records)["bones"]}
        self.assertEqual(rows["A1"]["target"], "arm left ribbon 1b")
        self.assertFalse(rows["B1"]["target"])

    def test_bridges_and_physics_helpers(self) -> None:
        """A zero-weight joint joins adjacent deform bones without consuming a letter."""
        bones = _chain("A", "下半身", (0, 0.2, 0), "尾", count=4)
        bones[1].update(weight=0, materials={})
        bones += [{"name": "A0錘", "weight": 0, "parent": "A0", "head": (0, 0, 0)}]
        rows = _rows(_body() + bones)
        self.assertEqual([rows[f"A{i}"]["target"] for i in range(4)], ["tail 1a", "", "tail 1b", "tail 1c"])
        self.assertFalse(rows["A0錘"]["segment"])
        override = _rows(_body() + bones, overrides={"A1": "ribbon"})
        self.assertEqual(override["A3"]["target"], "ribbon center 1c")

    def test_merged_materials(self) -> None:
        """A curved midline tail and an actual vertical skirt can share a generic atlas."""
        tail = _chain("cloth", "下半身", (0, 0.18, 0), "merged", count=8)
        for i, bone in enumerate(tail):
            bone.update(head=(0, 0.18 + i * 0.08, -0.011 * i * i), en=f"Skirt_{i}")
        back = _chain("Skirt_", "下半身", (0, 0.18, 0), "merged", count=8)
        rows = _rows(_body() + tail + back)
        self.assertEqual(rows["cloth0"]["target"], "tail 1a")
        self.assertEqual(rows["Skirt_0"]["target"], "skirt center back 1a")

    def test_fork_and_conflicting_overrides(self) -> None:
        """Changing one hair branch must not recategorize its trunk or sibling."""
        bones = _body() + _chain("A", "頭", (0, 0.12, 1.2), "hair")
        bones += _chain("B", "A2", (0.1, 0.15, 1.0), "hair")
        bones += _chain("C", "A2", (-0.1, 0.15, 1.0), "hair")
        rows = _rows(bones, overrides={"B1": "head ribbon"})
        self.assertEqual(rows["B2"]["target"], "head ribbon left 1c")
        self.assertEqual(rows["C1"]["category"], "hair")
        self.assertEqual(rows["A2"]["category"], "hair")
        with self.assertRaisesRegex(ValueError, "多个类别"):
            _rows(bones, overrides={"B1": "head ribbon", "B2": "ear"})

    def test_rejected_panels_do_not_consume_indices(self) -> None:
        """An implausible high attachment must not leave a hole in skirt numbering."""
        bones = _body() + _chain("A", "下半身", (0, 0.13, 1.25), "skirt")
        bones += _chain("B", "下半身", (0, 0.2, 0), "skirt")
        rows = _rows(bones)
        self.assertFalse(rows["A1"]["target"])
        self.assertEqual(rows["B1"]["target"], "skirt center back 1b")


if __name__ == "__main__":
    unittest.main()
