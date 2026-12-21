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
        with patch.object(s.subprocess,"run") as run:
            run.return_value=Mock(stdout="firefox\n",returncode=0)
            with self.assertRaises(s.Notice):
                s.play(ID)
            self.assertEqual(run.call_count,1)
            run.return_value.stdout="firefox\nspotify.instance1\n"
            self.assertTrue(s.play(ID)["sent"])
            self.assertEqual(run.call_args.args[0],["playerctl","--player","spotify.instance1","open","spotify:track:"+ID])
            with self.assertRaises(s.Notice):
                s.play("--help")
