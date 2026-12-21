from pathlib import Path
import tempfile,sys,json,unittest
from unittest.mock import patch, Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bin'))
import spotify as s
import desktop

ID='0123456789abcdefghijAB'
class Background(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base=Path(tmp.name)
        for obj,key,value in [(s,'ROOT',base),(s,'CACHE',base/'session.json')]:
            change=patch.object(obj,key,value)
            change.start()
            self.addCleanup(change.stop)
        (base/'background').touch()

    def test_library(self):
        with patch.object(s,'access',return_value='key'),patch.object(s,'fetch') as get:
            get.side_effect=[dict(next='next',items=[None,{'name':'Other','id':ID}]),
                             dict(next=None,items=[dict(name='Night ride',id=ID,owner=dict(display_name='Kami'))])]
            result=s.main(['playlists','NIGHT'])
            self.assertEqual(result['tracks'],[dict(name='Night ride',artist='Kami',id=ID,playlist=True)])
            self.assertIn('offset=50',get.call_args.args[0])

    def test_permission_upgrade(self):
        s.CACHE.write_text(json.dumps(dict(scope='user-read-playback-state',client='old')))
        with patch.object(s,'access',return_value='key'),patch.object(s,'connect') as consent:
            s.main(['authorize-playlists'])
            consent.assert_called_once_with('old')
            s.CACHE.write_text(json.dumps(dict(scope=s.SCOPES,client='old')))
            s.main(['authorize-playlists'])
            self.assertEqual(consent.call_count,1)

    def test_activate_and_play(self):
        calls=[]
        def run(cmd,**kwargs):
            cmd=list(cmd);calls.append(cmd)
            data='Playing' if cmd[-1]=='status' else ''
            if 'MainPID' in cmd:data='421'
            if cmd==['playerctl','-l'] and any('TransferPlayback' in a for a in calls):data='spotifyd.instance421'
            return Mock(stdout=data,returncode=0)
        with patch.object(s.subprocess,'run',side_effect=run),patch.object(s,'launch',side_effect=AssertionError),patch.object(s.time,'sleep'):
            self.assertTrue(s.main(['playlist',ID])['sent'])
            self.assertIn(['OpenUri','s','spotify:playlist:'+ID],[c[-3:] for c in calls])
            self.assertTrue(s.main(['shuffle','on'])['shuffle'])
            self.assertEqual(calls[-1][-2:],['shuffle','on'])
            s.main(['play',ID])
            self.assertIn('spotify:track:'+ID,[c[-1] for c in calls])

    def test_no_gui_fallback(self):
        with patch.object(s.subprocess,'run',return_value=Mock(returncode=1)),patch.object(s,'launch',side_effect=AssertionError):
            self.assertRaises(s.Notice,s.play,ID)

    def test_remote(self):
        with patch.object(s,'player_api') as api,patch.object(s,'background_player',side_effect=AssertionError):
            s.main(['playlist',ID,'phone'])
            api.assert_called_with('play?device_id=phone',{'context_uri':'spotify:playlist:'+ID})
            s.main(['shuffle','off','phone'])
            api.assert_called_with('shuffle?device_id=phone&state=false',{})

    def test_controls(self):
        with patch.object(desktop,'background_music',return_value=True),patch.object(desktop,'run',return_value='firefox\nspotify\nspotifyd.instance421'):
            self.assertEqual(desktop.player(),'spotifyd.instance421')

    def test_many_playlists(self):
        s.CACHE.write_text('{}')
        with patch.object(s,'access',return_value='key'),patch.object(s,'fetch',return_value={'items':[dict(name=str(i),id=ID) for i in range(22)]}):
            self.assertEqual(len(s.playlists('')['tracks']),22)

    def test_targeted_background(self):
        s.CACHE.write_text('{}')
        with patch.object(s,'devices',return_value={'devices':[dict(name='Phone',id='1'),dict(name=s.LAPTOP,id='2')]}),patch.object(s,'player_api') as api,patch.object(s,'background_player',return_value='spotifyd.instance5'),patch.object(s,'playing',return_value=True),patch.object(s.subprocess,'run',side_effect=AssertionError):
            self.assertTrue(s.play(ID)['sent'])
            api.assert_called_once_with('play?device_id=2',{'uris':['spotify:track:'+ID]})

    def test_idle_player_does_not_close_search(self):
        with patch.object(s,'background_player',return_value='spotifyd.instance5'),patch.object(s,'playing',return_value=False),patch.object(s.subprocess,'run',return_value=Mock(returncode=0)):
            with self.assertRaisesRegex(s.Notice,'doctor'):s.play(ID)

    def test_diagnostics(self):
        s.CACHE.write_text(json.dumps(dict(scope=s.SCOPES,refresh='neverprint')))
        with patch.object(s,'devices',return_value={'devices':[dict(name=s.LAPTOP,id='private')]}),patch.object(s,'access',return_value='key'),patch.object(s,'fetch',return_value={'total':31,'items':[{'name':'neverprint'}]}),patch.object(s.subprocess,'run',side_effect=[Mock(stdout='active'),Mock(stdout='spotifyd.instance10')]):
            result=s.main(['doctor'])
            self.assertEqual(result,dict(background=True,service=True,mpris=True,laptop_devices=1,playlist_count=31,private_access=True))
            self.assertNotIn('neverprint',json.dumps(result))

    def test_one_tab_highlight(self):
        panel=(Path(__file__).resolve().parents[1]/'config/shell/SectionStrip.qml').read_text()
        self.assertIn('color:active?Theme.surface:"transparent"',panel)
        self.assertNotIn('Behavior on color',panel)
