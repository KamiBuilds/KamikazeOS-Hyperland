import io,json,sys,tempfile,unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bin'))
import desktop,capture

class Mixer(unittest.TestCase):
    def test_streams(self):
        rows=[dict(index=i,properties={'application.name':'Firefox','media.name':title,'object.serial':str(i+100)},
                   volume={'mono':{'value_percent':'45%'}},mute=i==8,corked=i==8)
              for i,title in [(7,'YouTube'),(8,'Music')]]
        with patch.object(desktop,'run',return_value=json.dumps(rows)),patch.object(desktop,'action',return_value=0) as act:
            items=desktop.streams()
            self.assertEqual([x['title'] for x in items],['YouTube','Music'])
            self.assertEqual(items[0]['volume'],45)
            self.assertTrue(items[1]['paused'] and items[1]['muted'])
            self.assertEqual(desktop.dispatch(['stream-mute','7','999']),1)
            self.assertEqual(desktop.dispatch(['stream-volume','--help','107','0']),1)
            act.assert_not_called()
            self.assertEqual(desktop.dispatch(['stream-volume','7','107','136']),0)
            act.assert_called_with(['pactl','set-sink-input-volume','7','100%'])
            self.assertEqual(desktop.dispatch(['stream-mute','8','108']),0)
            act.assert_called_with(['pactl','set-sink-input-mute','8','toggle'])

    def test_empty(self):
        with patch.object(desktop,'run',return_value=''):
            self.assertEqual(desktop.streams(),[])

    def test_overlay(self):
        with tempfile.TemporaryDirectory() as d,patch.dict(capture.os.environ,{'XDG_RUNTIME_DIR':d}),patch.object(capture.time,'sleep'),patch.object(capture,'capture',return_value=Image.new('RGB',(90,60),'white')),patch.object(capture,'export',return_value='Copied as image') as save:
            stroke=dict(op='stroke',tool='Crop',points=[[10,10],[50,35]],color='#123456',size=3)
            ops=[stroke,dict(op='undo'),dict(op='redo'),dict(op='copy')]
            output=io.StringIO()
            with patch.object(sys,'stdin',io.StringIO(''.join(json.dumps(x)+'\n' for x in ops))),redirect_stdout(output):
                capture.overlay('screen')
            frames=[json.loads(line) for line in output.getvalue().splitlines()]
            self.assertEqual([f['w'] for f in frames[:-1]],[90,41,90,41])
            self.assertIn('done',frames[-1])
            self.assertEqual(save.call_args.args[0].size,(41,26))
            self.assertEqual(list(Path(d).iterdir()),[])
