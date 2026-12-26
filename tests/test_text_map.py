"""Exercise the TXT format and failure paths without importing Blender."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from xps_bone_names.text_map import read_pair, write_pair


class TextMapTests(TestCase):
    def setUp(self) -> None:
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.bones = ["左腕", "Root", "頭"]
        self.changes = {"左腕": "Arm L", "Root": "Root", "頭": "髪  1A"}
        self.before, self.after = write_pair(self.directory, self.changes)

    def read(self) -> dict:
        return read_pair(self.before, self.after, self.bones)

    def test_full_round_trip(self) -> None:
        self.assertEqual(self.before.name, "bones_before.txt")
        self.assertEqual(self.after.name, "bones_after.txt")
        self.assertEqual(self.before.read_bytes(), "左腕\nRoot\n頭\n".encode())
        self.assertEqual(self.after.read_bytes(), "Arm L\nRoot\n髪  1A\n".encode())
        self.assertEqual(self.read(), self.changes)

    def test_reordered_pair_with_bom_crlf_and_no_final_newline(self) -> None:
        self.before.write_bytes("頭\r\nRoot\r\n左腕".encode("utf-8-sig"))
        self.after.write_bytes("髪  1A\r\nRoot\r\nArm L\r\n".encode("utf-8-sig"))
        self.assertEqual(self.read(), self.changes)

    def test_reports_all_three_counts(self) -> None:
        for original, target in ((3, 2), (2, 3), (2, 2), (4, 4), (0, 0)):
            with self.subTest(original=original, target=target):
                self.before.write_text("bone\n" * original, encoding="utf-8")
                self.after.write_text("name\n" * target, encoding="utf-8")
                with self.assertRaisesRegex(ValueError, f"转换前 {original} 根 / 转换后 {target} 根 / 模型 3 根"):
                    self.read()

    def test_wrong_model_duplicate_or_blank_source(self) -> None:
        for name, reason in (("右腕", "找不到"), ("Root", "原名重复"), ("", "为空")):
            with self.subTest(name=name):
                self.before.write_text(name + "\nRoot\n頭\n", encoding="utf-8")
                with self.assertRaisesRegex(ValueError, reason):
                    self.read()

    def test_rejects_blank_conflicting_and_invalid_targets(self) -> None:
        for name in ("", "  ", "rOOT", "超" * 22, "bad:name", "a\0b", "a\tb"):
            with self.subTest(name=name):
                self.after.write_text(name + "\nRoot\n頭\n", encoding="utf-8")
                with self.assertRaises(ValueError):
                    self.read()

    def test_bad_encoding(self) -> None:
        self.before.write_bytes(b"\xff\xfe")
        with self.assertRaisesRegex(ValueError, "UTF-8"):
            self.read()

    def test_existing_after_file_is_preserved(self) -> None:
        self.before.unlink()
        original = self.after.read_bytes()
        before, after = write_pair(self.directory, {"one": "new"})
        self.assertEqual(before.name, "bones_001_before.txt")
        self.assertEqual(after.name, "bones_001_after.txt")
        self.assertFalse(self.before.exists())
        self.assertEqual(self.after.read_bytes(), original)

    def test_failed_second_write_removes_only_new_files(self) -> None:
        old_open = Path.open

        def fail_after(path: Path, *args: str, **kwargs: str):
            if path.name.endswith("_after.txt"):
                raise PermissionError
            return old_open(path, *args, **kwargs)

        with patch.object(Path, "open", fail_after), self.assertRaises(PermissionError):
            write_pair(self.directory, self.changes)
        self.assertEqual(set(self.directory.iterdir()), {self.before, self.after})

    def test_malformed_source_never_creates_files(self) -> None:
        with self.assertRaisesRegex(ValueError, "换行"):
            write_pair(self.directory, {"two\nlines": "name"})
        self.assertEqual(set(self.directory.iterdir()), {self.before, self.after})
