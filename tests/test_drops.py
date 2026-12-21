import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bin'))
import feedback
import gallery

class Drops(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder=Path(tmp.name)/'Afbeeldingen'
        self.src=Path(tmp.name)/'Funny meme.png'
        Image.new('RGBA',(12,12),(1,2,3,100)).save(self.src)
        p=patch.object(feedback.subprocess,'check_output',return_value=str(self.folder)+'\n')
        p.start()
        self.addCleanup(p.stop)

    def test_file_copy_and_collision(self):
        with patch.object(gallery,'add',side_effect=AssertionError):
            for name in ['Funny meme.png','Funny meme (1).png']:
                out=feedback.save_picture(self.src.as_uri())
                self.assertEqual(out,self.folder/name)
                self.assertEqual(out.read_bytes(),self.src.read_bytes())

    def test_browser(self):
        url='https://preview.redd.it/meme.jpg?width=900&format=png'
        with patch.object(gallery,'download',return_value=self.src.read_bytes()) as download:
            out=feedback.save_picture(url)
            download.assert_called_once_with(url)
            self.assertEqual(out,self.folder/'meme.png')
            self.assertEqual(out.read_bytes(),self.src.read_bytes())

    def test_reject_post(self):
        with patch.object(gallery,'download',return_value=b'<html>post</html>'):
            with self.assertRaises(OSError):
                feedback.save_picture('https://www.reddit.com/r/example')
        self.assertFalse(self.folder.exists())
