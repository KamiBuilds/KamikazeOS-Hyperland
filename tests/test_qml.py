from pathlib import Path
import unittest

SHELL = Path(__file__).resolve().parents[1] / "config" / "shell"

class ShellTypes(unittest.TestCase):
    def test_module_exports_every_component(self):
        names = {path.stem for path in SHELL.glob("[A-Z]*.qml")}
        self.assertIn("Carousel", names)
        entries = (SHELL / "qmldir").read_text().splitlines()
        expected = [("singleton " if n == "Theme" else "") + f"{n} 1.0 {n}.qml"
                    for n in names]
        self.assertCountEqual(entries, expected)
        self.assertIn("pragma Singleton", (SHELL / "Theme.qml").read_text())
