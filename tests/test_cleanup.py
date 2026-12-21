import sys
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'bin'))
import pve,power

class Cleanup(unittest.TestCase):
    def test_close_without_writing(self):
        for callback in (pve.setup,power.main):
            with patch.object(pve,'read',return_value={}), patch.object(pve,'check',return_value={'error':'','guests':[]}), patch.object(sys,'argv',['power.py','choose']), patch('builtins.input',side_effect=KeyboardInterrupt), patch.object(power,'store') as store, patch('prompt_ui.write') as write, patch('builtins.print'):
                import prompt_ui
                self.assertEqual(prompt_ui.run(callback),0)
                store.assert_not_called()
                write.assert_not_called()

    def test_clean_desktop(self):
        shell=ROOT/'config/shell'
        self.assertNotIn('noteBox',(shell/'Desktop.qml').read_text())
        self.assertNotIn('Wallpapers',(shell/'SectionStrip.qml').read_text())
        self.assertIn('Carousel {',(shell/'shell.qml').read_text())
        self.assertNotIn('Pterodactyl',(ROOT/'config/services.json').read_text())
