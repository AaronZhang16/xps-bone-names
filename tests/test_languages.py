"""Check the language packages without a Blender installation."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from zipfile import ZipFile

from build import build
from xps_bone_names import i18n
from xps_bone_names.text_map import validate_targets


class LanguageTests(TestCase):
    def test_packages_only_differ_in_language(self) -> None:
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        folder = Path(temp.name)
        with ZipFile(build("zh_CN", folder)) as chinese, ZipFile(build("en", folder)) as english:
            self.assertEqual(chinese.namelist(), english.namelist())
            self.assertIn("xps_bone_names/__init__.py", english.namelist())
            for name in english.namelist():
                self.assertTrue(name.isascii() and name.startswith("xps_bone_names/"))
                content = chinese.read(name)
                if name == "xps_bone_names/__init__.py":
                    self.assertIn(b'LANGUAGE = "zh_CN"', content)
                    content = content.replace(b'LANGUAGE = "zh_CN"', b'LANGUAGE = "en"')
                self.assertEqual(english.read(name), content, name)

    def test_review_notes_and_conflicting_user_name(self) -> None:
        note = "裙摆材质 / 无可靠镜像"
        with patch.object(i18n, "LANGUAGE", "zh_CN"):
            self.assertEqual(i18n.explain(note), note)
        with patch.object(i18n, "LANGUAGE", "en"):
            self.assertEqual(i18n.explain(note), "Skirt material / No reliable mirror match")
            self.assertEqual(i18n.explain("目标冲突 流光 / 未分类"), "Target name conflict  流光 / 未分类")
            with self.assertRaisesRegex(ValueError, "Duplicate target name  流光"):
                validate_targets({"左翼": "流光", "右翼": "流光"})
