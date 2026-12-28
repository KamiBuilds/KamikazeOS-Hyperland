"""Exercise the actual desktop updater's file list with no live PVE or SSH access."""
import pathlib
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]


class SshUpdate(unittest.TestCase):
    def test_guest_prompt_from_updated_files(self):
        script = (ROOT / 'update-desktop.sh').read_text()
        files = next(line for line in script.splitlines() if line.startswith('for file in '))
        listing = subprocess.check_output(
            ['bash', '-c', files + ' echo "$file"; done'], text=True)
        with tempfile.TemporaryDirectory() as folder:
            for name in listing.splitlines():
                if name in {'bin/ssh_privacy.py', 'bin/power.py', 'bin/pve.py',
                            'bin/prompt_ui.py', 'bin/ssh_hosts.py'}:
                    shutil.copy(ROOT / name, folder)
            result = subprocess.run(
                [sys.executable, '-IB', '-c',
                 'import sys; sys.path.insert(0,"."); import power; power.ssh_menu()'],
                cwd=folder, input='/quit\n', capture_output=True, text=True, timeout=5)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn('Guest ID', result.stdout)


if __name__ == '__main__':
    unittest.main()
