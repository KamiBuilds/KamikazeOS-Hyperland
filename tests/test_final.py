import sys,tempfile,unittest,json
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'bin'))
from PIL import Image
import capture,pve,power,theme,weather

class DesktopFeatures(unittest.TestCase):
    def test_highlight(self):
        image=Image.new("RGB",(50,50),"white")
        marked=capture.render(image,[("Highlight","#ff0000",3,[(5,25),(40,25)])])
        self.assertEqual(marked.getpixel((20,25)),(255,159,159))
        self.assertEqual(capture.render(image,[]).getpixel((20,25)),(255,255,255))

    def test_edit(self):
        image=Image.new('RGB',(90,90),'white')
        output=capture.render(image,[('Arrow','red',2,[(5,5),(50,50)]),
            ('Redact','blue',4,[(34,35),(12,15)]),('Crop','red',2,[(50,50),(10,10)])])
        self.assertEqual(output.size,(41,41))
        self.assertEqual(output.getpixel((10,10)),(16,16,20))
        self.assertEqual(output.getpixel((39,39)),(255,0,0))
        self.assertEqual(image.getpixel((20,20)),(255,255,255))

    def test_spectacle(self):
        def fake(args):
            self.assertEqual(args[:5],['spectacle','-b','-n','-a','-o'])
            Image.new('RGB',(41,21)).save(args[-1])
            return type('Result',(),dict(returncode=0))
        with patch.object(theme,'BASE',Path('/tmp/kamikaze-plasma')),patch.object(capture.subprocess,'run',side_effect=fake):
            self.assertEqual(capture.capture('window').size,(41,21))

    def test_selected(self):
        guest=dict(kind='lxc',vmid=101,name='test',status='running',node='lab')
        with tempfile.TemporaryDirectory() as d,patch.object(pve,'FILE',Path(d)/'access.json'),patch.object(pve,'check',return_value={'guests':[guest]}):
            self.assertFalse(pve.dashboard({})['guests'][0]['powerEnabled'])
            (Path(d)/'guests.json').write_text(json.dumps([power.key(guest)]))
            self.assertTrue(pve.dashboard({})['guests'][0]['powerEnabled'])
            guest['name']='new'
            self.assertFalse(pve.dashboard({})['guests'][0]['powerEnabled'])

    def test_weather(self):
        self.assertEqual([weather.conditions(c) for c in (0,3,45,63,71,95)],['Clear','Overcast','Fog','Rain','Snow','Thunderstorms'])
