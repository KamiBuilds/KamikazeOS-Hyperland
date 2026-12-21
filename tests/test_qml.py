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

    def test_icon_font_and_carousel(self):
        font = "kitty/fonts/DepartureMonoNerdFontMono-Regular.otf"
        self.assertTrue((SHELL.parent / font).is_file())
        theme = (SHELL / "Theme.qml").read_text()
        self.assertIn('iconFontUrl: "file://"', theme)
        self.assertIn(font, theme)
        for panel in ("SectionStrip.qml", "VpnPanel.qml"):
            self.assertIn("source:Theme.iconFontUrl", (SHELL / panel).read_text())
        carousel = (SHELL / "Carousel.qml").read_text()
        self.assertNotIn("property string palette:", carousel)
        self.assertNotIn("deck.palette", carousel)
        self.assertIn("commit(chosen.url,selectedPalette)", carousel)
