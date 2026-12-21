import sys
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'bin'))
import pve,power

class Cleanup(unittest.TestCase):
    def test_close_without_writing(self):
        for callback in (pve.setup,power.main):
            with patch.dict(sys.modules,{'tkinter':MagicMock()}), patch.object(pve,'read',return_value={}), patch.object(pve,'check',return_value={'error':'','guests':[]}), patch.object(sys,'argv',['power.py','choose']):
                import tkinter as tk
                win=tk.Tk.return_value
                callback()
                close=[c for c in tk.ttk.Button.call_args_list if c.kwargs.get('text')=='× Close']
                self.assertEqual(len(close),1)
                close[0].kwargs['command']()
                win.destroy.assert_called_once()
                win.bind.assert_called_once()
                self.assertEqual(win.bind.call_args.args[0],'<Escape>')
                win.bind.call_args.args[1](None)
                self.assertEqual(win.destroy.call_count,2)

    def test_clean_desktop(self):
        shell=ROOT/'config/shell'
        self.assertNotIn('noteBox',(shell/'Desktop.qml').read_text())
        self.assertNotIn('Wallpapers',(shell/'SectionStrip.qml').read_text())
        self.assertIn('Carousel {',(shell/'shell.qml').read_text())
        self.assertNotIn('Pterodactyl',(ROOT/'config/services.json').read_text())
