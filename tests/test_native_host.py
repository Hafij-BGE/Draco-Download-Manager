"""The installed browser host script must be valid Python that knows how to start the app."""

import ast
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from draco import native, osdeps

ROOT = Path(__file__).resolve().parent.parent


@unittest.skipIf(osdeps.IS_WIN, "writes to the registry there")
class NativeHostTest(unittest.TestCase):
    def test_installed_script_starts_the_app(self):
        for launch in (["/usr/bin/draco"], ["/usr/bin/python3", "/opt/a \"b\" \\ c/run.py"]):
            with tempfile.TemporaryDirectory() as tmp, \
                    mock.patch.object(native, "CHROMIUM_DIRS", []), mock.patch.object(native, "FIREFOX_DIRS", [], create=True), \
                    mock.patch.object(native, "host_script_path", lambda: Path(tmp) / "host.py"):
                native.install(launch, ROOT / "native_host" / "draco_host.py")
                tree = ast.parse((Path(tmp) / "host.py").read_text())
            value = next(n.value for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == "LAUNCH")
            self.assertEqual(json.loads(value.values[-1].value), launch)

    def test_broken_script_is_repaired_once(self):
        """1.12.0 and older left a script that is not valid Python."""
        source = ROOT / "native_host" / "draco_host.py"
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(native, "HOME", Path(tmp)), mock.patch.object(native, "DATA_DIR", Path(tmp) / "data"), \
                mock.patch.object(native.osdeps, "documents_dir", lambda: Path(tmp) / "docs"):
            self.assertTrue(native.ensure_registered(["/usr/bin/draco"], ROOT))
            self.assertFalse(native.ensure_registered(["/usr/bin/draco"], ROOT))     # nothing left to do
            host = native.host_script_path()
            host.write_text(source.read_text().replace("@LAUNCH@", json.dumps(["/usr/bin/draco"])))
            self.assertTrue(native.ensure_registered(["/usr/bin/draco"], ROOT))
            ast.parse(host.read_text())


if __name__ == "__main__":
    unittest.main()
