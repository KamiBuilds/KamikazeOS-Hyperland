import sys,pathlib,tempfile,shutil,unittest
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'bin'))
import carousel,theme,gallery
class Carousel(unittest.TestCase):
 def setUp(self):
    temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
    self.base=pathlib.Path(temp.name)/'rice'
    self.folder=self.base/'test';shutil.copytree(ROOT/'config',self.base);self.folder.mkdir()
    for obj,attr,value in [(theme,'BASE',self.base),(gallery,'BASE',self.base),(carousel,'collection',lambda:self.folder)]:
        m=patch.object(obj,attr,value);m.start();self.addCleanup(m.stop)
 def test_presets(self):
    for row in carousel.items():
        carousel.apply(row['url'],row['palette'])
        self.assertEqual([x['url'] for x in carousel.items() if x['active']],[row['url']])
 def test_personal(self):
    p=self.folder/'Kami #1 – 雨.png';shutil.copy(self.base/'wallpaper.png',p)
    data=p.read_bytes()
    carousel.apply(p.as_uri(),'yoru')
    rows=carousel.items()
    self.assertEqual(len([x for x in rows if x['active']]),1)
    self.assertEqual(next(x for x in rows if x['active'])['palette'],'yoru')
    self.assertEqual(data,p.read_bytes())
    self.assertIn(pathlib.Path(theme.state()['path']).name,(self.base/'hypr/hyprlock.conf').read_text())
    p.unlink()
    self.assertTrue(any(x['active'] for x in carousel.items()))
 def test_bad_input(self):
    p=self.folder/'broken.jpg';p.write_text('broken')
    for url in [p.as_uri(),'file:///etc/passwd','https://example.com/image.jpg']:
        self.assertRaises(ValueError,carousel.apply,url,'midnight')
    self.assertRaises(ValueError,carousel.apply,carousel.items()[0]['url'],'unknown')
