import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"bin"))
import spotify as s

ID="0123456789abcdefghijAB"

class Cassette(unittest.TestCase):
    def test_links_without_auth(self):
        with patch.object(s,"access",side_effect=AssertionError):
            for link in ["spotify:track:"+ID,"https://open.spotify.com/track/"+ID+"?si=abc"]:
                self.assertEqual(s.search(link)["tracks"][0]["id"],ID)
            with self.assertRaises(s.Notice):
                s.search("https://example.org/track/"+ID)

    def test_results(self):
        with patch.object(s,"access",return_value="test"),patch.object(s,"fetch") as fetch:
            fetch.return_value={"tracks":{"items":[None,dict(id=ID,name="ABC",artists=[dict(name="A"),dict(name="B")])]}}
            rows=s.search("A & B")["tracks"]
            self.assertIn("q=A+%26+B",fetch.call_args.args[0])
            self.assertEqual(rows,[dict(id=ID,name="ABC",artist="A, B")])
            fetch.return_value={"tracks":{"items":[]}}
            self.assertTrue(s.search("empty")["message"])

    def test_refresh(self):
        with tempfile.TemporaryDirectory() as root,patch.object(s,"ROOT",Path(root)),patch.object(s,"CACHE",Path(root)/"session.json"),patch.object(s,"fetch") as fetch:
            with self.assertRaises(s.Notice):
                s.access()
            fetch.return_value=dict(access_token="new",expires_in=3600)
            s.CACHE.write_text('{"client":"app","refresh":"old","expires":0}')
            self.assertEqual(s.access(),"new")
            self.assertEqual(s.access(),"new")
            self.assertEqual(fetch.call_count,1)
            self.assertEqual(s.CACHE.stat().st_mode & 0o777,0o600)
            s.main(["disconnect"])
            self.assertFalse(s.CACHE.exists())

    def test_player(self):
        with patch.object(s.shutil,"which",return_value=None),patch.object(s.subprocess,"run") as run:
            run.return_value=Mock(stdout="firefox\n",returncode=0)
            with self.assertRaises(s.Notice):
                s.play(ID)
            self.assertEqual(run.call_count,1)
            run.return_value.stdout="firefox\nspotify.instance1\n"
            self.assertTrue(s.play(ID)["sent"])
            self.assertEqual(run.call_args.args[0],["playerctl","--player","spotify.instance1","open","spotify:track:"+ID])
            with self.assertRaises(s.Notice):
                s.play("--help")

    def test_launch_then_send(self):
        for native in (True,False):
            with patch.object(s.shutil,"which",side_effect=lambda name: native or name=="flatpak"), \
                 patch.object(s.subprocess,"Popen") as start,patch.object(s.subprocess,"run") as run, \
                 patch.object(s.time,"sleep"):
                run.side_effect=[Mock(stdout="firefox")] + ([] if native else [Mock(returncode=0)]) + [
                    Mock(stdout="spotify"),Mock(returncode=0)]
                self.assertTrue(s.play(ID)["sent"])
                self.assertEqual(start.call_args.args[0],["spotify"] if native else ["flatpak","run","com.spotify.Client"])
                self.assertEqual(run.call_args.args[0][-1],"spotify:track:"+ID)

    def test_connect(self):
        with patch.object(s,"access",return_value="test"),patch.object(s.urllib.request,"urlopen") as api, \
             patch.object(s,"launch",side_effect=AssertionError):
            api.return_value.__enter__.return_value.read.return_value=s.json.dumps(dict(devices=[
                dict(id=None),dict(id="x",is_restricted=True),dict(id="a",is_private_session=True),
                dict(id="b&c",name="Phone")]))
            self.assertEqual(s.main(["devices",""])["devices"],[dict(id="b&c",name="Phone")])
            self.assertTrue(s.main(["play",ID,"b&c"])["remote"])
            req=api.call_args.args[0]
            self.assertEqual(req.method,"PUT")
            self.assertEqual(req.full_url,"https://api.spotify.com/v1/me/player/play?device_id=b%26c")
            self.assertEqual(s.json.loads(req.data),{"uris":["spotify:track:"+ID]})
            api.side_effect=s.urllib.error.HTTPError("",403,"denied",{},None)
            with self.assertRaisesRegex(s.Notice,"authorize-devices"):
                s.devices()
