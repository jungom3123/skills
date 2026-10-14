import importlib.util
import tempfile
import unittest
import zipfile
from pathlib import Path
from tests.support import ROOT

class PackagingTests(unittest.TestCase):
    def test_package_contains_two_skills_and_no_runtime_data(self):
        script=ROOT/'scripts/package_plugin.py'
        self.assertTrue(script.is_file(),'packager not implemented')
        spec=importlib.util.spec_from_file_location('package_plugin',script); module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        with tempfile.TemporaryDirectory() as d:
            dest=Path(d)/'plugin.zip'; module.package(ROOT/'plugins/ebook-workflow',dest)
            with zipfile.ZipFile(dest) as z:
                names=z.namelist()
                self.assertEqual(len([n for n in names if n.endswith('/SKILL.md')]),2)
                self.assertTrue(any(n.endswith('/plugin.json') for n in names))
                self.assertFalse(any('/books/' in n or '__pycache__' in n or '.env' in n for n in names))
