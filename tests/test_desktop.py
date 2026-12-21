import importlib.util,json,pathlib,tempfile,shutil,unittest,os
from unittest.mock import patch
ROOT=pathlib.Path(__file__).resolve().parents[1]
def load(name):
    spec=importlib.util.spec_from_file_location(name,ROOT/"bin"/(name+".py"))
    m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
d=load("desktop");t=load("theme")
class Tests(unittest.TestCase):
    def test_audio(self):
        sink=[{"name":"a","description":"Headphones","volume":{"front-left":{"value_percent":"80%"},"front-right":{"value_percent":"60%"}},"mute":False,"ports":[{"name":"headphone","description":"Headphone","availability":"yes"}],"active_port":"headphone"}]
        with patch.object(d,"run",side_effect=[json.dumps(sink),"a"]):
            s=d.audio()[0];self.assertEqual(s["volume"],70);self.assertTrue(s["default"]);self.assertEqual(s["ports"][0]["name"],"headphone")
    def test_audio_control(self):
        with patch.object(d,"audio",return_value=[{"name":"a","ports":[{"name":"headphone"}]}]),patch.object(d,"action",return_value=0) as act:
            self.assertEqual(d.dispatch(["sink-volume","a","145"]),0)
            act.assert_called_with(["pactl","set-sink-volume","a","100%"])
            self.assertEqual(d.dispatch(["sink-port","a","headphone"]),0)
            self.assertEqual(d.dispatch(["sink-port","a","invalid"]),1)
            self.assertEqual(d.dispatch(["sink-mute","arbitrary"]),1)
    def test_spotify_preferred(self):
        with patch.object(d,"run",return_value="firefox\nspotify"):
            self.assertEqual(d.player(),"spotify")
    def test_bad_radio(self):
        self.assertEqual(d.dispatch(["wifi","invalid"]),1)
    def test_theme(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=pathlib.Path(tmp)/"rice";shutil.copytree(ROOT/"config",base)
            with patch.object(t,"BASE",base),patch.dict(os.environ,{},clear=True):
                for theme in t.presets():
                    result=t.apply(theme)
                    self.assertEqual(result["id"],theme)
                    self.assertTrue(pathlib.Path(result["path"]).is_file())
                    self.assertIn("background "+result["bg"],(base/"kitty/kitty.conf").read_text())
                    self.assertTrue(all(x["ready"] for x in result["available"]))
                    self.assertEqual(pathlib.Path(result["path"]).name,t.presets()[theme]["wallpaper"].split("/")[-1])
                t.apply("yoru")
                self.assertEqual(t.state()["id"],"yoru")
                self.assertIn("outer_color = rgba(fc6676ff)",(base/"hypr/hyprlock.conf").read_text())
                with self.assertRaises(ValueError):t.apply("../../bad")
    def test_missing_devices(self):
        with patch.object(d,"run",return_value=""):
            self.assertFalse(d.state()["media"]["available"])
            self.assertEqual(d.state()["audio"],[])
if __name__=="__main__":unittest.main()
