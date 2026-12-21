import hashlib,io,json,sys,tarfile,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bin'))
import spotifyd_release as release


class Release(unittest.TestCase):
    def setUp(self):
        data=io.BytesIO()
        self.body=b'#!/bin/sh\ntest "$1" = --version\n'
        with tarfile.open(mode='w:gz',fileobj=data) as archive:
            entry=tarfile.TarInfo('./spotifyd')
            entry.size=len(self.body)
            archive.addfile(entry,io.BytesIO(self.body))
        self.blob=data.getvalue()
        name='spotifyd-linux-x86_64-default.tar.gz'
        self.asset=dict(name=name,digest='sha256:'+hashlib.sha256(self.blob).hexdigest(),
                        browser_download_url='https://github.com/Spotifyd/spotifyd/releases/download/v0.4.2/'+name)

    def responses(self):
        return [json.dumps(dict(tag_name='v0.4.2',assets=[self.asset])),self.blob]

    def test_release(self):
        with patch.object(release.platform,'machine',return_value='x86_64'),patch.object(release,'download',side_effect=self.responses()),tempfile.TemporaryDirectory() as d:
            target=Path(d)/'bin/spotifyd'
            release.install(target)
            self.assertEqual(target.read_bytes(),self.body)
            self.assertEqual(target.stat().st_mode & 0o777,0o700)

    def test_reject_unverified(self):
        for digest in ('','sha256:'+'0'*64):
            self.asset['digest']=digest
            with patch.object(release,'download',side_effect=self.responses()):
                self.assertRaises(ValueError,release.executable,'x86_64')

    def test_no_external_host(self):
        self.asset['browser_download_url']='https://example.org/spotifyd'
        with patch.object(release,'download',side_effect=self.responses()) as get:
            self.assertRaises(ValueError,release.executable,'x86_64')
            self.assertEqual(get.call_count,1)
